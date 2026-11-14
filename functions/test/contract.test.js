const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const backend = process.env.CEOS_BACKEND_ROOT || path.resolve(__dirname, '../../../LoginAPICeos');
test('Contrato e fixture são idênticos nos dois repositórios', { skip: !fs.existsSync(backend) }, () => {
  for (const [local, remote] of [['../src/eventContract.js', 'src/application/contracts/IoTEventContract.js'],
    ['./fixtures/event-v1.json', 'tests/fixtures/event-v1.json']]) {
    const read = (file) => fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
    assert.equal(read(path.resolve(__dirname, local)), read(path.join(backend, remote)));
  }
});
