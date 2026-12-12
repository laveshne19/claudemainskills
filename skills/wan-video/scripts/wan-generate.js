#!/usr/bin/env node
/**
 * Build and run a Wan2.2 generate.py command with sane defaults.
 *
 * Usage:
 *   node wan-generate.js --task ti2v --prompt "..." [--image product.jpg]
 *   node wan-generate.js --task t2v --prompt "..." --orientation portrait --quality 480
 *   node wan-generate.js --task s2v --image host.jpg --audio voice.wav --prompt "..."
 *   node wan-generate.js --task animate --src-root ./process_results [--replace]
 *   node wan-generate.js ... --dry-run        # print the command, run nothing
 *
 * Everything after a bare `--` is passed to generate.py untouched.
 */

'use strict';

const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const TASKS = {
  't2v-A14B': {
    model: 'Wan2.2-T2V-A14B',
    sizes: { '720': ['1280*720', '720*1280'], '480': ['832*480', '480*832'] },
    minVramGb: 80,
    fps: 16,
    needs: ['prompt'],
  },
  'i2v-A14B': {
    model: 'Wan2.2-I2V-A14B',
    sizes: { '720': ['1280*720', '720*1280'], '480': ['832*480', '480*832'] },
    minVramGb: 80,
    fps: 16,
    needs: ['image'],
  },
  'ti2v-5B': {
    model: 'Wan2.2-TI2V-5B',
    sizes: { '720': ['1280*704', '704*1280'] },
    minVramGb: 24,
    fps: 24,
    needs: ['prompt'],
  },
  's2v-14B': {
    model: 'Wan2.2-S2V-14B',
    sizes: { '720': ['1024*704', '704*1024'], '480': ['832*480', '480*832'] },
    minVramGb: 80,
    fps: 16,
    needs: ['image', 'audio'],
  },
  'animate-14B': {
    model: 'Wan2.2-Animate-14B',
    sizes: { '720': ['1280*720', '720*1280'] },
    minVramGb: 80,
    fps: 30,
    needs: ['srcRoot'],
  },
};

const ALIASES = {
  t2v: 't2v-A14B',
  i2v: 'i2v-A14B',
  ti2v: 'ti2v-5B',
  s2v: 's2v-14B',
  animate: 'animate-14B',
};

const VALUE_FLAGS = {
  '--task': 'task',
  '--prompt': 'prompt',
  '--image': 'image',
  '--audio': 'audio',
  '--pose-video': 'poseVideo',
  '--src-root': 'srcRoot',
  '--size': 'size',
  '--orientation': 'orientation',
  '--quality': 'quality',
  '--frames': 'frames',
  '--steps': 'steps',
  '--seed': 'seed',
  '--out': 'out',
  '--gpus': 'gpus',
  '--vram': 'vram',
  '--wan-home': 'wanHome',
};

const BOOL_FLAGS = {
  '--replace': 'replace',
  '--dry-run': 'dryRun',
  '--help': 'help',
  '-h': 'help',
};

function parseArgs(argv) {
  const opts = { passthrough: [] };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--') {
      opts.passthrough = argv.slice(i + 1);
      break;
    }
    if (BOOL_FLAGS[arg]) {
      opts[BOOL_FLAGS[arg]] = true;
    } else if (VALUE_FLAGS[arg]) {
      if (i + 1 >= argv.length) throw new Error(`${arg} needs a value`);
      opts[VALUE_FLAGS[arg]] = argv[i + 1];
      i += 1;
    } else {
      throw new Error(`Unknown option: ${arg}`);
    }
  }
  return opts;
}

function resolveTask(name) {
  const task = ALIASES[name] || name;
  if (!TASKS[task]) {
    throw new Error(`Unknown task "${name}". Use one of: ${Object.keys(ALIASES).join(', ')}`);
  }
  return task;
}

