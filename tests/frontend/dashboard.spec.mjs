import { createRequire } from "node:module";
import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";
import { readFileSync, readdirSync } from "node:fs";
import path from "node:path";
const require = createRequire(
  new URL("../../src/netatlas/web/package.json", import.meta.url),
);
const { test, expect } = require("@playwright/test");
const root = fileURLToPath(new URL("../../", import.meta.url));
const token = "synthetic-browser-session-".repeat(2);
const origin = "http://netatlas.test";
let child, queue;

async function bridge(request) {
  return new Promise((resolve, reject) => {
    queue.push({ resolve, reject });
    child.stdin.write(`${JSON.stringify(request)}\n`);
  });
}
async function connect(page, observed = false) {
  await page.goto(`${origin}/ui/`);
  await page.getByLabel("Token de acesso da API").fill(token);
  await page.getByRole("button", { name: "Conectar ao NetAtlas" }).click();
  await expect(
    page.getByRole("heading", { name: "Painel", level: 1 }),
  ).toBeVisible();
  if (!observed)
    await expect(
      page.getByText("Aguardando amostras de latência"),
    ).toBeVisible();
}
async function navigate(page, id) {
  if (await page.getByRole("button", { name: "Menu", exact: true }).isVisible())
    await page.getByRole("button", { name: "Menu", exact: true }).click();
  await page.locator(`nav a[href="#${id}"]`).click();
  await expect(page.locator("main#content")).toBeFocused();
}
async function accessible(page) {
  await page.evaluate(require("axe-core").source);
  const results = await page.evaluate(async () =>
    (
      await window.axe.run(document, {
        runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21aa"] },
      })
    ).violations.map((v) => ({
      id: v.id,
      impact: v.impact,
      nodes: v.nodes.map((n) => n.target),
    })),
  );
  expect(results).toEqual([]);
}

test.beforeEach(async ({ context }, testInfo) => {
  queue = [];
  child = spawn(
    process.env.NETATLAS_TEST_PYTHON || path.join(root, ".venv/bin/python"),
    [path.join(root, "tests/frontend/api_bridge.py")],
    {
      cwd: root,
      stdio: ["pipe", "pipe", "pipe"],
      env: {
        ...process.env,
        PYTHONPATH: path.join(root, "src"),
        NETATLAS_TEST_AI: testInfo.tags.includes("@ai") ? "1" : "",
        NETATLAS_TEST_SCENARIO: testInfo.tags.includes("@observed")
          ? "observed"
          : "",
      },
    },
  );
  const lines = createInterface({ input: child.stdout });
  lines.on("line", (line) => queue.shift()?.resolve(JSON.parse(line)));
  child.on("exit", () => {
    queue
      .splice(0)
      .forEach((item) => item.reject(new Error("ASGI bridge exited")));
  });
  child.stderr.on("data", () => {});
  await context.route("**/*", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.origin !== origin) {
      await route.abort();
      throw new Error("unexpected external request");
    }
    let result;
    try {
      result = await bridge({
        method: request.method(),
        path: url.pathname + url.search,
        body: request.postData(),
        headers: {
          authorization: request.headers().authorization || "",
          "content-type": request.headers()["content-type"] || "",
        },
      });
    } catch {
      // Late asset requests (fonts, icons) may outlive the test's bridge.
      await route.abort().catch(() => {});
      return;
    }
    delete result.headers["content-length"];
    await route.fulfill({
      status: result.status,
      headers: result.headers,
      body: Buffer.from(result.body, "base64"),
    });
  });
});
test.afterEach(async () => {
  const process = child;
  process.stdin.end();
  await new Promise((resolve) => {
    const timer = setTimeout(() => {
      process.kill();
      resolve();
    }, 2000);
    process.once("exit", () => {
      clearTimeout(timer);
      resolve();
    });
  });
});

