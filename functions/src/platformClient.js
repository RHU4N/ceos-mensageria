const { backendConfiguration } = require("./consumer");
async function callBackend(
  path,
  body,
  { env = process.env, fetchImpl = globalThis.fetch } = {},
) {
  const config = backendConfiguration(env);
  const response = await fetchImpl(new URL(path, config.url), {
    method: "POST",
    redirect: "error",
    signal: AbortSignal.timeout(config.timeoutMs),
    headers: {
      "content-type": "application/json",
      "x-ceos-service-key": config.key,
    },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    const error = new Error("BACKEND_REJECTED");
    error.status = response.status;
    throw error;
  }
  const result = await response.json();
  if (result.success !== true || !result.data)
    throw new Error("INVALID_BACKEND_RESPONSE");
  return result.data;
}
function createDevicePublisher(enqueue, dependencies = {}) {
  return async (request, context) => {
    try {
      const raw = await request.text();
      if (Buffer.byteLength(raw) > 32768) return { status: 413 };
      let event;
      try {
        event = JSON.parse(raw);
      } catch {
        return { status: 400, jsonBody: { error: "INVALID_JSON" } };
      }
      const token = (request.headers.get("authorization") || "").replace(
        /^Bearer /,
        "",
      );
      if (token.length !== 43) return { status: 401 };
      const canonical = await callBackend(
        "/iot/internal/prepare",
        { event, deviceToken: token },
        dependencies,
      );
      await enqueue(canonical, context);
      return {
        status: 202,
        jsonBody: { eventId: canonical.eventId, status: "QUEUED" },
      };
    } catch (error) {
      return {
        status: [400, 401, 403, 409, 429].includes(error.status)
          ? error.status
          : 503,
        jsonBody: { error: "IOT_INGRESS_REJECTED" },
      };
    }
  };
}
module.exports = { callBackend, createDevicePublisher };