function resolveSize(task, opts) {
  const spec = TASKS[task];
  const all = Object.values(spec.sizes).flat();
  if (opts.size) {
    // s2v accepts any size generate.py knows; the others are checked upstream too.
    if (task !== 's2v-14B' && !all.includes(opts.size)) {
      throw new Error(`Size ${opts.size} is not supported by ${task}. Use: ${all.join(', ')}`);
    }
    return opts.size;
  }
  const quality = String(opts.quality || Object.keys(spec.sizes).sort().reverse()[0]);
  const pair = spec.sizes[quality];
  if (!pair) {
    throw new Error(`${task} has no ${quality}p mode. Use: ${Object.keys(spec.sizes).join(', ')}`);
  }
  const orientation = opts.orientation || 'landscape';
  if (!['landscape', 'portrait'].includes(orientation)) {
    throw new Error('--orientation must be landscape or portrait');
  }
  return orientation === 'portrait' ? pair[1] : pair[0];
}

function toInt(value, flag) {
  const number = Number(value);
  if (!Number.isInteger(number) || number < 0) throw new Error(`${flag} must be a whole number`);
  return number;
}

/** Total VRAM in GB per visible GPU, or [] when there is no usable NVIDIA GPU. */
function detectGpus() {
  const result = spawnSync(
    'nvidia-smi',
    ['--query-gpu=memory.total', '--format=csv,noheader,nounits'],
    { encoding: 'utf8' }
  );
  if (result.error || result.status !== 0) return [];
  return result.stdout
    .split('\n')
    .map(line => Number(line.trim()))
    .filter(mb => Number.isFinite(mb) && mb > 0)
    .map(mb => Math.round(mb / 1024));
}

function defaultWanHome() {
  return process.env.WAN_HOME || path.join(os.homedir(), '.cache', 'wan-video');
}

/**
 * Turn options into the exact process to spawn.
 * `hardware` is { gpus: number, vramGb: number } and is injected so this stays pure.
 */
function buildCommand(opts, hardware) {
  if (!opts.task) throw new Error('--task is required');
  const task = resolveTask(opts.task);
  const spec = TASKS[task];
  const wanHome = path.resolve(opts.wanHome || defaultWanHome());
  const repoDir = path.join(wanHome, 'Wan2.2');
  const python = path.join(wanHome, 'venv', 'bin', 'python');
  const ckptDir = path.join(wanHome, 'models', spec.model);

  for (const need of spec.needs) {
    if (!opts[need]) {
      const flag = Object.keys(VALUE_FLAGS).find(key => VALUE_FLAGS[key] === need);
      throw new Error(`${task} needs ${flag}`);
    }
  }

  const args = ['generate.py', '--task', task, '--ckpt_dir', ckptDir];
  if (task !== 'animate-14B') args.push('--size', resolveSize(task, opts));
  if (opts.prompt) args.push('--prompt', opts.prompt);
  for (const [key, flag] of [['image', '--image'], ['audio', '--audio'], ['poseVideo', '--pose_video']]) {
    if (opts[key]) args.push(flag, path.resolve(opts[key]));
  }
  if (task === 'animate-14B') {
    args.push('--src_root_path', path.resolve(opts.srcRoot), '--refert_num', '1');
    if (opts.replace) args.push('--replace_flag', '--use_relighting_lora');
  }
  if (opts.frames !== undefined) {
    const frames = toInt(opts.frames, '--frames');
    if (frames % 4 !== 1) throw new Error('--frames must be 4n+1 (for example 49, 81, 121)');
    args.push('--frame_num', String(frames));
  }
  if (opts.steps !== undefined) args.push('--sample_steps', String(toInt(opts.steps, '--steps')));
  if (opts.seed !== undefined) args.push('--base_seed', String(toInt(opts.seed, '--seed')));

  const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\..*/, '');
  const outFile = path.resolve(opts.out || path.join('wan-output', `${task}-${stamp}.mp4`));
  args.push('--save_file', outFile);

  const gpus = opts.gpus !== undefined ? toInt(opts.gpus, '--gpus') : hardware.gpus;
  const vramGb = opts.vram !== undefined ? toInt(opts.vram, '--vram') : hardware.vramGb;
  const warnings = [];
  let command = python;
  let commandArgs = args;

  if (gpus > 1) {
    // Multi-GPU: FSDP + Ulysses, as in the Wan2.2 README.
    args.push('--dit_fsdp', '--t5_fsdp', '--ulysses_size', String(gpus));
    commandArgs = ['-m', 'torch.distributed.run', '--nnodes', '1', '--nproc_per_node', String(gpus), ...args];
  } else if (vramGb < 80) {
    args.push('--offload_model', 'True', '--convert_model_dtype', '--t5_cpu');
  }
  if (gpus <= 1 && vramGb > 0 && vramGb < spec.minVramGb) {
    warnings.push(
      `${task} is documented for ${spec.minVramGb} GB of VRAM and this GPU has ${vramGb} GB. ` +
      'It may run out of memory; ti2v is the model that fits 24 GB cards.'
    );
  }
  args.push(...opts.passthrough);

  return { task, command, args: commandArgs, cwd: repoDir, python, ckptDir, outFile, warnings, gpus, vramGb };
}

