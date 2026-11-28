// Simulador ponta a ponta do firmware (substitui o Wokwi em teste automatizado):
// main.py v2.2 ORIGINAL num ESP32 simulado (firmware/wokwi-micropython/sim/esp32_sim.py)
// + LoginAPICeos real (Mongo em memória) + Azure Functions real (Core Tools) + Azurite (fila).
// Nada toca produção. Uso: npm run test:firmware-e2e (LoginAPICeos ao lado ou CEOS_BACKEND_ROOT).
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const http = require("node:http");
const { spawn } = require("node:child_process");
const { randomBytes, randomUUID } = require("node:crypto");

const functionsRoot = path.resolve(__dirname, "../..");
const firmwareRoot = path.resolve(functionsRoot, "../firmware/wokwi-micropython");
const backendRoot = path.resolve(
  process.env.CEOS_BACKEND_ROOT || path.join(functionsRoot, "../../LoginAPICeos"),
);
const simDir = fs.mkdtempSync(path.join(functionsRoot, ".runtime-test-fw-"));
const resolveIn = (root, n) => require.resolve(n, { paths: [root] });
const { QueueClient } = require(resolveIn(functionsRoot, "@azure/storage-queue"));
const { MongoMemoryServer } = require(resolveIn(backendRoot, "mongodb-memory-server"));
const mongoose = require(resolveIn(backendRoot, "mongoose"));

const children = [];
let hostLog = "", fwLog = "", mongo, backend;
const delay = (ms) => new Promise((r) => setTimeout(r, ms));
const ok = (msg) => console.log("✔ " + msg);
async function until(check, label, timeout = 90000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await check(); if (v) return v; await delay(300); }
  throw new Error("Tempo esgotado: " + label);
}
function start(cmd, args, opts = {}, sink = "host") {
  const child = spawn(cmd, args, { windowsHide: true, stdio: ["ignore", "pipe", "pipe"], ...opts });
  const add = (c) => {
    if (sink === "fw") fwLog += c.toString();
    else hostLog = (hostLog + c.toString()).slice(-80000);
  };
  child.stdout.on("data", add);
  child.stderr.on("data", add);
  children.push(child);
  return child;
}
const fwCount = (re) => (fwLog.match(new RegExp(re, "g")) || []).length;
const codes = () => [...fwLog.matchAll(/^\s+([2-9A-Z]{4}-[2-9A-Z]{4})\s*$/gm)].map((m) => m[1]);

