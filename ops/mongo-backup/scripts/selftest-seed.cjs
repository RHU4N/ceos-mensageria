// Semeia dados FICTICIOS em um mongod local de teste e cria um usuario com senha aleatoria. Sem dados reais.
const path = require('path');
const driverDir = process.env.MONGO_DRIVER_DIR; // pasta node_modules/mongodb de qualquer projeto local
const { MongoClient } = require(driverDir);
(async () => {
  const port = process.env.SELFTEST_PORT, pass = process.env.SELFTEST_DBPASS;
  if (!port || !pass) throw new Error('variaveis ausentes');
  const c = new MongoClient(`mongodb://127.0.0.1:${port}`, { serverSelectionTimeoutMS: 15000 });
  await c.connect();
  const db = c.db('ceos_selftest');
  await db.collection('users').insertMany([1, 2, 3].map(n => ({ nome: `Usuario Ficticio ${n}`, email: `ficticio${n}@exemplo.invalid` })));
  await db.collection('historicos').insertMany([1, 2, 3, 4, 5].map(n => ({ expressao: `${n}+${n}`, resultado: n * 2 })));
  await db.collection('iot-measurements').insertMany([1, 2, 3, 4].map(n => ({ idempotencyKey: `evt-ficticio:s${n}`, valor: 20 + n })));
  await db.collection('iot-measurements').createIndex({ idempotencyKey: 1 }, { unique: true });
  await c.db('admin').command({ createUser: 'bkpuser', pwd: pass, roles: [{ role: 'read', db: 'ceos_selftest' }] });
  await c.close();
  console.log('seed ok');
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