function shellQuote(value) {
  return /^[A-Za-z0-9_./:=*-]+$/.test(value) ? value : `'${value.replace(/'/g, "'\\''")}'`;
}

function formatCommand(plan) {
  return `cd ${shellQuote(plan.cwd)} && ${[plan.command, ...plan.args].map(shellQuote).join(' ')}`;
}

function usage() {
  return [
    'Usage: node wan-generate.js --task <t2v|i2v|ti2v|s2v|animate> [options]',
    '',
    '  --prompt <text>          what happens in the video',
    '  --image <file>           first frame (i2v, ti2v) or reference person (s2v)',
    '  --audio <file>           speech or song driving s2v',
    '  --pose-video <file>      optional pose guide for s2v',
    '  --src-root <dir>         preprocessed folder for animate',
    '  --replace                animate: swap the character into the source video',
    '  --orientation <o>        landscape (default) or portrait',
    '  --quality <480|720>      resolution tier, default is the best the model has',
    '  --size <W*H>             exact size, overrides the two options above',
    '  --frames <n>             frame count, must be 4n+1',
    '  --steps <n>              sampling steps',
    '  --seed <n>               fixed seed for repeatable results',
    '  --out <file.mp4>         output path (default ./wan-output/<task>-<time>.mp4)',
    '  --gpus <n> --vram <gb>   override hardware detection',
    '  --wan-home <dir>         install root (default $WAN_HOME or ~/.cache/wan-video)',
    '  --dry-run                print the command and exit',
  ].join('\n');
}

function main(argv) {
  let opts;
  try {
    opts = parseArgs(argv);
  } catch (error) {
    console.error(`[wan-generate] ${error.message}\n\n${usage()}`);
    return 2;
  }
  if (opts.help || argv.length === 0) {
    console.log(usage());
    return 0;
  }

  const vram = detectGpus();
  const hardware = { gpus: vram.length, vramGb: vram.length ? Math.min(...vram) : 0 };
  let plan;
  try {
    plan = buildCommand(opts, hardware);
  } catch (error) {
    console.error(`[wan-generate] ${error.message}`);
    return 2;
  }
  plan.warnings.forEach(warning => console.error(`[wan-generate] warning: ${warning}`));

  if (opts.dryRun) {
    console.log(formatCommand(plan));
    return 0;
  }
  if (plan.gpus === 0) {
    console.error(
      '[wan-generate] No NVIDIA GPU found on this machine. Wan2.2 cannot render on CPU.\n' +
      'Run this on a GPU box, or use the rented GPU route described in SKILL.md.'
    );
    return 3;
  }
  for (const [label, target] of [['Wan2.2 code', plan.cwd], ['Python env', plan.python], ['weights', plan.ckptDir]]) {
    if (!fs.existsSync(target)) {
      console.error(`[wan-generate] Missing ${label} at ${target}. Run scripts/setup.sh ${plan.task} first.`);
      return 3;
    }
  }

  fs.mkdirSync(path.dirname(plan.outFile), { recursive: true });
  console.error(`[wan-generate] ${formatCommand(plan)}`);
  const result = spawnSync(plan.command, plan.args, { cwd: plan.cwd, stdio: 'inherit' });
  if (result.error) {
    console.error(`[wan-generate] ${result.error.message}`);
    return 1;
  }
  if (result.status === 0) console.log(plan.outFile);
  return result.status === null ? 1 : result.status;
}

if (require.main === module) {
  process.exit(main(process.argv.slice(2)));
}

module.exports = { TASKS, ALIASES, parseArgs, resolveTask, resolveSize, buildCommand, formatCommand, detectGpus };