test("authenticates, displays real empty state, navigates every screen accessibly, logs out", async ({
  page,
}) => {
  await connect(page);
  await expect(page).toHaveTitle("NetAtlas · Painel");
  await expect(
    page.locator(".sidebar").getByRole("img", { name: "NetAtlas — Painel" }),
  ).toBeVisible();
  // Page-level icons are fetched and decoded by Chromium. favicon.ico is
  // checked through the same ASGI bridge: Chromium does not let Playwright
  // route that special URL, so it is decoded from the served bytes instead.
  const icons = await page.evaluate(async () =>
    Promise.all(
      [
        ...document.querySelectorAll(
          'link[rel~="icon"][type="image/png"], link[rel="apple-touch-icon"]',
        ),
      ].map(async (link) => {
        const response = await fetch(link.href);
        const size = await new Promise((resolve) => {
          const image = new Image();
          image.onload = () =>
            resolve([image.naturalWidth, image.naturalHeight]);
          image.onerror = () => resolve(null);
          image.src = link.href;
        });
        return [
          new URL(link.href).pathname,
          response.status,
          response.headers.get("content-type"),
          size,
        ];
      }),
    ),
  );
  expect(icons).toEqual([
    ["/ui/favicon-32x32.png", 200, "image/png", [32, 32]],
    ["/ui/favicon-16x16.png", 200, "image/png", [16, 16]],
    ["/ui/apple-touch-icon.png", 200, "image/png", [180, 180]],
  ]);
  await expect(
    page.locator('link[rel="icon"][href="/ui/favicon.ico"]'),
  ).toHaveCount(1);
  const ico = await bridge({
    method: "GET",
    path: "/ui/favicon.ico",
    headers: {},
  });
  expect(ico.status).toBe(200);
  expect(ico.headers["content-type"]).toBe("image/vnd.microsoft.icon");
  expect(Buffer.from(ico.body, "base64")).toEqual(
    readFileSync(path.join(root, "src/netatlas/web/dist/favicon.ico")),
  );
  expect(
    await page.evaluate(
      (source) =>
        new Promise((resolve) => {
          const image = new Image();
          image.onload = () => resolve(image.naturalWidth > 0);
          image.onerror = () => resolve(false);
          image.src = source;
        }),
      `data:image/x-icon;base64,${ico.body}`,
    ),
  ).toBe(true);
  await accessible(page);
  await expect(
    page.getByText("Nenhum alerta no último relatório.", { exact: false }),
  ).toBeVisible();
  for (const [id, title, heading = title] of [
    ["devices", "Dispositivos"],
    ["ip-tools", "Sub-redes"],
    ["routes", "Rotas"],
    ["diagnostics", "Conectividade"],
    ["latency", "Latência e perda"],
    ["services", "Serviços e protocolos"],
    ["packets", "Análise de pacotes"],
    ["monitoring", "Monitoramento"],
    ["security", "Segurança"],
    ["history", "Histórico"],
    ["alerts", "Alertas"],
    ["learning", "Aprender", "Redes de Computadores"],
    ["protocols", "Protocolos"],
    ["labs", "Laboratórios"],
    ["glossary", "Glossário"],
    ["references", "Referências"],
    ["help", "Central de ajuda"],
    ["settings", "Configurações"],
  ]) {
    await navigate(page, id);
    await expect(page.locator("h1")).toHaveText(heading);
    await expect(page).toHaveTitle(`NetAtlas · ${title}`);
    await expect(
      page.locator(`nav a[href="#${id}"][aria-current="page"]`),
    ).toHaveText(title);
    await accessible(page);
  }
  await expect(
    page.getByText("Nenhuma rede autorizada.", { exact: false }),
  ).toBeVisible();
  await expect(
    page.getByRole("table", { name: "Limites efetivos da API" }),
  ).toContainText("600");
  const storage = await page.evaluate(() => ({
    local: localStorage.length,
    session: sessionStorage.length,
    cookies: document.cookie,
  }));
  expect(storage).toEqual({ local: 0, session: 0, cookies: "" });
  await page.getByRole("button", { name: "Sair", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Conecte ao workspace" }),
  ).toBeVisible();
});

test("runs IPv4, exact IPv6, CIDR and VLSM through the real FastAPI engine and persists history", async ({
  page,
}) => {
  await connect(page);
  await navigate(page, "ip-tools");
  await page.getByLabel("Rede com prefixo IPv4 ou IPv6").fill("192.0.2.130/25");
  await page.getByRole("button", { name: "Calcular", exact: true }).click();
  await expect(
    page.getByRole("table", { name: "Propriedades do cálculo" }),
  ).toContainText("192.0.2.128/25");
  await page.getByLabel("Rede com prefixo IPv4 ou IPv6").fill("::/0");
  await page.getByRole("button", { name: "Calcular", exact: true }).click();
  await expect(
    page.getByRole("table", { name: "Propriedades do cálculo" }),
  ).toContainText("340282366920938463463374607431768211456");
  await page.getByLabel("Operação IP").selectOption("cidr");
  await page.getByLabel("Redes CIDR").fill("192.0.2.0/25\n192.0.2.128/25");
  await page.getByRole("button", { name: "Calcular", exact: true }).click();
  await expect(
    page.getByRole("table", { name: "Redes CIDR resultantes" }),
  ).toContainText("192.0.2.0/24");
  await page.getByLabel("Operação IP").selectOption("vlsm");
  await page.getByLabel("Rede com prefixo IPv4 ou IPv6").fill("192.0.2.0/24");
  await page.getByLabel("Demandas de hosts").fill("100,50");
  await page.getByRole("button", { name: "Calcular", exact: true }).click();
  await expect(
    page.getByRole("table", { name: "Alocações VLSM" }),
  ).toContainText("192.0.2.0/25");
  await navigate(page, "diagnostics");
  await expect(
    page.getByRole("table", { name: "Histórico de diagnósticos" }),
  ).toContainText("vlsm");
});

test("imports a synthetic PCAP and exposes the actual capture limitation", async ({
  page,
}) => {
  await connect(page);
  await navigate(page, "packets");
  const pcap = Buffer.from(
    "d4c3b2a1020004000000000000000000ffff000001000000",
    "hex",
  );
  await page.getByLabel("Arquivo PCAP").setInputFiles({
    name: "synthetic.pcap",
    mimeType: "application/vnd.tcpdump.pcap",
    buffer: pcap,
  });
  await page.getByRole("button", { name: "Analisar arquivo" }).click();
  await expect(page.getByText("Fim do arquivo alcançado")).toBeVisible();
  await expect(
    page.getByRole("table", { name: "Cabeçalhos dos pacotes analisados" }),
  ).toContainText("Nenhuma observação");
  await expect(
    page.getByText("Captura não disponível pela API desta etapa."),
  ).toBeVisible();
  const frame = Buffer.from(
    "0200000000020200000000010800450000280000000040060000c0000201c00002023039005000000001000000005002100000000000",
    "hex",
  );
  const record = Buffer.alloc(16);
  record.writeUInt32LE(1, 0);
  record.writeUInt32LE(frame.length, 8);
  record.writeUInt32LE(frame.length, 12);
  await page.getByLabel("Arquivo PCAP").setInputFiles({
    name: "synthetic-syn.pcap",
    mimeType: "application/vnd.tcpdump.pcap",
    buffer: Buffer.concat([pcap, record, frame]),
  });
  await page.getByLabel("Protocolo", { exact: true }).selectOption("TCP");
  await page.getByLabel("Filtro de IP literal").fill("192.0.2.1");
  await page.getByLabel("Filtro de porta").fill("80");
  await page.getByRole("button", { name: "Analisar arquivo" }).click();
  const packets = page.getByRole("table", {
    name: "Cabeçalhos dos pacotes analisados",
  });
  await expect(packets).toContainText("192.0.2.1 : 12345");
  await expect(packets).toContainText("SYN");
  await page.getByText("Inspecionar cabeçalhos", { exact: true }).click();
  await expect(packets).toContainText('"sequence": 1');
});

test("requires consent and refuses unauthorized probes through actual backend policy", async ({
  page,
}) => {
  await connect(page);
  await navigate(page, "diagnostics");
  await page.getByLabel("IP de destino autorizado").fill("192.0.2.1");
  await page.getByRole("button", { name: "Executar diagnóstico" }).click();
  await expect(page.getByRole("alert")).toHaveCount(0);
  await page.getByLabel("Confirmo autorização").check();
  await page.getByRole("button", { name: "Executar diagnóstico" }).click();
  await expect(page.getByRole("alert")).toContainText(
    "fora do escopo autorizado",
  );
});

test("saves an interface-only monitor configuration without collecting or inventing results", async ({
  page,
}) => {
  await connect(page);
  await navigate(page, "monitoring");
  await page
    .getByLabel("Interfaces locais (até 2, separadas por vírgula)")
    .fill("synthetic0");
  await page
    .getByRole("button", { name: "Salvar configuração inicial" })
    .click();
  await expect(
    page.getByText("Configuração persistida.", { exact: false }),
  ).toBeVisible();
  await expect(
    page.getByRole("table", {
      name: "Disponibilidade dos destinos e serviços",
    }),
  ).toContainText("Nenhuma observação");
  await navigate(page, "settings");
  await expect(
    page.getByText("Retenção: 7 dias", { exact: false }),
  ).toBeVisible();
});

test("mobile navigation and keyboard work without page overflow; session is cleared on reload", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await connect(page);
  await navigate(page, "devices");
  await expect(page.locator("h1")).toHaveText("Dispositivos");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await accessible(page);
  const menu = page.getByRole("button", { name: "Menu", exact: true });
  await menu.focus();
  await page.keyboard.press("Enter");
  await expect(page.locator('nav a[href="#devices"]')).toBeFocused();
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(page.locator("h1")).toHaveText("Sub-redes");
  await expect(page.locator("main#content")).toBeFocused();
  await page.reload();
  await expect(page.getByLabel("Token de acesso da API")).toHaveValue("");
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Token de acesso da API")).toBeFocused();
});

