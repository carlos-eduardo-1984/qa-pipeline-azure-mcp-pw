// Política dos specs via AST do TypeScript: nenhum skip e nenhuma asserção enfraquecida.
// Uso: node check_spec.mjs <novo.spec.ts> <ID,ID,...> [antigo.spec.ts]
import { readFileSync } from 'node:fs';
import ts from 'typescript';

const BANNED = new Set(['skip', 'fixme', 'only', 'fail']);
const [file, ids, previous] = process.argv.slice(2);
const problems = new Set();

function analyze(path, report) {
  const source = ts.createSourceFile(path, readFileSync(path, 'utf8'), ts.ScriptTarget.Latest, true);
  const add = (msg) => report && problems.add(msg);
  const tests = new Map();
  if (report) for (const d of source.parseDiagnostics ?? []) add(`sintaxe: ${d.messageText}`);

  const matcherOf = (call) => {
    let node = call.expression;
    const chain = [];
    while (ts.isPropertyAccessExpression(node)) {
      chain.unshift(node.name.text);
      node = node.expression;
    }
    if (!chain.length || !ts.isCallExpression(node)) return null;
    if (!/^expect(\.soft|\.poll)?$/.test(node.expression.getText(source))) return null;
    return { target: node.arguments[0], text: `${chain.join('.')}(${call.arguments.map((a) => a.getText(source)).join(',')})` };
  };

  const collect = (body) => {
    const found = [];
    const walk = (n) => {
      if (ts.isCallExpression(n)) {
        const m = matcherOf(n);
        if (m) found.push(m);
        // callbacks só contam dentro de test.step
        if (n.expression.getText(source) !== 'test.step' && n.arguments.some(ts.isFunctionLike)) return;
      }
      if (ts.isReturnStatement(n)) add('return antecipado no teste');
      if (ts.isIterationStatement(n, false) || ts.isFunctionLike(n) && !ts.isCallExpression(n.parent)) return;
      ts.forEachChild(n, walk);
    };
    ts.forEachChild(body, walk);
    return found;
  };

  const visit = (n) => {
    if (ts.isImportDeclaration(n) && n.moduleSpecifier.text !== '../fixtures') add('import fora de ../fixtures');
    if (ts.isPropertyAccessExpression(n) && BANNED.has(n.name.text)) add(`uso de .${n.name.text}`);
    if (ts.isPropertyAccessExpression(n) && n.name.text === 'catch') add('.catch() engole falhas');
    if (ts.isElementAccessExpression(n) && /^(test|testInfo|test\.info\(\))$/.test(n.expression.getText(source))) add('acesso dinâmico a test');
    if (ts.isBindingElement(n) && BANNED.has((n.propertyName ?? n.name).getText(source))) add('desestruturação de skip/fixme');
    if (ts.isIfStatement(n) || ts.isSwitchStatement(n) || ts.isConditionalExpression(n)) add('fluxo condicional');
    if (ts.isTryStatement(n)) add('try/catch engole falhas');
    if (ts.isIdentifier(n) && n.text === 'test' && !ts.isImportSpecifier(n.parent)
        && !(ts.isPropertyAccessExpression(n.parent) && n.parent.expression === n)
        && !(ts.isCallExpression(n.parent) && n.parent.expression === n)) add('alias de test');

    if (ts.isCallExpression(n) && n.expression.getText(source) === 'test') {
      const [title, ...rest] = n.arguments;
      const body = rest.at(-1);
      const id = title && ts.isStringLiteralLike(title) && title.text.match(/^\[([^\]]+)\]/)?.[1];
      if (!id || !body || !ts.isFunctionLike(body) || !body.body) add('test() precisa de título literal com [ID] e função');
      else {
        if (tests.has(id)) add(`ID duplicado: ${id}`);
        const matchers = collect(body.body);
        if (!matchers.length) add(`${id} sem asserção direta`);
        for (const m of matchers) {
          if (m.target && (ts.isLiteralExpression(m.target) || [ts.SyntaxKind.TrueKeyword, ts.SyntaxKind.FalseKeyword].includes(m.target.kind)))
            add(`${id}: asserção sobre valor fixo`);
        }
        tests.set(id, matchers.map((m) => m.text));
      }
    }
    ts.forEachChild(n, visit);
  };
  visit(source);
  return tests;
}

const current = analyze(file, true);
const expected = ids.split(',');
for (const id of expected) if (!current.has(id)) problems.add(`caso ausente: ${id}`);
for (const id of current.keys()) if (!expected.includes(id)) problems.add(`caso não previsto: ${id}`);
if (previous) {
  for (const [id, matchers] of analyze(previous, false)) {
    const rest = [...(current.get(id) ?? [])];
    for (const m of matchers) {
      const i = rest.indexOf(m);
      if (i < 0) problems.add(`${id}: resultado esperado alterado ou removido: ${m}`);
      else rest.splice(i, 1);
    }
  }
}
console.log(JSON.stringify([...problems]));
