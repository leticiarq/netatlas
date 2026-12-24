import { test } from "node:test";
import assert from "node:assert/strict";
import { hrefOf, parseHash } from "../../src/netatlas/web/src/router.js";
import {
  inlineText,
  linksOf,
  parseFrontMatter,
  parseInline,
  parseMarkdown,
  safeHref,
  slugify,
} from "../../src/netatlas/web/src/knowledge/lib/markdown.js";
import {
  alternatives,
  createIndex,
  normalize,
  search,
} from "../../src/netatlas/web/src/knowledge/lib/search.js";

const known = new Set(["dashboard", "learning", "protocols", "help"]);

test("hash routes keep slug segments and fall back to the dashboard", () => {
  assert.deepEqual(parseHash("#learning/transport/tcp", known), {
    page: "learning",
    params: ["transport", "tcp"],
  });
  assert.deepEqual(parseHash("#protocols", known), {
    page: "protocols",
    params: [],
  });
  assert.deepEqual(parseHash("", known), { page: "dashboard", params: [] });
  assert.deepEqual(parseHash("#unknown/x", known).page, "dashboard");
  assert.deepEqual(parseHash("#learning/<script>", known).page, "dashboard");
  assert.deepEqual(parseHash("#learning/../../etc", known).page, "dashboard");
  assert.equal(hrefOf("labs", "subnetting"), "#labs/subnetting");
  assert.equal(hrefOf("learning", undefined), "#learning");
});

test("front matter parses strings and lists and rejects malformed lines", () => {
  const { meta, body } = parseFrontMatter(
    "---\ntitle: TCP\nkeywords: [a, b , c]\n---\nTexto",
  );
  assert.deepEqual(meta, { title: "TCP", keywords: ["a", "b", "c"] });
  assert.equal(body, "Texto");
  // Lists wrapped by the formatter continue on indented lines.
  const wrapped = parseFrontMatter(
    "---\nkeywords:\n  [\n    a,\n    b c,\n  ]\nlabs:\n  [x, y]\n---\n",
  );
  assert.deepEqual(wrapped.meta, { keywords: ["a", "b c"], labs: ["x", "y"] });
  assert.throws(() => parseFrontMatter("---\nnot valid\n---\n"), /inválida/);
  assert.throws(() => parseFrontMatter("---\ntitle: x\n"), /fechamento/);
});

test("markdown blocks cover headings, lists, tables, code, notes, questions and directives", () => {
  const blocks = parseMarkdown(
    [
      "## Como funciona",
      "Primeira linha",
      "continua aqui.",
      "",
      "- item **forte**",
      "  continuação",
      "- item 2",
      "",
      "1. passo",
      "2. passo",
      "",
      "| Campo | Bits |",
      "| --- | --- |",
      "| Porta | 16 |",
      "",
      "```text",
      "<b>não é HTML</b>",
      "```",
      "",
      "> Nota com `código`.",
      "",
      "Q: Pergunta?",
      "A: Resposta.",
      "",
      "::: diagram header tcp",
      "## Como funciona",
    ].join("\n"),
  );
  assert.deepEqual(
    blocks.map((b) => b.type),
    [
      "heading",
      "paragraph",
      "list",
      "list",
      "table",
      "code",
      "note",
      "qa",
      "directive",
      "heading",
    ],
  );
  assert.equal(blocks[0].id, "como-funciona");
  assert.equal(blocks[9].id, "como-funciona-2");
  assert.equal(inlineText(blocks[1].children), "Primeira linha continua aqui.");
  assert.equal(inlineText(blocks[2].items[0]), "item forte continuação");
  assert.equal(blocks[3].ordered, true);
  assert.equal(blocks[5].text, "<b>não é HTML</b>");
  assert.deepEqual(blocks[8], {
    type: "directive",
    name: "diagram",
    args: ["header", "tcp"],
  });
});

test("inline links accept only internal routes and https; raw HTML stays text", () => {
  assert.equal(safeHref("#learning/transport/tcp"), "#learning/transport/tcp");
  assert.equal(
    safeHref("https://www.rfc-editor.org/info/rfc9293"),
    "https://www.rfc-editor.org/info/rfc9293",
  );
  assert.equal(safeHref("javascript:alert(1)"), null);
  assert.equal(safeHref("http://example.com"), null);
  assert.equal(safeHref('#x"onmouseover'), null);
  const tokens = parseInline(
    "ver [TCP](#protocols/tcp) e [mal](javascript:x) <img src=x>",
  );
  assert.deepEqual(
    tokens.map((t) => t.type),
    ["text", "link", "text", "text", "text"],
  );
  assert.equal(inlineText(tokens), "ver TCP e mal <img src=x>");
  assert.deepEqual(linksOf(parseMarkdown("[a](#help)\n\n- [b](#labs)")), [
    "#help",
    "#labs",
  ]);
});

test("malformed tables, unterminated code and unanswered questions are rejected", () => {
  assert.throws(() => parseMarkdown("| a | b |\n| c | d |"), /separadora/);
  assert.throws(() => parseMarkdown("| a | b |\n| - | - |\n| c |"), /colunas/);
  assert.throws(() => parseMarkdown("```\ncode"), /fechamento/);
  assert.throws(() => parseMarkdown("Q: Só pergunta"), /sem resposta/);
  assert.equal(slugify("Endereço de Rede / CIDR"), "endereco-de-rede-cidr");
});

test("search ignores case and accents, expands PT/EN synonyms and ranks titles first", () => {
  assert.equal(normalize("Camada de Aplicação"), "camada de aplicacao");
  assert.ok(alternatives("roteamento").includes("routing"));
  const index = createIndex(
    [
      {
        id: "routing",
        title: "Roteamento",
        fields: { title: "Roteamento", body: "Dijkstra e Bellman-Ford" },
      },
      {
        id: "tcp",
        title: "TCP",
        fields: {
          title: "Protocolo TCP",
          acronym: "TCP",
          body: "Transporte confiável com handshake e janela",
        },
      },
      {
        id: "wifi",
        title: "Redes sem fio",
        fields: { title: "Redes sem fio", body: "IEEE 802.11" },
      },
      {
        id: "ip",
        title: "IPv4",
        fields: { title: "IPv4", body: "Endereçamento e máscara de sub-rede" },
      },
    ],
    { title: 10, acronym: 12, body: 1 },
  );
  const ids = (q) => search(index, q).map((r) => r.id);
  assert.deepEqual(ids("ROTEAMENTO"), ["routing"]);
  assert.deepEqual(ids("routing"), ["routing"]);
  assert.deepEqual(ids("tcp"), ["tcp"]);
  assert.deepEqual(ids("wireless"), ["wifi"]);
  assert.deepEqual(ids("mascara"), ["ip"]);
  assert.deepEqual(ids("subnet"), ["ip"]);
  assert.deepEqual(ids("enderecamento ipv4"), ["ip"]);
  assert.deepEqual(ids("802.11"), ["wifi"]);
  assert.deepEqual(ids("ip"), ["ip"], "prefix matching, not substring noise");
  assert.deepEqual(ids("   "), []);
  assert.deepEqual(ids("inexistente"), []);
});