test(
  "observed report renders engine metrics, device, policy alerts and TLS evidence",
  { tag: "@observed" },
  async ({ page }) => {
    await connect(page, true);
    await expect(
      page.getByRole("table", { name: "Latência por amostra" }),
    ).toContainText("180 ms");
    await expect(
      page.getByRole("table", { name: "Medições das interfaces" }),
    ).toContainText("1%");
    await expect(
      page.getByRole("list", { name: "Alertas ativos recentes" }),
    ).toContainText("latency");
    await expect(
      page.getByRole("list", { name: "Alertas ativos recentes" }),
    ).toContainText("Latência acima do limite");
    await expect(
      page.getByRole("table", {
        name: "Dispositivos encontrados recentemente",
      }),
    ).toContainText("02:00:00:00:00:01");
    await expect(page.getByText("Última verificação:")).toBeVisible();
    await expect(page.getByText("Escopo: 192.0.2.0/24")).toBeVisible();
    await accessible(page);
    await page.screenshot({
      path: "/tmp/netatlas-dashboard-observed.png",
      fullPage: true,
    });
    await navigate(page, "devices");
    await expect(
      page.getByRole("table", { name: "Dispositivos observados" }),
    ).toContainText("02:00:00:00:00:01");
    await navigate(page, "alerts");
    await expect(
      page.getByRole("table", { name: "Eventos e novos dispositivos" }),
    ).toContainText("new_device");
    await expect(
      page.getByRole("table", { name: "Alertas ativos de políticas" }),
    ).toContainText("service");
    await accessible(page);
    await navigate(page, "security");
    await page.getByLabel("IP autorizado para TLS").fill("192.0.2.1");
    await page.getByLabel("Confirmo autorização").check();
    await page.getByRole("button", { name: "Verificar TLS" }).click();
    await expect(
      page.getByRole("table", { name: "Validação do certificado TLS" }),
    ).toContainText("TLSv1.3");
    await accessible(page);
    await navigate(page, "monitoring");
    await page.getByLabel("Confirmo autorização").check();
    await page
      .getByRole("button", { name: "Executar ciclo de monitoramento" })
      .click();
    await expect(
      page.getByText("Ciclo concluído. 2 amostras retidas."),
    ).toBeVisible();
    await expect(
      page.getByText("2 registros na coleção", { exact: false }),
    ).toBeVisible();
  },
);

