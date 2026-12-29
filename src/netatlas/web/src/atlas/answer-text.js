/**
 * Text written by the local model, parsed to plain data.
 *
 * The model writes loose Markdown and some LaTeX; this accepts what it really
 * produces (unclosed marks while streaming, a list right after a sentence)
 * and never throws. Links are reduced to their label: only routes that come
 * from the catalog may become links.
 */
import { parseInline } from "../knowledge/lib/markdown.js";

const CITATION = /(\[fonte-\d{2}\])/;
const symbols = {
  min: "min",
  max: "max",
  log: "log",
  times: "×",
  cdot: "·",
  leq: "≤",
  le: "≤",
  geq: "≥",
  ge: "≥",
  neq: "≠",
  approx: "≈",
  infty: "∞",
  rightarrow: "→",
  to: "→",
  sum: "Σ",
  left: "",
  right: "",
  quad: " ",
};

/** LaTeX as readable text: the interface has no formula renderer. */
export function plainMath(source) {
  return source
    .replace(/\\(?:text|mathrm|mathbf)\{([^{}]*)\}/g, "$1")
    .replace(/\\frac\{([^{}]*)\}\{([^{}]*)\}/g, "($1)/($2)")
    .replace(/_\{([^{}]*)\}/g, "_$1")
    .replace(/\^\{([^{}]*)\}/g, "^$1")
    .replace(/\\([{}%_$])/g, "$1")
    .replace(/\\([a-z]+)/gi, (whole, name) => symbols[name] ?? name)
    .replace(/\s+/g, " ")
    .trim();
}

/** Marks without a pair (cut or still streaming); "2**32" is kept. */
const withoutLooseMarks = (text) =>
  text.replace(
    /(?<![\p{L}\p{N}])\*\*(?=\S)|(?<=\S)\*\*(?![\p{L}\p{N}])|\*\*$/gu,
    "",
  );

function clean(tokens) {
  return tokens.flatMap((token) => {
    if (token.type === "link") return clean(token.children);
    if (token.children) return [{ ...token, children: clean(token.children) }];
    if (token.type !== "text") return [token];
    return token.text
      .split(CITATION)
      .filter(Boolean)
      .map((part) =>
        CITATION.test(part)
          ? { type: "cite", id: part.slice(1, -1) }
          : { type: "text", text: withoutLooseMarks(part) },
      );
  });
}

export function inlineTokens(text) {
  return clean(
    parseInline(
      text.replace(/\\\((.+?)\\\)/g, (_, math) => `\`${plainMath(math)}\``),
    ),
  );
}

const bullet = /^\s*[-*•]\s+(.*)$/;
const numbered = /^\s*(\d+)[.)]\s+(.*)$/;

export function answerBlocks(source) {
  const blocks = [];
  let open = null; // paragraph or list still receiving lines
  const lines = String(source).replace(/\r\n?/g, "\n").split("\n");
  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];
    const text = line.trim();
    if (!text) {
      if (open?.type === "paragraph") open = null;
      continue;
    }
    if (text.startsWith("```")) {
      const code = [];
      while (++i < lines.length && !lines[i].trim().startsWith("```"))
        code.push(lines[i]);
      blocks.push({ type: "code", text: code.join("\n") });
      open = null;
      continue;
    }
    if (text.startsWith("\\[")) {
      const math = [text.slice(2)];
      while (!math.at(-1).includes("\\]") && i + 1 < lines.length)
        math.push(lines[++i]);
      const [formula, rest] = math.join(" ").split("\\]");
      blocks.push({ type: "code", text: plainMath(formula) });
      open = null;
      if (rest?.trim()) lines.splice(i + 1, 0, rest);
      continue;
    }
    if (/^([-*_])\1{2,}$/.test(text)) {
      open = null;
      continue;
    }
    const heading = /^#{1,6}\s+(.*)$/.exec(text);
    if (heading) {
      blocks.push({ type: "heading", text: heading[1] });
      open = null;
      continue;
    }
    const item = bullet.exec(line) || numbered.exec(line);
    if (item) {
      const ordered = item.length === 3;
      if (open?.type !== "list" || open.ordered !== ordered) {
        open = { type: "list", ordered, items: [] };
        if (ordered) open.start = Number(item[1]);
        blocks.push(open);
      }
      open.items.push(item.at(-1));
      continue;
    }
    const plain = text.replace(/^>\s?/, "");
    if (open?.type === "paragraph") open.text += ` ${plain}`;
    else {
      open = { type: "paragraph", text: plain };
      blocks.push(open);
    }
  }
  return blocks;
}
