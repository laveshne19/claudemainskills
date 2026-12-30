/**
 * Tests for skills/wan-video/scripts (wan-generate.js, catalog.js)
 */

const assert = require('assert');
const path = require('path');

const {
  parseArgs,
  resolveSize,
  buildCommand,
  formatCommand,
} = require('../../skills/wan-video/scripts/wan-generate');
const { extractProducts, findProducts, stats } = require('../../skills/wan-video/scripts/catalog');

function test(name, fn) {
  try {
    fn();
    console.log(`  ✓ ${name}`);
    return true;
  } catch (error) {
    console.log(`  ✗ ${name}`);
    console.log(`    Error: ${error.message}`);
    return false;
  }
}

const WAN_HOME = path.resolve(path.sep, 'opt', 'wan');
const BIG_GPU = { gpus: 1, vramGb: 80 };
const SMALL_GPU = { gpus: 1, vramGb: 24 };

function plan(argv, hardware = BIG_GPU) {
  return buildCommand(parseArgs(['--wan-home', WAN_HOME, ...argv]), hardware);
}

function valueOf(args, flag) {
  return args[args.indexOf(flag) + 1];
}

const PAGE = [
  '<script>',
  'const PRODUCTS = [',
  '  {brand:"boAt", sub:"TWS Earbuds", name:"Airdopes 141 ANC", mrp:5990, img:"https://example.com/a.jpg", features:["32dB ANC", "42 Hours Playback"]},',
  '  {brand:"boAt", sub:"Smartwatches", name:"Lunar Pro LTE with 1.39\\" AMOLED, name: test", mrp:21999, img:"https://example.com/b.jpg", features:["Built-in GPS"]},',
  '  {brand:"Mivi", sub:"Soundbars", name:"Fort R18 Soundbar", mrp:4599, img:"https://example.com/c.jpg", features:["Optical Input"]},',
  '];',
  'const OTHER = {};',
  '</script>',
].join('\n');

