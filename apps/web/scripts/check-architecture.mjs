import assert from 'node:assert/strict';
import {readdirSync, readFileSync} from 'node:fs';
import {dirname, relative, resolve, sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import ts from 'typescript';

const root = fileURLToPath(new URL('../src/', import.meta.url));
const shared = new Set(['components', 'services', 'types', 'styles']);
const layer = path => relative(root, path).split(sep)[0];
const violations = [];

function scan(directory) {
  for (const entry of readdirSync(directory, {withFileTypes: true})) {
    const path = resolve(directory, entry.name);
    if (entry.isDirectory()) { scan(path); continue; }
    if (!/\.[cm]?tsx?$/.test(path)) continue;
    const source = ts.createSourceFile(path, readFileSync(path, 'utf8'), ts.ScriptTarget.Latest, true);
    function check(specifier) {
      if (!specifier || !ts.isStringLiteralLike(specifier) || !specifier.text.startsWith('.')) return;
      const target = layer(resolve(dirname(path), specifier.text));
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
assert.deepEqual(violations, [], 'Web dependency boundaries violated');
console.log('Web dependency boundaries passed');
