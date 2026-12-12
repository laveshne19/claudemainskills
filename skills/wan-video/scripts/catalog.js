#!/usr/bin/env node
/**
 * Product catalogue helper for the wan-video skill.
 *
 *   node catalog.js extract <catalogue.html> [out.json]   # catalogue page -> JSON
 *   node catalog.js find <words...> [--brand B] [--category C] [--limit N]
 *   node catalog.js stats
 *
 * The JSON lives outside the repo by default ($WAN_CATALOG or
 * ~/.claude/wan-video/tech-catalogue.json) because it is business data.
 */

'use strict';

const fs = require('fs');
const os = require('os');
const path = require('path');

const KEYS = ['brand', 'sub', 'name', 'mrp', 'img', 'features'];

function defaultCatalogPath() {
  return process.env.WAN_CATALOG || path.join(os.homedir(), '.claude', 'wan-video', 'tech-catalogue.json');
}

/**
 * Pull the PRODUCTS array out of the catalogue page without evaluating it.
 * Each product sits on one line as a JS object literal with bare keys; we
 * quote the known keys and hand the line to JSON.parse, so nothing runs.
 */
function extractProducts(html) {
  const start = html.indexOf('const PRODUCTS = [');
  if (start === -1) throw new Error('No PRODUCTS array found in the page');
  const end = html.indexOf('\n];', start);
  if (end === -1) throw new Error('PRODUCTS array is not terminated');

  const keyPattern = new RegExp(`([{,]\\s*)(${KEYS.join('|')}):`, 'g');
  const products = [];
  for (const raw of html.slice(start, end).split('\n').slice(1)) {
    const line = raw.trim().replace(/,$/, '');
    if (!line) continue;
    let item;
    try {
      item = JSON.parse(quoteKeys(line, keyPattern));
    } catch (_error) {
      throw new Error(`Could not read product line: ${line.slice(0, 80)}`);
    }
    products.push({
      brand: String(item.brand),
      category: String(item.sub),
      name: String(item.name),
      mrp: Number(item.mrp),
      image: String(item.img),
      features: Array.isArray(item.features) ? item.features.map(String) : [],
    });
  }
  if (!products.length) throw new Error('PRODUCTS array is empty');
  return products;
}

/** Quote bare keys, leaving anything inside a string literal alone. */
function quoteKeys(line, keyPattern) {
  let out = '';
  let cursor = 0;
  const stringPattern = /"(?:[^"\\]|\\.)*"/g;
  let match;
  while ((match = stringPattern.exec(line)) !== null) {
    out += line.slice(cursor, match.index).replace(keyPattern, '$1"$2":') + match[0];
    cursor = match.index + match[0].length;
  }
  return out + line.slice(cursor).replace(keyPattern, '$1"$2":');
}

function findProducts(products, query, filters = {}) {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  const same = (a, b) => a.toLowerCase() === b.toLowerCase();
  return products
    .filter(p => !filters.brand || same(p.brand, filters.brand))
    .filter(p => !filters.category || same(p.category, filters.category))
    .map(p => {
      const name = p.name.toLowerCase();
      const rest = `${p.brand} ${p.category} ${p.features.join(' ')}`.toLowerCase();
      if (!words.every(word => name.includes(word) || rest.includes(word))) return null;
      // Name hits outrank feature hits, shorter names outrank longer ones.
      const score = words.filter(word => name.includes(word)).length * 10 - name.length / 100;
      return { product: p, score };
    })
    .filter(Boolean)
    .sort((a, b) => b.score - a.score)
    .slice(0, filters.limit || 10)
    .map(entry => entry.product);
}

function stats(products) {
  const count = key => products.reduce((acc, p) => ({ ...acc, [p[key]]: (acc[p[key]] || 0) + 1 }), {});
  return { products: products.length, brands: count('brand'), categories: count('category') };
}

function loadCatalog(file = defaultCatalogPath()) {
  if (!fs.existsSync(file)) {
    throw new Error(`No catalogue at ${file}. Run: node catalog.js extract <catalogue.html>`);
  }
  return JSON.parse(fs.readFileSync(file, 'utf8')).products;
}

function main(argv) {
  const [command, ...rest] = argv;
  try {
    if (command === 'extract') {
      if (!rest[0]) throw new Error('extract needs the path of the saved catalogue page');
      const products = extractProducts(fs.readFileSync(rest[0], 'utf8'));
      const out = path.resolve(rest[1] || defaultCatalogPath());
      fs.mkdirSync(path.dirname(out), { recursive: true });
      const payload = { source: 'The Tech Catalogue', extractedAt: new Date().toISOString(), products };
      fs.writeFileSync(out, `${JSON.stringify(payload, null, 2)}\n`);
      console.log(`${products.length} products written to ${out}`);
      return 0;
    }
    if (command === 'find') {
      const filters = {};
      const words = [];
      for (let i = 0; i < rest.length; i += 1) {
        if (rest[i] === '--brand') filters.brand = rest[++i];
        else if (rest[i] === '--category') filters.category = rest[++i];
        else if (rest[i] === '--limit') filters.limit = Number(rest[++i]);
        else words.push(rest[i]);
      }
      console.log(JSON.stringify(findProducts(loadCatalog(), words.join(' '), filters), null, 2));
      return 0;
    }
    if (command === 'stats') {
      console.log(JSON.stringify(stats(loadCatalog()), null, 2));
      return 0;
    }
    console.log('Usage: node catalog.js <extract <page.html> [out.json] | find <words> | stats>');
    return command ? 2 : 0;
  } catch (error) {
    console.error(`[wan-catalog] ${error.message}`);
    return 1;
  }
}

if (require.main === module) {
  process.exit(main(process.argv.slice(2)));
}

module.exports = { extractProducts, findProducts, stats, defaultCatalogPath };