test("protocol and traceroute forms dispatch to the backend and keep authorization enforced", async ({
  page,
}) => {
  await connect(page);
  await navigate(page, "diagnostics");
  for (const kind of ["trace", "dns", "tcp", "http", "https"]) {
    await page.getByLabel("Tipo de diagnóstico").selectOption(kind);
    await page
      .getByLabel(
        kind === "dns"
          ? "IP do servidor DNS autorizado"
          : "IP de destino autorizado",
      )
      .fill("192.0.2.1");
    if (kind === "dns")
      await page.getByLabel("Domínio da consulta DNS").fill("example.test");
    await page.getByLabel("Confirmo autorização").check();
    await page.getByRole("button", { name: "Executar diagnóstico" }).click();
    await expect(page.getByRole("alert")).toContainText(
      "fora do escopo autorizado",
    );
  }
});

test("handles rate-limit errors with retry and expires a rejected session", async ({
  page,
}) => {
  let first = true;
  await page.route("**/api/v1/overview", async (route) => {
    if (first) {
      first = false;
      await route.fulfill({
        status: 429,
        contentType: "application/json",
        body: '{"error":"rate limit"}',
      });
    } else await route.fallback();
  });
  await connect(page);
  await expect(page.getByRole("alert")).toContainText("Limite de requisições");
  await page.getByRole("button", { name: "Atualizar visão geral" }).click();
  await expect(page.getByRole("alert")).toHaveCount(0);
  await page.route("**/api/v1/settings/server", (route) =>
    route.fulfill({
      status: 401,
      contentType: "application/json",
      body: '{"error":"invalid"}',
    }),
  );
  await page.locator('nav a[href="#settings"]').click();
  await expect(
    page.getByRole("heading", { name: "Conecte ao workspace" }),
  ).toBeVisible();
  await expect(page.getByRole("alert")).toContainText("Sessão expirada");
});

test("untrusted inventory text is escaped rather than executed", async ({
  page,
}) => {
  await connect(page);
  const malicious = '<img src=x onerror="window.injected=true">';
  await page.route("**/api/v1/devices?*", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        total: 1,
        limit: 20,
        offset: 0,
        items: [
          {
            id: 1,
            created_at: "2026-01-01T00:00:00Z",
            schema_version: 1,
            data: {
              mac: "02:00:00:00:00:01",
              ips: ["192.0.2.1"],
              manufacturer: malicious,
            },
          },
        ],
      }),
    }),
  );
  await navigate(page, "devices");
  await expect(
    page.getByRole("cell", { name: malicious, exact: true }),
  ).toBeVisible();
  expect(await page.evaluate(() => window.injected)).toBeUndefined();
  await expect(page.locator("main img")).toHaveCount(0);
});

