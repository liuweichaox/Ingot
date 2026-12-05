import assert from 'node:assert/strict';
import {readdirSync, readFileSync} from 'node:fs';
import {relative, resolve, sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import ts from 'typescript';

const root = fileURLToPath(new URL('../src/', import.meta.url));
const shared = new Set(['components', 'services', 'types', 'styles']);
const layer = path => relative(root, path).split(sep)[0];
const violations = [];
const graph = new Map();
const config = ts.readConfigFile(resolve(root, '../tsconfig.json'), ts.sys.readFile);
if (config.error) throw new Error(ts.flattenDiagnosticMessageText(config.error.messageText, '\n'));
const options = ts.parseJsonConfigFileContent(config.config, ts.sys, resolve(root, '..')).options;

function scan(directory) {
  for (const entry of readdirSync(directory, {withFileTypes: true})) {
    const path = resolve(directory, entry.name);
    if (entry.isDirectory()) { scan(path); continue; }
    if (!/\.[cm]?tsx?$/.test(path)) continue;
    graph.set(path, new Set());
    const source = ts.createSourceFile(path, readFileSync(path, 'utf8'), ts.ScriptTarget.Latest, true);
    function check(specifier) {
      if (!specifier || !ts.isStringLiteralLike(specifier)) return;
      const resolved = ts.resolveModuleName(specifier.text, path, options, ts.sys).resolvedModule;
      if (!resolved) return;
      const destination = resolve(resolved.resolvedFileName);
      const local = relative(root, destination);
      if (local === '..' || local.startsWith('..' + sep)) return;
      graph.get(path).add(destination);
      const target = layer(destination);
      const from = layer(path);
      if ((shared.has(from) && ['app', 'features'].includes(target)) ||
          (from === 'features' && target === 'app')) {
        violations.push(relative(root, path) + ' -> ' + specifier.text);
      }
    }
    function visit(node) {
      if (ts.isImportDeclaration(node) || ts.isExportDeclaration(node)) check(node.moduleSpecifier);
      if (ts.isCallExpression(node) && node.expression.kind === ts.SyntaxKind.ImportKeyword) check(node.arguments[0]);
      ts.forEachChild(node, visit);
    }
    visit(source);
  }
}
scan(root);
const visiting = new Set();
const visited = new Set();
function visitModule(path, chain = []) {
  if (visiting.has(path)) {
    violations.push('Circular dependency: ' + [...chain.slice(chain.indexOf(path)), path].map(p => relative(root, p)).join(' -> '));
    return;
  }
  if (visited.has(path)) return;
  visiting.add(path);
  for (const dependency of graph.get(path) ?? []) visitModule(dependency, [...chain, path]);
  visiting.delete(path);
  visited.add(path);
}
for (const path of graph.keys()) visitModule(path);
assert.deepEqual(violations, [], 'Web dependency boundaries violated');
console.log('Web dependency boundaries passed');
