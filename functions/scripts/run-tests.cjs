// `npm test` roda os testes unitários com node:test; `npm test -- --coverage` adiciona a
// cobertura nativa do Node com limite de 100% (linhas, ramos e funções) sobre src/.
const { spawnSync } = require('node:child_process');

const args = process.argv.slice(2);
const coverage = args.includes('--coverage');
const nodeArgs = ['--test'];
if (coverage) {
  nodeArgs.push(
    '--experimental-test-coverage',
    '--test-coverage-include=src/**/*.js',
    '--test-coverage-lines=100',
    '--test-coverage-branches=100',
    '--test-coverage-functions=100',
  );
}
nodeArgs.push(...args.filter((arg) => arg !== '--coverage'), 'test/*.test.js');
const result = spawnSync(process.execPath, nodeArgs, { stdio: 'inherit' });
process.exit(result.status ?? 1);