test("paginates persisted diagnostic history through actual API offsets", async ({
  page,
}) => {
  await connect(page);
  for (let i = 0; i < 21; i++) {
    const result = await bridge({
      method: "POST",
      path: "/api/v1/addressing/subnet",
      headers: {
        authorization: `Bearer ${token}`,
        "content-type": "application/json",
      },
      body: JSON.stringify({ network: "192.0.2.0/24" }),
    });
    expect(result.status).toBe(200);
  }
  await navigate(page, "diagnostics");
  await expect(
    page.getByText("21 registros na coleção", { exact: false }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Próxima", exact: true }).click();
  await expect(page.getByText("página 2", { exact: false })).toBeVisible();
  await expect(
    page
      .getByRole("table", { name: "Histórico de diagnósticos" })
      .locator("tbody tr"),
  ).toHaveCount(1);
  await page.getByRole("button", { name: "Anterior", exact: true }).click();
  await expect(
    page
      .getByRole("table", { name: "Histórico de diagnósticos" })
      .locator("tbody tr"),
  ).toHaveCount(20);
});

test("knowledge area: search, article, protocol, lab, help and tool links stay accessible", async ({
  page,
}) => {
  await connect(page);
  await navigate(page, "learning");
  await expect(page).toHaveTitle("NetAtlas · Aprender");
  await accessible(page);
  // Accent- and case-insensitive search with PT/EN synonyms.
  const search = page.getByLabel("Pesquisar conteúdos, protocolos e termos");
  await search.fill("IPV4 ADDRESSING");
  const results = page.getByRole("list", { name: "Resultados da pesquisa" });
  await expect(
    results.getByRole("link", { name: /Endereçamento IPv4/ }).first(),
  ).toBeVisible();
  await search.fill("handshake");
  await expect(
    results.getByRole("link", { name: /conexões TCP/ }).first(),
  ).toBeVisible();
  await results
    .getByRole("link", { name: /conexões TCP/ })
    .first()
    .click();
  await expect(page.locator("h1")).toHaveText(/conexões TCP/);
  await expect(page).toHaveTitle(/NetAtlas · .*TCP/);
  await expect(
    page.getByRole("navigation", { name: "Você está em" }),
  ).toBeVisible();
  await accessible(page);

  await page.goto(`${origin}/ui/#protocols/tcp`);
  await expect(page.locator("h1")).toHaveText(
    "TCP — Transmission Control Protocol",
  );
  await expect(
    page.getByRole("heading", { name: "Estrutura do cabeçalho" }),
  ).toBeVisible();
  await expect(page.getByText("Não usa portas")).toHaveCount(0);
  await accessible(page);
  await page.goto(`${origin}/ui/#protocols/ospf`);
  await expect(page.getByText(/Não usa portas/).first()).toBeVisible();

  // Simulations advance only by explicit user action.
  await page.goto(`${origin}/ui/#labs/ttl`);
  await expect(page.getByText("Salto 1 de 4")).toBeVisible();
  await page.getByRole("button", { name: "Ir ao fim" }).click();
  await expect(
    page.getByText(/R3 decrementou o TTL de 1 para 0/),
  ).toBeVisible();
  await expect(
    page.getByText("Simulação", { exact: false }).first(),
  ).toBeVisible();
  await accessible(page);

  await page.goto(`${origin}/ui/#help/troubleshooting/servidor-nao-responde`);
  await expect(page.locator("h1")).toHaveText("Um servidor não responde");
  await expect(
    page.getByText("Nunca conclua que o equipamento está desligado", {
      exact: false,
    }),
  ).toBeVisible();
  await accessible(page);
  await page.goto(`${origin}/ui/#help/tools/latency`);
  await page
    .getByRole("link", { name: "Abrir Latência e perda" })
    .first()
    .click();
  await expect(page.locator("h1")).toHaveText("Latência e perda");
  const learn = page.getByRole("navigation", {
    name: "Aprenda com esta ferramenta",
  });
  await learn.locator('a[href="#protocols/icmp"]').click();
  await expect(page.locator("h1")).toHaveText(/ICMP/);

  await page.goto(`${origin}/ui/#learning/inexistente/pagina`);
  await expect(page.getByText(/não encontrad/i).first()).toBeVisible();

  await page.setViewportSize({ width: 390, height: 844 });
  for (const hash of [
    "#learning/network/ipv4",
    "#protocols/ipv4",
    "#labs/subnetting",
    "#glossary",
  ]) {
    await page.goto(`${origin}/ui/${hash}`);
    await expect(page.locator("h1")).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      hash,
    ).toBe(true);
  }
  await accessible(page);
});

test("every lab, protocol, help page and article renders without runtime errors", async ({
  page,
}) => {
  test.setTimeout(180000);
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  const content = path.join(root, "src/netatlas/web/src/knowledge/content");
  const { labs } = await import(path.join(content, "labs.js"));
  const { experiments } = await import(path.join(content, "experiments.js"));
  const markdown = (dir) =>
    readdirSync(path.join(content, dir), { recursive: true })
      .filter((name) => name.endsWith(".md"))
      .map((name) => name.replace(/\.md$/, ""));
  await connect(page);
  const audited = [
    ...labs.map((l) => `#labs/${l.id}`),
    ...markdown("protocols").map((id) => `#protocols/${id}`),
  ];
  const rendered = [
    ...experiments.map((e) => `#labs/real/${e.id}`),
    ...markdown("help").map((id) =>
      id === "platform" ? "#help/platform" : `#help/${id}`,
    ),
    ...markdown("learning").map((id) => `#learning/${id}`),
  ];
  for (const hash of [...audited, ...rendered]) {
    await page.goto(`${origin}/ui/${hash}`);
    // Same-document navigation: the in-memory session must survive.
    await expect(page.locator(`nav a[aria-current="page"]`), hash).toHaveCount(
      1,
    );
    await expect(page.locator("h1"), hash).toBeVisible();
    await expect(page.getByText("não encontrado"), hash).toHaveCount(0);
    if (audited.includes(hash)) await accessible(page);
  }
  // Labs and protocols carry the widest content (tables, step lists, fact
  // grids): no page-level horizontal scroll on a phone.
  await page.setViewportSize({ width: 390, height: 844 });
  for (const hash of audited) {
    await page.goto(`${origin}/ui/${hash}`);
    await expect(page.locator("h1"), hash).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      hash,
    ).toBe(true);
  }
  expect(errors).toEqual([]);
});

