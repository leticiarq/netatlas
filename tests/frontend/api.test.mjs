import { test } from "node:test";
import assert from "node:assert/strict";
import {
  ApiError,
  ago,
  bitRate,
  createApi,
  csv,
  date,
  number,
  parseResponse,
} from "../../src/netatlas/web/src/api.js";

const token = "synthetic-session-value-".repeat(2);
const response = (data, status = 200) =>
  new Response(JSON.stringify(data), { status });

test("preserves exact IPv6 integers without rewriting strings or decimals", () => {
  const raw =
    '{"total":340282366920938463463374607431768211456,"negative":-9007199254740993,"label":"340282366920938463463374607431768211456 \\\"quoted\\\"","ratio":1.5,"normal":42}';
  const value = parseResponse(raw);
  assert.equal(value.total, "340282366920938463463374607431768211456");
  assert.equal(value.negative, "-9007199254740993");
  assert.equal(value.label, '340282366920938463463374607431768211456 "quoted"');
  assert.equal(value.ratio, 1.5);
  assert.equal(value.normal, 42);
  assert.throws(() => parseResponse("{broken}"));
});

test("uses same-origin credentials only in Authorization, no cookies or redirects", async () => {
  let captured;
  const api = createApi(
    token,
    () => {},
    async (path, options) => {
      captured = { path, options };
      return response({ schema_version: 1, data: null });
    },
  );
  await api("/diagnostics/protocols", {
    method: "POST",
    body: { protocol: "tcp", port: 443 },
  });
  assert.equal(captured.path, "/api/v1/diagnostics/protocols");
  assert.equal(captured.options.headers.Authorization, `Bearer ${token}`);
  assert.equal(captured.options.mode, "same-origin");
  assert.equal(captured.options.credentials, "omit");
  assert.equal(captured.options.redirect, "error");
  assert.equal(captured.options.referrerPolicy, "no-referrer");
  assert.equal(captured.options.cache, "no-store");
  assert.ok(!captured.options.body.includes(token));
});

test("rejects alternate origins and arbitrary paths before fetch", async () => {
  let calls = 0;
  const api = createApi(
    token,
    () => {},
    async () => {
      calls++;
      return response({ schema_version: 1, data: null });
    },
  );
  for (const path of [
    "https://example.test",
    "//example.test",
    "/../../etc/passwd",
    "/settings?token=secret",
  ])
    await assert.rejects(api(path), ApiError);
  assert.equal(calls, 0);
});

test("handles pagination, authentication expiry, rate limits and incompatible data", async () => {
  const page = { items: [], total: 0, limit: 20, offset: 0 };
  assert.deepEqual(
    await createApi(
      token,
      () => {},
      async () => response(page),
    )("/devices?limit=20&offset=0"),
    page,
  );
  let expired = false;
  await assert.rejects(
    createApi(
      token,
      () => {
        expired = true;
      },
      async () => response({}, 401),
    )("/devices"),
    /Sessão expirada/,
  );
  assert.equal(expired, true);
  await assert.rejects(
    createApi(
      token,
      () => {},
      async () => response({ error: "limit" }, 429),
    )("/devices"),
    /Limite de requisições/,
  );
  await assert.rejects(
    createApi(
      token,
      () => {},
      async () => new Response("<html>bad gateway</html>", { status: 502 }),
    )("/devices"),
    /incompatível/,
  );
  await assert.rejects(
    createApi(
      token,
      () => {},
      async () => response({ data: [] }),
    )("/devices"),
    /Versão/,
  );
});

test("network failure does not expose transport exception or token", async () => {
  const api = createApi(
    token,
    () => {},
    async () => {
      throw new Error(token);
    },
  );
  await assert.rejects(
    api("/overview"),
    (error) =>
      !error.message.includes(token) &&
      error.message.includes("Não foi possível"),
  );
});

test("timeouts do not retry operations and explain ongoing server work", async () => {
  let calls = 0;
  const api = createApi(
    token,
    () => {},
    (_path, options) =>
      new Promise((_resolve, reject) => {
        calls++;
        options.signal.addEventListener("abort", () =>
          reject(new DOMException("aborted", "AbortError")),
        );
      }),
  );
  await assert.rejects(
    api("/monitoring/run", { method: "POST", timeout: 10 }),
    /operação pode continuar/,
  );
  assert.equal(calls, 1);
});

test("renders missing values as unknown and preserves zero", () => {
  assert.equal(number(null, "%"), "—");
  assert.equal(number(undefined), "—");
  assert.equal(number(0, "%"), "0%");
  assert.equal(date("invalid"), "—");
  assert.notEqual(date(0), "—");
  assert.deepEqual(csv(" a, b\n c ,"), ["a", "b", "c"]);
});

test("formats interface rates and relative times without inventing values", () => {
  assert.deepEqual(bitRate(undefined), [undefined]);
  assert.deepEqual(bitRate(Number.NaN), [undefined]);
  assert.deepEqual(bitRate(0), [0, " bit/s"]);
  assert.deepEqual(bitRate(1200000), [1.2, " Mbit/s"]);
  assert.deepEqual(bitRate(940e6), [940, " Mbit/s"]);
  assert.deepEqual(bitRate(2.5e12), [2500, " Gbit/s"]);
  assert.equal(ago("invalid"), "—");
  assert.equal(ago(new Date().toISOString()), "agora");
  assert.equal(
    ago(new Date(Date.now() - 4 * 60000).toISOString()),
    "há 4 minutos",
  );
  assert.equal(
    ago(new Date(Date.now() - 3 * 3600000).toISOString()),
    "há 3 horas",
  );
});

test("streams NDJSON events, including lines split across chunks", async () => {
  const encoder = new TextEncoder();
  const parts = [
    '{"type":"start","conversation_id":"a"}\n{"type":"tok',
    'en","text":"Olá"}\nnão é json\n',
    '{"type":"done","answer":"Olá"}',
  ];
  let captured;
  const api = createApi(
    token,
    () => {},
    async (path, options) => {
      captured = { path, options };
      return new Response(
        new ReadableStream({
          start(controller) {
            parts.forEach((p) => controller.enqueue(encoder.encode(p)));
            controller.close();
          },
        }),
        { status: 200 },
      );
    },
  );
  const events = [];
  await api.stream("/atlas/chat", {
    body: { message: "oi" },
    onEvent: (e) => events.push(e),
  });
  assert.deepEqual(
    events.map((e) => e.type),
    ["start", "token", "done"],
  );
  assert.equal(captured.path, "/api/v1/atlas/chat");
  assert.equal(captured.options.credentials, "omit");
  assert.equal(captured.options.redirect, "error");
  assert.match(captured.options.headers.Authorization, /^Bearer /);
});

test("stream reports API errors and rejects invalid paths", async () => {
  const api = createApi(
    token,
    () => {},
    async () =>
      new Response(JSON.stringify({ error: "o Atlas está ocupado" }), {
        status: 409,
      }),
  );
  await assert.rejects(
    api.stream("/atlas/chat", { body: {}, onEvent() {} }),
    (error) => error instanceof ApiError && error.status === 409,
  );
  await assert.rejects(
    api.stream("https://example.com/x", { body: {}, onEvent() {} }),
    ApiError,
  );
});
