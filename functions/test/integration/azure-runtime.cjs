// Serviços reais e isolados: Functions host + Azurite + Express + MongoDB local.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const http = require("node:http");
const { spawn } = require("node:child_process");
const { randomUUID, randomBytes } = require("node:crypto");
const { QueueClient } = require("@azure/storage-queue");
const {
  normalizeWeatherReading,
} = require("../../src/normalizeWeatherReading");
const { parseQueueEvent } = require("../../src/eventContract");
const { replay, fingerprint } = require("../../scripts/poison.cjs");

const functionsRoot = path.resolve(__dirname, "../..");
const backendRoot = path.resolve(
  process.env.CEOS_BACKEND_ROOT ||
    path.join(functionsRoot, "../../LoginAPICeos"),
);
const backendRequire = (name) =>
  require(require.resolve(name, { paths: [backendRoot] }));
const { MongoMemoryServer } = backendRequire("mongodb-memory-server");
const mongoose = backendRequire("mongoose");
const runtimeRoot = fs.mkdtempSync(path.join(functionsRoot, ".runtime-test-"));
const children = [];
let mongo,
  backend,
  hostLog = "",
  failures = 0;
const evidence = {
  ambiente: "local isolado",
  runtime: process.version,
  testes: [],
};
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
async function until(check, label, timeout = 90000) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    const result = await check();
    if (result) return result;
    await delay(300);
  }
  throw new Error("Tempo esgotado: " + label);
}
function start(command, args, options = {}) {
  const child = spawn(command, args, {
    windowsHide: true,
    stdio: ["ignore", "pipe", "pipe"],
    ...options,
  });
  child.on("error", (error) => {
    hostLog += "\nPROCESS_ERROR:" + error.code;
  });
  child.stdout.on("data", (chunk) => {
    hostLog = (hostLog + chunk.toString()).slice(-80000);
  });
  child.stderr.on("data", (chunk) => {
    hostLog = (hostLog + chunk.toString()).slice(-80000);
  });
  children.push(child);
  return child;
}
function record(name, info = {}) {
  evidence.testes.push({ nome: name, resultado: "aprovado", ...info });
  console.log(JSON.stringify(evidence.testes.at(-1)));
}
async function run() {
  process.env.NODE_ENV = "test";
  process.env.JWT_SECRET = randomBytes(48).toString("hex");
  process.env.CEOS_SERVICE_KEY = randomBytes(32).toString("hex");
  process.env.CEOS_IOT_COMMANDS_ENABLED = "true";
  mongo = await MongoMemoryServer.create({ instance: { launchTimeout: 90000 } });
  process.env.MONGO_URI = mongo.getUri();
  process.env.MONGODB_DATABASE =
    "ceos_test_queue_" + randomBytes(6).toString("hex");
  await mongoose.connect(process.env.MONGO_URI, {
    dbName: process.env.MONGODB_DATABASE,
  });
  const app = require(path.join(backendRoot, "index.js"));
  const User = require(path.join(backendRoot, "src/domain/entities/User"));
  const Model = require(
    path.join(backendRoot, "src/domain/entities/IoTMeasurement"),
  );
  await Model.init();
  const platformModels = require(
    path.join(backendRoot, "src/domain/entities/IoTPlatform"),
  );
  for (const model of Object.values(platformModels)) await model.init();
  const owner = await User.create({
    nome: "Runtime IoT",
    email: "runtime@test.invalid",
    senhaHash: "x".repeat(60),
  });
  process.env.CEOS_DEVICE_OWNERS = JSON.stringify({
    "wokwi-esp32-001": String(owner._id),
  });
  const Provider = require(
    path.join(backendRoot, "src/infrastructure/providers/JwtTokenProvider"),
  );
  const token = new Provider().generateTokenPair(
    String(owner._id),
    owner.email,
    0,
  ).accessToken;
  backend = http.createServer((req, res) => {
    if (req.url === "/iot/internal/measurements" && failures > 0) {
      failures--;
      req.resume();
      res.writeHead(503, { "content-type": "application/json" });
      return res.end('{"success":false}');
    }
    app(req, res);
  });
  await new Promise((resolve) => backend.listen(0, "127.0.0.1", resolve));
  const backendUrl = "http://127.0.0.1:" + backend.address().port;
  // Portas dedicadas evitam interferir com emuladores ou filas de desenvolvimento.
  const blobPort = 11000,
    queuePort = 11001,
    tablePort = 11002;
  start(process.execPath, [
    require.resolve("azurite/dist/src/azurite.js"),
    "--silent",
    "--location",
    path.join(runtimeRoot, "storage"),
    "--blobHost",
    "127.0.0.1",
    "--queueHost",
    "127.0.0.1",
    "--tableHost",
    "127.0.0.1",
    "--blobPort",
    String(blobPort),
    "--queuePort",
    String(queuePort),
    "--tablePort",
    String(tablePort),
  ]);
  // A chave padrão pública do Azurite é um dado de emulador, nunca uma credencial Azure.
  const defaultConnection =
    require("azurite/dist/src/common/utils/constants").EMULATOR_ACCOUNT_KEY.toString(
      "base64",
    );
  assert.ok(defaultConnection, "Chave pública do emulador disponível");
  const storage =
    "DefaultEndpointsProtocol=http;AccountName=devstoreaccount1;AccountKey=" +
    defaultConnection +
    ";BlobEndpoint=http://127.0.0.1:" +
    blobPort +
    "/devstoreaccount1;QueueEndpoint=http://127.0.0.1:" +
    queuePort +
    "/devstoreaccount1;TableEndpoint=http://127.0.0.1:" +
    tablePort +
    "/devstoreaccount1;";
  const queue = new QueueClient(storage, "ceos-iot-medicoes");
  const poison = new QueueClient(storage, "ceos-iot-medicoes-poison");
  await until(async () => {
    try {
      await queue.create();
      return true;
    } catch {
      return false;
    }
  }, "Azurite");
  assert.equal(await poison.exists(), false);
  const coreTools = path.join(
    functionsRoot,
    "node_modules/azure-functions-core-tools/bin",
    process.platform === "win32" ? "func.exe" : "func",
  );
  const hostEnv = {
    ...process.env,
    AzureWebJobsStorage: storage,
    FUNCTIONS_WORKER_RUNTIME: "node",
    CEOS_BACKEND_URL: backendUrl,
    CEOS_ALLOW_LOCAL_HTTP: "true",
    AzureFunctionsJobHost__extensions__queues__visibilityTimeout: "00:00:01",
    AzureFunctionsJobHost__extensions__queues__maxPollingInterval: "00:00:01",
    FUNCTIONS_CORE_TOOLS_TELEMETRY_OPTOUT: "1",
    "AzureWebJobs.processar_medicao_ceos.Disabled": "false",
  };
  start(coreTools, ["start", "--port", "17071"], {
    cwd: functionsRoot,
    env: hostEnv,
  });
  await until(
    async () => {
      try {
        return (await fetch("http://127.0.0.1:17071/admin/host/status")).ok;
      } catch {
        return false;
      }
    },
    "Azure Functions host",
    240000,
  );
  const reading = {
    temperatura_dht22: 24.5,
    umidade: 61.2,
    temperatura_bmp180: 25.3,
    pressao_hpa: 1013.8,
  };
  const response = await fetch("http://127.0.0.1:17071/api/registrar-leitura", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(reading),
  });
  assert.equal(response.status, 202);
  const published = await response.json();
  await until(
    async () =>
      (await Model.countDocuments({
        "metadata.eventId": published.eventId,
      })) === 4,
    "HTTP -> Queue Trigger -> MongoDB",
  );
  await until(
    async () => (await queue.getProperties()).approximateMessagesCount === 0,
    "remoção após persistência",
  );
  const stored = await Model.find({ "metadata.eventId": published.eventId });
  assert.equal(stored.length, 4);
  record(
    "HTTP -> output binding -> Azurite -> Queue Trigger -> Backend -> MongoDB",
    { eventId: published.eventId, registros: 4 },
  );
  const rest = await fetch(
    backendUrl + "/iot/measurements?deviceId=wokwi-esp32-001",
    { headers: { authorization: "Bearer " + token } },
  );
  assert.equal(rest.status, 200);
  assert.equal((await rest.json()).pagination.total, 4);
  record("consulta REST autenticada após persistência", { registros: 4 });
  const event = normalizeWeatherReading(reading);
  await queue.sendMessage(JSON.stringify(event));
  await queue.sendMessage(JSON.stringify(event));
  await until(
    async () =>
      (await Model.countDocuments({ "metadata.eventId": event.eventId })) === 4,
    "duplicatas",
  );
  await until(
    async () => (await queue.getProperties()).approximateMessagesCount === 0,
    "duas reentregas concluídas",
  );
  assert.equal(
    await Model.countDocuments({ "metadata.eventId": event.eventId }),
    4,
  );
  record("duas entregas do mesmo evento conservam quatro registros", {
    eventId: event.eventId,
  });
  failures = 1;
  const transient = normalizeWeatherReading(reading);
  await queue.sendMessage(JSON.stringify(transient));
  await until(
    async () =>
      (await Model.countDocuments({
        "metadata.eventId": transient.eventId,
      })) === 4,
    "retry após 503",
  );
  record("retry do host recupera Backend 503", { eventId: transient.eventId });
  await queue.sendMessage("{");
  await until(
    async () =>
      (await poison.exists()) &&
      (await poison.getProperties()).approximateMessagesCount === 1,
    "criação automática de poison",
  );
  record("JSON inválido esgota cinco tentativas e cria poison queue");
  const invalid = (await poison.receiveMessages({ numberOfMessages: 1 }))
    .receivedMessageItems[0];
  assert.equal(invalid.messageText, "{");
  await poison.deleteMessage(invalid.messageId, invalid.popReceipt); // Apenas armazenamento descartável deste teste.
  failures = 5;
  const failed = normalizeWeatherReading(reading);
  await queue.sendMessage(JSON.stringify(failed));
  await until(
    async () => (await poison.getProperties()).approximateMessagesCount === 1,
    "Backend 503 vai para poison",
  );
  assert.equal(
    await Model.countDocuments({ "metadata.eventId": failed.eventId }),
    0,
  );
  const peek = (await poison.peekMessages()).peekedMessageItems[0];
  assert.equal(parseQueueEvent(peek.messageText).eventId, failed.eventId);
  await replay({
    poison,
    main: queue,
    eventId: failed.eventId,
    sha256: fingerprint(peek.messageText),
    review: "SCRUM-280-teste-isolado",
  });
  await until(
    async () =>
      (await Model.countDocuments({ "metadata.eventId": failed.eventId })) ===
      4,
    "recuperação de poison",
  );
  await until(
    async () => (await queue.getProperties()).approximateMessagesCount === 0,
    "fila drenada com sucesso",
  );
  assert.equal((await poison.getProperties()).approximateMessagesCount, 0);
  record(
    "reprocessamento revisado de poison após recuperação preserva eventId",
    { eventId: failed.eventId, registros: 4 },
  );
  const legacy = {
    ...event,
    eventId: randomUUID(),
    timestamp: event.receivedAt,
  };
  delete legacy.receivedAt;
  legacy.measurements = legacy.measurements.map((m, i) => ({
    ...m,
    sensorId: m.physicalSensorId,
    idempotencyKey:
      legacy.eventId +
      ":" +
      ["temperatura_dht22", "umidade", "temperatura_bmp180", "pressao_hpa"][i],
  }));
  await queue.sendMessage(
    Buffer.from(JSON.stringify(legacy)).toString("base64"),
  );
  await until(
    async () =>
      (await Model.countDocuments({ "metadata.eventId": legacy.eventId })) ===
      4,
    "evento legado Base64",
  );
  record("mensagem legada Base64 persiste com as chaves originais", {
    eventId: legacy.eventId,
  });
  async function json(url, method = "GET", body, auth = token, headers = {}) {
    const response = await fetch(url, {
      method,
      headers: {
        "content-type": "application/json",
        authorization: "Bearer " + auth,
        ...headers,
      },
      ...(body && { body: JSON.stringify(body) }),
    });
    const payload = await response.json();
    return { ...payload, status: response.status };
  }
  const registered = await json(backendUrl + "/iot/devices", "POST", {
    nome: "Runtime v2",
    sensores: [
      {
        sensorId: "temperature",
        nome: "Temperature",
        tipo: "temperatura",
        unidade: "C",
      },
    ],
    capacidades: {
      supportsPush: true,
      supportsOnDemand: true,
      supportsCommandPolling: true,
    },
  });
  assert.equal(registered.status, 201);
  const deviceId = registered.data.device.deviceId;
  const paired = await json(backendUrl + "/iot/device/pair", "POST", {
    deviceId,
    provisioningToken: registered.data.provisioningToken,
  });
  assert.equal(paired.status, 200);
  const deviceToken = paired.data.deviceToken;
  const requested = await json(
    backendUrl + `/iot/devices/${deviceId}/requests`,
    "POST",
    {},
    token,
    { "idempotency-key": randomUUID() },
  );
  assert.equal(requested.status, 202);
  assert.equal(requested.data.status, "QUEUED");
  const requestId = requested.data.requestId;
  const command = await until(
    async () => {
      const polled = await json(
        backendUrl + "/iot/device/commands",
        "GET",
        undefined,
        deviceToken,
        { "x-ceos-device-id": deviceId },
      );
      assert.equal(polled.status, 200);
      return polled.data[0];
    },
    "timer outbox -> authenticated device command",
    60000,
  );
  assert.equal(command.requestId, requestId);
  await json(
    backendUrl + `/iot/device/commands/${requestId}/ack`,
    "POST",
    { leaseToken: command.leaseToken },
    deviceToken,
    { "x-ceos-device-id": deviceId },
  );
  const v2input = {
    deviceId,
    eventId: randomUUID(),
    requestId,
    leaseToken: command.leaseToken,
    measurements: [{ sensorId: "temperature", valor: 26.7 }],
  };
  const v2post = await json(
    "http://127.0.0.1:17071/api/iot/measurements",
    "POST",
    v2input,
    deviceToken,
  );
  assert.equal(v2post.status, 202);
  await until(
    async () =>
      (await platformModels.ReadRequest.findOne({ requestId })).status ===
      "COMPLETED",
    "v2 queue -> Mongo -> complete",
  );
  assert.equal(
    await Model.countDocuments({ "metadata.eventId": v2input.eventId }),
    1,
  );
  assert.equal(
    await platformModels.Notification.countDocuments({
      relatedRequestId: requestId,
      type: "IOT_READ_COMPLETED",
    }),
    1,
  );
  const replayV2 = await json(
    "http://127.0.0.1:17071/api/iot/measurements",
    "POST",
    v2input,
    deviceToken,
  );
  assert.equal(replayV2.status, 202);
  await until(
    async () => (await queue.getProperties()).approximateMessagesCount === 0,
    "v2 retry drained",
  );
  assert.equal(
    await Model.countDocuments({ "metadata.eventId": v2input.eventId }),
    1,
  );
  assert.equal(
    await platformModels.Notification.countDocuments({
      relatedRequestId: requestId,
    }),
    1,
  );
  record(
    "v2 register -> pair -> HTTP202 -> timer -> leased command -> Azure HTTP -> queue -> Mongo -> COMPLETED -> unique notification",
    { eventId: v2input.eventId, requestId },
  );
  const other = await User.create({
    nome: "Other runtime",
    email: "other-runtime@test.invalid",
    senhaHash: "x".repeat(60),
  });
  const otherToken = new Provider().generateTokenPair(
    String(other._id),
    other.email,
    0,
  ).accessToken;
  assert.equal(
    (
      await json(
        backendUrl + `/iot/devices/${deviceId}`,
        "GET",
        undefined,
        otherToken,
      )
    ).status,
    404,
  );
  assert.equal(
    (await json(backendUrl + "/notifications", "GET", undefined, otherToken))
      .data.items.length,
    0,
  );
  assert.equal(
    (
      await json(
        backendUrl + `/iot/events/${v2input.eventId}`,
        "GET",
        undefined,
        otherToken,
      )
    ).status,
    404,
  );
  record(
    "multiuser device, result and notification isolation with real authenticated REST",
  );
  const offline = await json(
    backendUrl + `/iot/devices/${deviceId}/requests`,
    "POST",
    {},
    token,
    { "idempotency-key": randomUUID() },
  );
  assert.equal(offline.status, 202);
  await platformModels.ReadRequest.updateOne(
    { requestId: offline.data.requestId },
    { $set: { expiresAt: new Date(Date.now() - 1000) } },
  );
  await until(
    async () =>
      (
        await platformModels.ReadRequest.findOne({
          requestId: offline.data.requestId,
        })
      ).status === "EXPIRED",
    "automatic offline expiration",
  );
  assert.equal(
    await platformModels.Notification.countDocuments({
      relatedRequestId: offline.data.requestId,
      type: "IOT_DEVICE_OFFLINE",
    }),
    1,
  );
  record(
    "timer expires offline request and persists offline notification without an open UI",
  );
  const evidencePath = process.env.CEOS_EVIDENCE_PATH;
  if (evidencePath)
    fs.writeFileSync(evidencePath, JSON.stringify(evidence, null, 2) + "\n");
}
run()
  .catch((error) => {
    // A mensagem dos asserts e o log do host local usam somente credenciais descartáveis.
    console.error(error.message);
    const lines = hostLog
      .split(/\r?\n/)
      .filter(
        (line) =>
          !/key|secret|connectionstring|accountkey|password|token/i.test(line),
      );
    console.error(lines.slice(-60).join("\n"));
    process.exitCode = 1;
  })
  .finally(async () => {
    for (const child of children.reverse()) {
      if (process.platform === "win32" && child.pid)
        await new Promise((resolve) => {
          const stop = spawn(
            "taskkill",
            ["/pid", String(child.pid), "/t", "/f"],
            { windowsHide: true, stdio: "ignore" },
          );
          stop.on("exit", resolve);
          stop.on("error", resolve);
        });
      else child.kill("SIGTERM");
    }
    if (backend) await new Promise((resolve) => backend.close(resolve));
    await mongoose.disconnect();
    if (mongo) await mongo.stop();
    // runtimeRoot fica ignorado para diagnóstico; nenhuma remoção recursiva de caminhos calculados.
  });