async function run() {
  process.env.NODE_ENV = "test";
  process.env.JWT_SECRET = randomBytes(48).toString("hex");
  process.env.CEOS_SERVICE_KEY = randomBytes(32).toString("hex");
  process.env.CEOS_IOT_COMMANDS_ENABLED = "true";
  mongo = await MongoMemoryServer.create({ instance: { launchTimeout: 90000 } });
  process.env.MONGO_URI = mongo.getUri();
  process.env.MONGODB_DATABASE = "ceos_fw_sim_" + randomBytes(4).toString("hex");
  await mongoose.connect(process.env.MONGO_URI, { dbName: process.env.MONGODB_DATABASE });
  const app = require(path.join(backendRoot, "index.js"));
  const User = require(path.join(backendRoot, "src/domain/entities/User"));
  const Measurement = require(path.join(backendRoot, "src/domain/entities/IoTMeasurement"));
  await Measurement.init();
  const models = require(path.join(backendRoot, "src/domain/entities/IoTPlatform"));
  for (const m of Object.values(models)) await m.init();
  const user = await User.create({ nome: "Aluno Fatec", email: "aluno@test.invalid", senhaHash: "x".repeat(60) });
  const Provider = require(path.join(backendRoot, "src/infrastructure/providers/JwtTokenProvider"));
  const token = new Provider().generateTokenPair(String(user._id), user.email, 0).accessToken;
  backend = http.createServer(app);
  await new Promise((r) => backend.listen(0, "127.0.0.1", r));
  const backendUrl = "http://127.0.0.1:" + backend.address().port;
  const api = async (p, method = "GET", body, headers = {}) => {
    const res = await fetch(backendUrl + p, {
      method,
      headers: { "content-type": "application/json", authorization: "Bearer " + token, ...headers },
      ...(body && { body: JSON.stringify(body) }),
    });
    return { status: res.status, body: await res.json() };
  };

  // Fila (Azurite) + Azure Functions reais
  const runtimeRoot = simDir;
  const [bp, qp, tp] = [11100, 11101, 11102];
  start(process.execPath, [resolveIn(functionsRoot, "azurite/dist/src/azurite.js"), "--silent",
    "--location", path.join(runtimeRoot, "storage"), "--blobHost", "127.0.0.1", "--queueHost", "127.0.0.1",
    "--tableHost", "127.0.0.1", "--blobPort", String(bp), "--queuePort", String(qp), "--tablePort", String(tp)]);
  const key = require(resolveIn(functionsRoot, "azurite/dist/src/common/utils/constants")).EMULATOR_ACCOUNT_KEY.toString("base64");
  const storage = `DefaultEndpointsProtocol=http;AccountName=devstoreaccount1;AccountKey=${key};` +
    `BlobEndpoint=http://127.0.0.1:${bp}/devstoreaccount1;QueueEndpoint=http://127.0.0.1:${qp}/devstoreaccount1;` +
    `TableEndpoint=http://127.0.0.1:${tp}/devstoreaccount1;`;
  const queue = new QueueClient(storage, "ceos-iot-medicoes");
  await until(async () => { try { await queue.create(); return true; } catch { return false; } }, "Azurite");
  const funcPort = 17171;
  start(path.join(functionsRoot, "node_modules/azure-functions-core-tools/bin", process.platform === "win32" ? "func.exe" : "func"),
    ["start", "--port", String(funcPort)], {
      cwd: functionsRoot,
      env: {
        ...process.env, AzureWebJobsStorage: storage, FUNCTIONS_WORKER_RUNTIME: "node",
        CEOS_BACKEND_URL: backendUrl, CEOS_ALLOW_LOCAL_HTTP: "true",
        AzureFunctionsJobHost__extensions__queues__visibilityTimeout: "00:00:01",
        AzureFunctionsJobHost__extensions__queues__maxPollingInterval: "00:00:01",
        FUNCTIONS_CORE_TOOLS_TELEMETRY_OPTOUT: "1", "AzureWebJobs.processar_medicao_ceos.Disabled": "false",
      },
    });
  const funcUrl = "http://127.0.0.1:" + funcPort;
  await until(async () => { try { return (await fetch(funcUrl + "/admin/host/status")).ok; } catch { return false; } }, "Functions host", 240000);
  ok("pilha local no ar: LoginAPI (Mongo em memória), Azurite e Azure Functions");

  // ESP32 simulado com o main.py v2.2 original
  const botao = path.join(simDir, "botao.press");
  if (fs.existsSync(botao)) fs.unlinkSync(botao);
  const [py, ...pyArgs] = process.platform === "win32" ? ["py", "-3"] : ["python3"];
  start(py, [...pyArgs, "-u", "-I", path.join(firmwareRoot, "sim/esp32_sim.py"), firmwareRoot, backendUrl, funcUrl, botao], {}, "fw");

  // 1) firmware mostra o código
  const code = await until(() => codes()[0], "código no Serial", 60000);
  assert.match(fwLog, /No CEOS: Meu IoT > Adicionar dispositivo/);
  assert.doesNotMatch(fwLog, /deviceToken|pollSecret/i);
  ok(`firmware exibiu o código ${code} no Serial (sem token ou segredo impresso)`);

  // 2) usuário digita o código na Web (mesmas rotas da tela "Adicionar dispositivo")
  const preview = await api("/iot/claims/lookup", "POST", { code: code.toLowerCase().replace("-", "") });
  assert.equal(preview.status, 200, JSON.stringify(preview.body));
  const confirmed = await api("/iot/claims/confirm", "POST", { code, nome: "Estação do laboratório" });
  assert.equal(confirmed.status, 201, JSON.stringify(confirmed.body));
  ok("usuário consultou e confirmou o código (rotas /iot/claims/lookup e /confirm)");

  // 3) firmware recebe a credencial sozinho
  await until(() => fwLog.includes("ASSOCIADO COM SUCESSO!"), "associação no firmware", 30000);
  await until(() => fwLog.includes("DISPOSITIVO PRONTO!"), "firmware pronto", 10000);
  const devices = await api("/iot/devices");
  const device = devices.body.data.find((d) => d.nome === "Estação do laboratório");
  assert.ok(device, "dispositivo na conta do usuário");
  assert.equal(device.status, "ACTIVE");
  ok(`firmware associado (deviceId ${device.id || device.deviceId}), credencial só na RAM; dispositivo ACTIVE na conta`);
  const deviceId = device.id || device.deviceId;

  // 4) usuário pede leitura no painel -> READ_ONCE -> Function -> fila -> LoginAPI -> Mongo
  const req = await api(`/iot/devices/${deviceId}/requests`, "POST", undefined, { "idempotency-key": randomUUID() });
  assert.ok([200, 201, 202].includes(req.status), JSON.stringify(req.body));
  const requestId = req.body.data.requestId;
  await until(async () => (await models.ReadRequest.findOne({ requestId }))?.status === "COMPLETED", "leitura COMPLETED", 60000);
  assert.match(fwLog, /READ_ONCE recebido/);
  assert.match(fwLog, /AZURE HTTP: 202/);
  const n1 = await Measurement.countDocuments({ deviceId });
  assert.equal(n1, 4, "4 medições (DHT22 temp/umidade, BMP180 temp/pressão)");
  ok("leitura pedida no painel: firmware recebeu READ_ONCE, Azure respondeu 202, fila processou, 4 medições gravadas, pedido COMPLETED");

  // 5) botão verde -> medição espontânea
  const aceitos = fwCount("ACEITO PARA PROCESSAMENTO");
  fs.writeFileSync(botao, "1");
  await until(() => fwCount("ACEITO PARA PROCESSAMENTO") > aceitos, "envio pelo botão", 30000);
  await until(async () => (await Measurement.countDocuments({ deviceId })) === 8, "medição do botão gravada", 60000);
  ok("botão verde: nova medição aceita (202) e gravada (8 medições no total, sem duplicar)");

  // 6) estado de conexão e valores visíveis para o usuário
  const listed = (await api("/iot/devices")).body.data.find((d) => (d.id || d.deviceId) === deviceId);
  assert.equal(listed.conexao, "CONECTADO", JSON.stringify(listed.conexao));
  assert.ok(listed.ultimaMedicao);
  const pressoes = await Measurement.find({ deviceId, sensorId: "bmp180-pressao" }).lean();
  assert.ok(pressoes.every((m) => Math.abs(m.valor - 1013.25) < 0.01), "pressão em hPa");
  ok(`painel mostra "${listed.conexao}" e última medição; pressão gravada em hPa (1013,25)`);

  // 7) usuário desconecta -> firmware percebe e volta a pedir código
  const revoked = await api(`/iot/devices/${deviceId}/revoke`, "POST");
  assert.equal(revoked.status, 200, JSON.stringify(revoked.body));
  await until(() => fwLog.includes("Credencial recusada"), "firmware perceber revogação", 30000);
  await until(() => codes().length >= 2, "novo código após revogação", 30000);
  assert.notEqual(codes()[1], code);
  ok(`usuário clicou em Desconectar: firmware recusado (401) e gerou novo código ${codes()[1]}`);
}

run()
  .then(() => console.log("\nRESULTADO: firmware v2.2 aprovado de ponta a ponta no simulador local"))
  .catch((error) => {
    process.exitCode = 1;
    console.error("\nFALHOU:", error.message);
    console.error("--- Serial do ESP32 (fim) ---\n" + fwLog.split(/\r?\n/).slice(-40).join("\n"));
    console.error("--- host (fim) ---\n" + hostLog.split(/\r?\n/).filter((l) => !/key|secret|connectionstring|password|token/i.test(l)).slice(-25).join("\n"));
  })
  .finally(async () => {
    fs.writeFileSync(path.join(simDir, "serial-esp32.log"), fwLog);
    for (const child of children.reverse()) {
      if (process.platform === "win32" && child.pid)
        await new Promise((r) => { const s = spawn("taskkill", ["/pid", String(child.pid), "/t", "/f"], { windowsHide: true, stdio: "ignore" }); s.on("exit", r); s.on("error", r); });
      else child.kill("SIGTERM");
    }
    if (backend) await new Promise((r) => backend.close(r));
    await mongoose.disconnect().catch(() => {});
    if (mongo) await mongo.stop();
  });