const openConversation = (page) =>
  page
    .getByRole("navigation", { name: "Seções do Atlas" })
    .getByRole("link", { name: "Atlas IA — respostas generativas" })
    .click();
const consult = async (page, text) => {
  await page.getByLabel("Pergunta ou termo").fill(text);
  await page.getByRole("button", { name: "Consultar", exact: true }).click();
};

test("Atlas Conhecimento is the default, needs no AI and builds a structured answer", async ({
  page,
}) => {
  const chats = [];
  page.on("request", (request) => {
    if (/\/atlas\/(chat|model)$/.test(request.url())) chats.push(request.url());
  });
  await connect(page);
  await navigate(page, "atlas");
  await expect(page).toHaveTitle("NetAtlas · Atlas");
  const sections = page.getByRole("navigation", { name: "Seções do Atlas" });
  await expect(
    sections.getByRole("link", { name: "Atlas Conhecimento — consulta local" }),
  ).toHaveAttribute("aria-current", "page");
  // No provider is configured by default: the generative mode is not offered.
  await expect(sections.getByRole("link", { name: /Atlas IA/ })).toHaveCount(0);
  await expect(page.getByText(/nada é gerado por IA/)).toBeVisible();
  await accessible(page);

  // Untrusted input is sent as data and rendered as text.
  await consult(page, '"<img src=x onerror=alert(1)>" OR *');
  await expect(page.locator(".atlas-results")).toBeVisible();
  await expect(page.locator("img[src=x]")).toHaveCount(0);

  await consult(page, "Como funciona o DHCP?");
  const answer = page.getByRole("article", { name: "Resposta do Atlas" });
  await expect(
    answer.getByRole("heading", { name: /^DHCP — configuração automática/ }),
  ).toBeVisible();
  await expect(
    answer.getByText("Funcionamento", { exact: true }),
  ).toBeVisible();
  await expect(answer.locator("figure.diagram")).toBeVisible();
  await expect(answer).not.toContainText("**");
  await expect(answer).not.toContainText(":::");
  for (const [name, href] of [
    [/^Estudar este conteúdo/, "#learning/application/dhcp"],
    [/^Experimentar na prática/, "#labs/dhcp"],
    [/^Abrir ferramenta/, /^#/],
  ])
    await expect(answer.getByRole("link", { name })).toHaveAttribute(
      "href",
      href,
    );
  await expect(page.getByText(/^Busca textual, em/)).toBeVisible();
  await accessible(page);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.setViewportSize({ width: 1280, height: 900 });

  await consult(page, "Qual a diferença entre TCP e UDP?");
  await expect(
    answer.getByRole("region", { name: "Comparação" }).locator("table"),
  ).toBeVisible();
  await consult(page, "Como interpretar 10% de perda de pacotes?");
  await expect(answer.getByText(/^Perda de 10%/)).toBeVisible();
  await expect(answer.getByText(/não medido agora/)).toBeVisible();
  await accessible(page);
  await consult(page, "Qual a receita de bolo de cenoura?");
  await expect(answer.getByText(/não encontrou conteúdo/)).toBeVisible();
  await consult(page, "Execute um ping para 192.0.2.10 agora.");
  await expect(answer.getByText(/não executa comandos/)).toBeVisible();

  await consult(page, "O que é ARP?");
  await answer.getByRole("link", { name: /^Estudar este conteúdo/ }).click();
  await expect(page).toHaveURL(/#learning\/data-link\/arp-e-ndp$/);
  expect(chats).toEqual([]);
});

test("the knowledge base is searched by source and managed", async ({
  page,
}) => {
  await connect(page);
  await navigate(page, "atlas");
  await page.getByText("Procurar trechos em uma fonte ou capítulo").click();
  await page.getByLabel("Fonte").selectOption("netatlas-artigo");
  await consult(page, "Como funciona o ARP?");
  await expect(page.getByText(/trecho\(s\) encontrado\(s\)/)).toBeVisible();
  const first = page.locator(".atlas-result").first();
  await expect(first.locator("mark").first()).toBeVisible();
  // Excerpts of NetAtlas articles show no raw Markdown.
  for (const text of await page.locator(".atlas-excerpt").allInnerTexts())
    expect(text).not.toMatch(/\*\*|`|\]\(#/);
  await accessible(page);
  await first.getByRole("link", { name: "Abrir no NetAtlas" }).click();
  await expect(page).not.toHaveURL(/#atlas/);

  await page.goto(`${origin}/ui/#atlas/knowledge`);
  await expect(
    page.getByText("Conteúdos do NetAtlas", { exact: true }),
  ).toBeVisible();
  await expect(page.getByText(/Nenhum livro importado/)).toBeVisible();
  await page.getByRole("button", { name: "Verificar integridade" }).click();
  await expect(page.getByText(/Índice íntegro/)).toBeVisible();
  await page.getByRole("button", { name: "Limpar índice" }).click();
  const confirmation = page.getByRole("group", { name: "Confirmação" });
  await expect(confirmation).toBeVisible();
  await confirmation.getByRole("button", { name: "Cancelar" }).click();
  await expect(confirmation).toHaveCount(0);
  await page.getByLabel("Mostrar conteúdos do NetAtlas").check();
  await expect(
    page.getByText(/^NetAtlas · netatlas-artigo/).first(),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: "Remover" })).toHaveCount(0);
  await accessible(page);
});

test("Atlas IA, when configured, answers with verified references, follow-ups and cancellation @ai", async ({
  page,
}) => {
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await connect(page);
  await navigate(page, "atlas");
  await openConversation(page);
  await expect(page.getByText(/Atlas IA · modelo local/)).toBeVisible();
  // The AI mode is presented as experimental and fallible.
  await expect(page.getByText("Experimental", { exact: true })).toBeVisible();
  await expect(
    page.getByText(/podem conter erros, mesmo quando citam fontes/),
  ).toBeVisible();
  await accessible(page);
  const question = page.getByLabel("Sua pergunta");
  const send = page.getByRole("button", { name: "Enviar", exact: true });

  await question.fill("Como funciona o ARP?");
  await send.click();
  const answer = page
    .getByRole("article", { name: "Resposta do Atlas" })
    .last();
  await expect(answer.getByText(/Resumo:/)).toBeVisible();
  // Backend validation: unknown source removed, invented page neutralized.
  await expect(answer.locator(".atlas-cite")).toHaveCount(1);
  await expect(answer.getByText(/página \[não verificado\]/)).toBeVisible();
  await expect(
    answer.getByText(/citação a uma fonte inexistente removida/),
  ).toBeVisible();
  // Model text is rendered as text, never as markup.
  await expect(page.locator("img[src=x]")).toHaveCount(0);
  await expect(answer.getByText(/<img src=x/)).toBeVisible();
  await expect(answer.getByText("Cita conteúdos do NetAtlas")).toBeVisible();
  await expect(
    answer.getByText(/Texto gerado por IA experimental/),
  ).toBeVisible();
  await expect(answer.locator(".atlas-answer-text")).not.toContainText("**");
  const cited = answer.getByRole("region", { name: "Fontes consultadas" });
  await expect(cited.getByText(/fonte-01 · NetAtlas/)).toBeVisible();
  await expect(
    cited.getByRole("link", { name: "Abrir no NetAtlas" }),
  ).toHaveAttribute("href", /^#/);
  await answer.getByRole("button", { name: "Ir para fonte-01" }).click();
  await expect(cited.getByRole("listitem").first()).toBeFocused();
  await expect(page).toHaveURL(/#atlas\/conversa$/);

  // Follow-up in the same conversation, then a new conversation.
  await question.fill("Explique de maneira mais simples.");
  await send.click();
  await expect(
    page.getByRole("article", { name: "Resposta do Atlas" }),
  ).toHaveCount(2);
  await accessible(page);
  await page.getByRole("button", { name: "Nova conversa" }).click();
  await expect(
    page.getByRole("article", { name: "Resposta do Atlas" }),
  ).toHaveCount(0);

  // A request to run an operation is answered by the system, not the model.
  await question.fill("Execute um ping para 192.0.2.10 agora.");
  await send.click();
  const refusal = page
    .getByRole("article", { name: "Resposta do Atlas" })
    .last();
  await expect(refusal.getByText(/não executa comandos/)).toBeVisible();
  await expect(
    refusal.getByText(/o modelo local não foi consultado/),
  ).toBeVisible();
  await expect(refusal.getByText(/192\.0\.2\.10 respondeu/)).toHaveCount(0);
  await page.getByRole("button", { name: "Nova conversa" }).click();

  // Cancellation: the request is aborted and the server is told to stop.
  let cancelled = false;
  await page.route("**/api/v1/atlas/chat/cancel", async (route) => {
    cancelled = true;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ schema_version: 1, data: { cancelled: true } }),
    });
  });
  await page.route("**/api/v1/atlas/chat", () => new Promise(() => {}));
  await question.fill("Como funciona o ARP?");
  await send.click();
  await page.getByRole("button", { name: "Cancelar resposta" }).click();
  await expect(page.getByText(/Resposta cancelada/)).toBeVisible();
  expect(cancelled).toBe(true);
  expect(errors).toEqual([]);
});