function runTests() {
  console.log('\n=== Testing wan-video skill scripts ===\n');
  let passed = 0;
  let failed = 0;
  const run = (name, fn) => (test(name, fn) ? passed++ : failed++);

  run('aliases resolve to the full task and its checkpoint dir', () => {
    const result = plan(['--task', 'ti2v', '--prompt', 'a cat']);
    assert.strictEqual(result.task, 'ti2v-5B');
    assert.strictEqual(valueOf(result.args, '--ckpt_dir'), path.join(WAN_HOME, 'models', 'Wan2.2-TI2V-5B'));
    assert.strictEqual(result.cwd, path.join(WAN_HOME, 'Wan2.2'));
  });

  run('size follows orientation and quality per model', () => {
    assert.strictEqual(resolveSize('ti2v-5B', {}), '1280*704');
    assert.strictEqual(resolveSize('ti2v-5B', { orientation: 'portrait' }), '704*1280');
    assert.strictEqual(resolveSize('t2v-A14B', { quality: '480', orientation: 'portrait' }), '480*832');
    assert.throws(() => resolveSize('ti2v-5B', { quality: '480' }), /no 480p mode/);
    assert.throws(() => resolveSize('ti2v-5B', { size: '1280*720' }), /not supported/);
  });

  run('small GPUs get the memory-saving flags, 80 GB cards do not', () => {
    const small = plan(['--task', 'ti2v', '--prompt', 'x'], SMALL_GPU).args;
    assert.ok(small.includes('--offload_model') && small.includes('--convert_model_dtype') && small.includes('--t5_cpu'));
    const big = plan(['--task', 'ti2v', '--prompt', 'x'], BIG_GPU).args;
    assert.ok(!big.includes('--offload_model') && !big.includes('--t5_cpu'));
  });

  run('a 14B model on a 24 GB card produces a warning', () => {
    assert.strictEqual(plan(['--task', 't2v', '--prompt', 'x'], SMALL_GPU).warnings.length, 1);
    assert.strictEqual(plan(['--task', 'ti2v', '--prompt', 'x'], SMALL_GPU).warnings.length, 0);
  });

  run('several GPUs switch to distributed mode', () => {
    const result = plan(['--task', 't2v', '--prompt', 'x'], { gpus: 4, vramGb: 80 });
    assert.deepStrictEqual(result.args.slice(0, 6), ['-m', 'torch.distributed.run', '--nnodes', '1', '--nproc_per_node', '4']);
    assert.strictEqual(valueOf(result.args, '--ulysses_size'), '4');
    assert.ok(result.args.includes('--dit_fsdp') && result.args.includes('--t5_fsdp'));
  });

  run('required inputs are enforced per task', () => {
    assert.throws(() => plan(['--task', 'i2v', '--prompt', 'x']), /needs --image/);
    assert.throws(() => plan(['--task', 's2v', '--image', 'a.jpg']), /needs --audio/);
    assert.throws(() => plan(['--task', 'animate']), /needs --src-root/);
    assert.throws(() => plan(['--task', 'nope', '--prompt', 'x']), /Unknown task/);
  });

  run('frame count must be 4n+1', () => {
    assert.throws(() => plan(['--task', 'ti2v', '--prompt', 'x', '--frames', '80']), /4n\+1/);
    assert.strictEqual(valueOf(plan(['--task', 'ti2v', '--prompt', 'x', '--frames', '81']).args, '--frame_num'), '81');
  });

  run('animate replacement adds the relighting flags and no size', () => {
    const args = plan(['--task', 'animate', '--src-root', 'proc', '--replace']).args;
    assert.ok(args.includes('--replace_flag') && args.includes('--use_relighting_lora'));
    assert.ok(!args.includes('--size'));
  });

  run('prompt is one argument and passthrough is appended', () => {
    const prompt = "it's a $HOME; rm -rf test";
    const result = plan(['--task', 'ti2v', '--prompt', prompt, '--', '--sample_solver', 'dpm++']);
    assert.strictEqual(valueOf(result.args, '--prompt'), prompt);
    assert.deepStrictEqual(result.args.slice(-2), ['--sample_solver', 'dpm++']);
    assert.ok(formatCommand(result).includes("'it'\\''s a $HOME; rm -rf test'"));
  });

  run('unknown options and missing values are rejected', () => {
    assert.throws(() => parseArgs(['--bogus']), /Unknown option/);
    assert.throws(() => parseArgs(['--prompt']), /needs a value/);
  });

  run('catalogue page is parsed without touching string contents', () => {
    const products = extractProducts(PAGE);
    assert.strictEqual(products.length, 3);
    assert.strictEqual(products[1].name, 'Lunar Pro LTE with 1.39" AMOLED, name: test');
    assert.deepStrictEqual(products[0], {
      brand: 'boAt',
      category: 'TWS Earbuds',
      name: 'Airdopes 141 ANC',
      mrp: 5990,
      image: 'https://example.com/a.jpg',
      features: ['32dB ANC', '42 Hours Playback'],
    });
  });

  run('catalogue extraction fails loudly on bad input', () => {
    assert.throws(() => extractProducts('<html></html>'), /No PRODUCTS array/);
    assert.throws(() => extractProducts('const PRODUCTS = [\n  {brand:alert(1)},\n];'), /Could not read product line/);
  });

  run('find matches every word and honours filters', () => {
    const products = extractProducts(PAGE);
    assert.strictEqual(findProducts(products, 'airdopes 141')[0].name, 'Airdopes 141 ANC');
    assert.strictEqual(findProducts(products, 'gps')[0].category, 'Smartwatches');
    assert.strictEqual(findProducts(products, 'soundbar', { brand: 'boat' }).length, 0);
    assert.strictEqual(findProducts(products, '', { brand: 'mivi' }).length, 1);
    assert.deepStrictEqual(stats(products).brands, { boAt: 2, Mivi: 1 });
  });

  console.log(`\nResults: Passed: ${passed}, Failed: ${failed}`);
  process.exit(failed > 0 ? 1 : 0);
}

runTests();
