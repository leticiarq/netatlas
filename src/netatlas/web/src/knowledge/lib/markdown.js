/**
 * Parser for the small Markdown subset used by the educational content.
 *
 * It returns plain data (blocks and inline tokens); the React renderer maps
 * that data to elements, so text is always inserted as text and raw HTML in a
 * content file can never reach the DOM. Supported syntax:
 *
 *   front matter (--- key: value / key: [a, b] ---), ## and ### headings,
 *   paragraphs, - and 1. lists, | tables |, ``` code, > notes,
 *   "Q:" / "A:" review questions, "::: name arg…" directives (diagrams, labs),
 *   and inline **strong**, *emphasis*, `code`, [text](#route) and
 *   [text](https://…) links.
 */

export function slugify(text) {
  return text
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

export function parseFrontMatter(source) {
  const text = String(source).replace(/\r\n?/g, "\n");
  if (!text.startsWith("---\n")) return { meta: {}, body: text };
  const end = text.indexOf("\n---\n", 4);
  if (end < 0) throw new Error("Front matter sem delimitador de fechamento");
  const meta = {};
  // Indented lines continue the previous entry, as in YAML: formatters wrap
  // long [a, b] lists onto the following lines.
  const lines = [];
  for (const line of text.slice(4, end).split("\n")) {
    if (!line.trim()) continue;
    if (/^\s/.test(line) && lines.length)
      lines[lines.length - 1] += ` ${line.trim()}`;
    else lines.push(line);
  }
  for (const line of lines) {
    const match = /^([a-z_]+):\s*(.*)$/.exec(line);
    if (!match) throw new Error(`Linha de front matter inválida: ${line}`);
    const [, key, raw] = match;
    meta[key] =
      raw.startsWith("[") && raw.endsWith("]")
        ? raw
            .slice(1, -1)
            .split(",")
            .map((v) => v.trim())
            .filter(Boolean)
        : raw.trim();
  }
  return { meta, body: text.slice(end + 5) };
}

/** Accepts internal routes and https URLs; anything else stays plain text. */
export function safeHref(href) {
  if (/^#[a-z0-9][a-z0-9/-]*$/.test(href)) return href;
  if (/^https:\/\/[^\s"'<>]+$/.test(href)) return href;
  return null;
}

// Emphasis accepts *x* and _x_ (Prettier rewrites the first as the second);
// underscores inside words, as in snake_case, are not emphasis.
const inlinePattern =
  /(`[^`]+`)|(\*\*[^*]+\*\*)|(\*[^*\s][^*]*\*|(?<![\p{L}\p{N}_])_[^_\s][^_]*_(?![\p{L}\p{N}_]))|(\[[^\]]+\]\([^)\s]+\))/u;

export function parseInline(text) {
  const tokens = [];
  let rest = text;
  while (rest) {
    const match = inlinePattern.exec(rest);
    if (!match) {
      tokens.push({ type: "text", text: rest });
      break;
    }
    if (match.index)
      tokens.push({ type: "text", text: rest.slice(0, match.index) });
    const [whole, code, strong, em, link] = match;
    if (code) tokens.push({ type: "code", text: code.slice(1, -1) });
    else if (strong)
      tokens.push({
        type: "strong",
        children: parseInline(strong.slice(2, -2)),
      });
    else if (em)
      tokens.push({ type: "em", children: parseInline(em.slice(1, -1)) });
    else if (link) {
      const [, label, href] = /^\[([^\]]+)\]\(([^)\s]+)\)$/.exec(link);
      const safe = safeHref(href);
      tokens.push(
        safe
          ? { type: "link", href: safe, children: parseInline(label) }
          : { type: "text", text: label },
      );
    }
    rest = rest.slice(match.index + whole.length);
  }
  return tokens;
}

const listItem = /^(\s*)(?:[-*]|(\d+)\.)\s+(.*)$/;
const tableRow = /^\|.*\|\s*$/;

function cells(line) {
  return line
    .trim()
    .slice(1, -1)
    .split(/(?<!\\)\|/)
    .map((c) => c.trim().replace(/\\\|/g, "|"));
}

export function parseMarkdown(body) {
  const lines = String(body).replace(/\r\n?/g, "\n").split("\n");
  const blocks = [];
  const ids = new Set();
  let i = 0;
  const uniqueId = (text) => {
    const base = slugify(text) || "secao";
    let id = base;
    for (let n = 2; ids.has(id); n += 1) id = `${base}-${n}`;
    ids.add(id);
    return id;
  };
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) {
      i += 1;
      continue;
    }
    if (line.startsWith("```")) {
      const lang = line.slice(3).trim();
      const code = [];
      i += 1;
      while (i < lines.length && !lines[i].startsWith("```"))
        code.push(lines[i++]);
      if (i >= lines.length) throw new Error("Bloco de código sem fechamento");
      i += 1;
      blocks.push({ type: "code", lang, text: code.join("\n") });
      continue;
    }
    const heading = /^(#{2,4})\s+(.+)$/.exec(line);
    if (heading) {
      const text = heading[2].trim();
      blocks.push({
        type: "heading",
        level: heading[1].length,
        text,
        id: uniqueId(text),
      });
      i += 1;
      continue;
    }
    if (line.startsWith(":::")) {
      const [name, ...args] = line.slice(3).trim().split(/\s+/);
      if (!/^[a-z-]+$/.test(name || ""))
        throw new Error(`Diretiva inválida: ${line}`);
      blocks.push({ type: "directive", name, args });
      i += 1;
      continue;
    }
    if (line.startsWith(">")) {
      const text = [];
      while (i < lines.length && lines[i].startsWith(">"))
        text.push(lines[i++].replace(/^>\s?/, ""));
      blocks.push({
        type: "note",
        children: parseInline(text.join(" ").trim()),
      });
      continue;
    }
    if (line.startsWith("Q: ")) {
      const question = line.slice(3).trim();
      i += 1;
      if (!lines[i]?.startsWith("A: "))
        throw new Error(`Pergunta sem resposta: ${question}`);
      const answer = [lines[i].slice(3).trim()];
      i += 1;
      while (
        i < lines.length &&
        lines[i].trim() &&
        !/^(Q: |#|:::|```|\||>|-\s)/.test(lines[i])
      )
        answer.push(lines[i++].trim());
      blocks.push({
        type: "qa",
        question: parseInline(question),
        answer: parseInline(answer.join(" ")),
      });
      continue;
    }
    if (tableRow.test(line)) {
      const rows = [];
      while (i < lines.length && tableRow.test(lines[i])) rows.push(lines[i++]);
      if (rows.length < 2 || !/^\|[\s:|-]+\|$/.test(rows[1].trim()))
        throw new Error(`Tabela sem linha separadora: ${rows[0]}`);
      const head = cells(rows[0]);
      const body = rows.slice(2).map(cells);
      if (body.some((r) => r.length !== head.length))
        throw new Error(
          `Tabela com número de colunas inconsistente: ${rows[0]}`,
        );
      blocks.push({
        type: "table",
        head: head.map(parseInline),
        rows: body.map((r) => r.map(parseInline)),
      });
      continue;
    }
    const item = listItem.exec(line);
    if (item && !item[1]) {
      const ordered = Boolean(item[2]);
      const items = [];
      while (i < lines.length) {
        const current = listItem.exec(lines[i]);
        if (current && !current[1] && Boolean(current[2]) === ordered) {
          items.push(current[3]);
          i += 1;
        } else if (items.length && /^\s{2,}\S/.test(lines[i])) {
          items[items.length - 1] += ` ${lines[i].trim()}`;
          i += 1;
        } else break;
      }
      blocks.push({
        type: "list",
        ordered,
        start: ordered ? Number(item[2]) : undefined,
        items: items.map(parseInline),
      });
      continue;
    }
    const text = [];
    while (
      i < lines.length &&
      lines[i].trim() &&
      !/^(#{2,4}\s|:::|```|>|Q: )/.test(lines[i]) &&
      !tableRow.test(lines[i]) &&
      !(listItem.test(lines[i]) && !/^\s/.test(lines[i]))
    )
      text.push(lines[i++].trim());
    blocks.push({ type: "paragraph", children: parseInline(text.join(" ")) });
  }
  return blocks;
}

/** Plain text of inline tokens (search index, link checks, summaries). */
export function inlineText(tokens) {
  return tokens
    .map((t) => (t.children ? inlineText(t.children) : t.text))
    .join("");
}

/** Every link target found in the parsed blocks. */
export function linksOf(blocks) {
  const out = [];
  const walk = (tokens) => {
    for (const t of tokens) {
      if (t.type === "link") out.push(t.href);
      if (t.children) walk(t.children);
    }
  };
  for (const b of blocks) {
    if (b.children) walk(b.children);
    if (b.items) b.items.forEach(walk);
    if (b.question) walk(b.question);
    if (b.answer) walk(b.answer);
    if (b.head) b.head.forEach(walk);
    if (b.rows) b.rows.forEach((r) => r.forEach(walk));
  }
  return out;
}

export function blocksText(blocks) {
  const parts = [];
  for (const b of blocks) {
    if (b.type === "heading") parts.push(b.text);
    if (b.children) parts.push(inlineText(b.children));
    if (b.items) parts.push(...b.items.map(inlineText));
    if (b.question) parts.push(inlineText(b.question), inlineText(b.answer));
    if (b.head) parts.push(...b.head.map(inlineText));
    if (b.rows) parts.push(...b.rows.flat().map(inlineText));
  }
  return parts.join(" ");
}