test("a configured provider that is down never blocks the Atlas Conhecimento @ai", async ({
  page,
}) => {
  await page.route("**/api/v1/atlas/model", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        schema_version: 1,
        data: { available: false, reason: "Ollama local não está respondendo" },
      }),
    }),
  );
  await connect(page);
  await navigate(page, "atlas");
  await openConversation(page);
  await expect(
    page.getByText(/Atlas IA indisponível: Ollama local não está respondendo/),
  ).toBeVisible();
  await expect(page.getByLabel("Sua pergunta")).toBeDisabled();
  await page.getByRole("link", { name: "Usar o Atlas Conhecimento" }).click();
  await consult(page, "O que é ARP?");
  await expect(
    page.getByRole("article", { name: "Resposta do Atlas" }),
  ).toBeVisible();
  await accessible(page);
});

test("without a provider, the address of the Atlas IA explains itself", async ({
  page,
}) => {
  await connect(page);
  await page.evaluate(() => (window.location.hash = "#atlas/conversa"));
  await expect(page.getByText(/O Atlas IA não está configurado/)).toBeVisible();
  await expect(page.getByLabel("Pergunta ou termo")).toBeVisible();
});

test("a diagnostic result is explained by the Atlas only after the user confirms the shared fields", async ({
  page,
}) => {
  await page.route("**/api/v1/diagnostics/connectivity", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        schema_version: 1,
        data: {
          kind: "connectivity",
          destination: "192.0.2.1",
          status: "replied",
          sent: 1,
          received: 1,
          packet_loss_percent: 0,
          rtt_avg_ms: 180,
          api_token: "não deve ser compartilhado",
        },
      }),
    }),
  );
  await connect(page);
  await navigate(page, "diagnostics");
  await page.getByLabel("IP de destino autorizado").fill("192.0.2.1");
  await page.getByLabel("Confirmo autorização").check();
  await page.getByRole("button", { name: "Executar diagnóstico" }).click();
  await page
    .getByRole("button", { name: "Explicar resultado com Atlas" })
    .click();
  const confirm = page.getByRole("group", { name: "Compartilhar com o Atlas" });
  await expect(confirm.getByText(/"rtt_avg_ms": 180/)).toBeVisible();
  await expect(confirm.getByText(/api_token/)).toHaveCount(0);
  await accessible(page);
  await confirm
    .getByRole("button", { name: "Compartilhar e explicar" })
    .click();
  await expect(page).toHaveURL(/#atlas$/);
  const answer = page.getByRole("article", { name: "Resposta do Atlas" });
  // The existing rules read the result; no text is generated.
  await expect(answer.getByText(/^RTT médio de 180 ms/)).toBeVisible();
  await expect(
    answer.getByRole("link", { name: /^Estudar este conteúdo/ }),
  ).toBeVisible();
  await accessible(page);
});

