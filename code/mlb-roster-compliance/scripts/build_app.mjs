// Bundles the engine modules and the app into one self-contained HTML page with the data inline.
// No dependencies: each ES module is wrapped in a function and its imports become lookups.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const entry = path.join(root, 'src/app/app.js');
const order = [], seen = new Set();

function deps(file) {
  const src = fs.readFileSync(file, 'utf8');
  return [...src.matchAll(/^import\s+\{[^}]*\}\s+from\s+'([^']+)';/gm)].map(m => path.resolve(path.dirname(file), m[1]));
}
(function visit(f) { if (seen.has(f)) return; seen.add(f); deps(f).forEach(visit); order.push(f); })(entry);

const key = f => path.relative(root, f);
function wrap(file) {
  let src = fs.readFileSync(file, 'utf8');
  const exported = [];
  src = src.replace(/^import\s+\{([^}]*)\}\s+from\s+'([^']+)';/gm, (_, names, rel) => {
    const k = key(path.resolve(path.dirname(file), rel));
    const binds = names.split(',').map(s => s.trim()).filter(Boolean).map(s => s.replace(/\s+as\s+/, ': ')).join(', ');
    return `const { ${binds} } = __m[${JSON.stringify(k)}];`;
  });
  src = src.replace(/^export\s+(async\s+)?function\s+(\w+)/gm, (_, a, n) => { exported.push(n); return `${a || ''}function ${n}`; });
  src = src.replace(/^export\s+(const|let)\s+(\w+)/gm, (_, kw, n) => { exported.push(n); return `${kw} ${n}`; });
  src = src.replace(/^export\s+\{([^}]*)\};?/gm, (_, names) => { names.split(',').map(s => s.trim()).filter(Boolean).forEach(n => exported.push(n)); return ''; });
  if (/^\s*export\s/m.test(src)) throw new Error(`Unhandled export in ${key(file)}`);
  return `__m[${JSON.stringify(key(file))}] = (function () {\n${src}\nreturn { ${exported.join(', ')} };\n})();`;
}

const code = `(function () {\n'use strict';\nconst __m = {};\n${order.map(wrap).join('\n\n')}\n})();`;
const players = JSON.parse(fs.readFileSync(path.join(root, 'data/players.json'), 'utf8'));
const clubs = JSON.parse(fs.readFileSync(path.join(root, 'data/clubs.json'), 'utf8'));
const data = `window.APP_DATA = ${JSON.stringify({ players, clubs, built: new Date().toISOString().slice(0, 10) })};`;
const html = fs.readFileSync(path.join(root, 'src/app/template.html'), 'utf8')
  .replace('%%DATA%%', () => data.replace(/<\/script/gi, '<\\/script'))
  .replace('%%CODE%%', () => code.replace(/<\/script/gi, '<\\/script'));
fs.mkdirSync(path.join(root, 'dist'), { recursive: true });
const out = path.join(root, 'dist/compliance.html');
fs.writeFileSync(out, html);
console.log(`dist/compliance.html  ${(html.length / 1024).toFixed(0)} KB  modules: ${order.map(key).join(', ')}`);
