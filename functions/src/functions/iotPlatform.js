const { app, output } = require("@azure/functions");
const { callBackend, createDevicePublisher } = require("../platformClient");
const queueOutput = output.storageQueue({
  queueName: "ceos-iot-medicoes",
  connection: "AzureWebJobsStorage",
});
// Host-anonymous: authentication is per-device and enforced before enqueueing.
app.http("iot_device_measurements", {
  route: "iot/measurements",
  methods: ["POST"],
  authLevel: "anonymous",
  extraOutputs: [queueOutput],
  handler: createDevicePublisher((event, context) =>
    context.extraOutputs.set(queueOutput, JSON.stringify(event)),
  ),
});
app.timer("iot_command_dispatch", {
  schedule: "*/15 * * * * *",
  useMonitor: true,
  runOnStartup: false,
  handler: async (_timer, context) => {
    if (process.env.CEOS_IOT_COMMANDS_ENABLED !== "true") return;
    const result = await callBackend("/iot/internal/dispatch", {});
    context.log(JSON.stringify({ etapa: "despacho", ...result }));
  },
});
