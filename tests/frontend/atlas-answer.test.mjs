import assert from "node:assert/strict";
import test from "node:test";
import {
  answerBlocks,
  inlineTokens,
  plainMath,
} from "../../src/netatlas/web/src/atlas/answer-text.js";

const visible = (tokens) =>
  tokens
    .map((t) => (t.children ? visible(t.children) : (t.text ?? `<${t.id}>`)))
    .join("");

test("emphasis, code and citations become tokens, not raw marks", () => {
  const tokens = inlineTokens(
    "Limita o *receptor*, não a **rede** `192.0.2.10` [fonte-01].",
  );
  assert.deepEqual(
    tokens.map((t) => t.type),
    ["text", "em", "text", "strong", "text", "code", "text", "cite", "text"],
  );
  const inside = inlineTokens("**Veja [fonte-02] aqui**");
  assert.equal(inside[0].children[1].type, "cite");
});

test("links written by the model are reduced to their label", () => {
  for (const href of ["#learning/x", "https://example.com", "javascript:x"]) {
    const tokens = inlineTokens(`Ver [ARP e NDP](${href}).`);
    assert.equal(visible(tokens), "Ver ARP e NDP.");
    assert.ok(tokens.every((t) => t.type === "text"));
  }
});

test("unpaired marks disappear and exponents stay", () => {
  assert.equal(visible(inlineTokens("**Resumo: cortado")), "Resumo: cortado");
  assert.equal(visible(inlineTokens("fim **")), "fim ");
  assert.equal(
    visible(inlineTokens("são 2**32 endereços")),
    "são 2**32 endereços",
  );
});

test("lists right after a sentence, headings and numbering are kept", () => {
  const blocks = answerBlocks(
    "### Etapas\nO processo é:\n1. Cliente envia **SYN**;\n2. Servidor responde.\n\nExemplos:\n- DNS\n- NTP\n\n---\n> nota",
  );
  assert.deepEqual(
    blocks.map((b) => b.type),
    ["heading", "paragraph", "list", "paragraph", "list", "paragraph"],
  );
  assert.equal(blocks[2].ordered, true);
  assert.equal(blocks[2].items.length, 2);
  assert.equal(blocks[5].text, "nota");
});

test("formulas are readable without a LaTeX renderer", () => {
  assert.equal(
    plainMath(String.raw`D_x(y) = \min_{v} \{ \text{custo}(x,v) + D_v(y) \}`),
    "D_x(y) = min_v { custo(x,v) + D_v(y) }",
  );
  const blocks = answerBlocks(
    "Equação:\n\\[\nx \\leq 2\n\\]\nem que \\( D_x(y) \\) é o custo",
  );
  assert.deepEqual(blocks[1], { type: "code", text: "x ≤ 2" });
  assert.equal(inlineTokens(blocks[2].text)[1].text, "D_x(y)");
});

test("text cut while streaming never throws", () => {
  const text =
    "## T\n**a** `b` [fonte-01]\n\\[ x_{1}\n\\]\n```\ncode\n```\n1. [l](#x)";
  for (let i = 0; i <= text.length; i += 1)
    for (const block of answerBlocks(text.slice(0, i)))
      for (const value of block.items ?? [block.text]) inlineTokens(value);
});

test("HTML stays as text", () => {
  const [token] = inlineTokens("<img src=x onerror=alert(1)>");
  assert.deepEqual(token, {
    type: "text",
    text: "<img src=x onerror=alert(1)>",
  });
});