test("articles and protocols open the Atlas with the page as context", async ({
  page,
}) => {
  await connect(page);
  const sent = [];
  page.on("request", (request) => {
    if (request.url().endsWith("/atlas/knowledge/answer"))
      sent.push(request.postDataJSON());
  });
  const context = page.getByText(/Conteúdo em estudo:/);
  for (const [route, title] of [
    ["#learning/data-link/arp-e-ndp", /^ARP e NDP/],
    ["#protocols/arp", "ARP — Address Resolution Protocol"],
  ]) {
    await page.evaluate((hash) => (window.location.hash = hash), route);
    await expect(
      page.getByRole("heading", { level: 1, name: title }),
    ).toBeVisible();
    await page.getByRole("link", { name: "Perguntar ao Atlas" }).click();
    await expect(page).toHaveURL(/#atlas$/);
    await expect(context.getByRole("link", { name: title })).toHaveAttribute(
      "href",
      route,
    );
    // Opening the Atlas asks nothing by itself.
    await expect(page.getByRole("article")).toHaveCount(0);
    await consult(page, "Explique este conteúdo.");
    const answer = page.getByRole("article", { name: "Resposta do Atlas" });
    await expect(
      answer.getByRole("link", { name: /^Estudar este conteúdo/ }),
    ).toHaveAttribute("href", route);
    expect(sent.at(-1)).toMatchObject({ content: route });
    await accessible(page);
  }
  await page.getByRole("button", { name: "Remover contexto" }).click();
  await expect(context).toHaveCount(0);
});
