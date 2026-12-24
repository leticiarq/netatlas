/**
 * Builds the educational catalog from raw Markdown files. Input maps are
 * { "<path>": "<file text>" } so the same code runs with Vite's glob import
 * in the browser and with fs reads in the Node tests.
 */
import { categories, categoryById } from "../content/categories.js";
import {
  blocksText,
  linksOf,
  parseFrontMatter,
  parseMarkdown,
} from "./markdown.js";

const list = (value) => (Array.isArray(value) ? value : value ? [value] : []);

function parse(path, raw) {
  try {
    const { meta, body } = parseFrontMatter(raw);
    const blocks = parseMarkdown(body);
    return { meta, blocks };
  } catch (error) {
    throw new Error(`${path}: ${error.message}`, { cause: error });
  }
}

function headingsOf(blocks) {
  return blocks
    .filter((b) => b.type === "heading" && b.level === 2)
    .map(({ id, text }) => ({ id, text }));
}

export function buildArticles(files) {
  const articles = [];
  for (const [path, raw] of Object.entries(files)) {
    const match = /learning\/([a-z-]+)\/([a-z0-9-]+)\.md$/.exec(path);
    if (!match) throw new Error(`Caminho de artigo inválido: ${path}`);
    const [, category, slug] = match;
    const { meta, blocks } = parse(path, raw);
    articles.push({
      kind: "article",
      id: `${category}/${slug}`,
      category,
      slug,
      href: `#learning/${category}/${slug}`,
      title: meta.title,
      summary: meta.summary,
      order: Number(meta.order),
      level: meta.level,
      keywords: list(meta.keywords),
      protocols: list(meta.protocols),
      labs: list(meta.labs),
      tools: list(meta.tools),
      refs: list(meta.refs),
      blocks,
      headings: headingsOf(blocks),
      text: blocksText(blocks),
      path,
    });
  }
  const position = new Map(categories.map((c, i) => [c.id, i]));
  return articles.sort(
    (a, b) =>
      (position.get(a.category) ?? 99) - (position.get(b.category) ?? 99) ||
      a.order - b.order,
  );
}

export function buildProtocols(files) {
  return Object.entries(files)
    .map(([path, raw]) => {
      const match = /protocols\/([a-z0-9-]+)\.md$/.exec(path);
      if (!match) throw new Error(`Caminho de protocolo inválido: ${path}`);
      const { meta, blocks } = parse(path, raw);
      return {
        kind: "protocol",
        id: match[1],
        href: `#protocols/${match[1]}`,
        title: meta.acronym,
        acronym: meta.acronym,
        name: meta.name,
        category: meta.category,
        kindLabel: meta.kind,
        layer: meta.layer,
        purpose: meta.purpose,
        transport: meta.transport,
        ports: meta.ports,
        header: meta.header,
        sequence: meta.sequence,
        related: list(meta.related),
        refs: list(meta.refs),
        labs: list(meta.labs),
        tools: list(meta.tools),
        articles: list(meta.articles),
        keywords: list(meta.keywords),
        blocks,
        headings: headingsOf(blocks),
        text: blocksText(blocks),
        path,
        meta,
      };
    })
    .sort((a, b) => a.acronym.localeCompare(b.acronym, "pt-BR"));
}

export function buildHelp(files) {
  const pages = Object.entries(files).map(([path, raw]) => {
    const match = /help\/(?:(tools|troubleshooting)\/)?([a-z0-9-]+)\.md$/.exec(
      path,
    );
    if (!match) throw new Error(`Caminho de ajuda inválido: ${path}`);
    const [, section = "platform", id] = match;
    const { meta, blocks } = parse(path, raw);
    return {
      kind: "help",
      section,
      id,
      href: section === "platform" ? `#help/${id}` : `#help/${section}/${id}`,
      title: meta.title,
      summary: meta.summary,
      order: Number(meta.order),
      tool: meta.tool,
      keywords: list(meta.keywords),
      articles: list(meta.articles),
      labs: list(meta.labs),
      tools: list(meta.tools),
      blocks,
      headings: headingsOf(blocks),
      text: blocksText(blocks),
      path,
    };
  });
  return pages.sort((a, b) => a.order - b.order);
}

/**
 * Every internal route the area can render. Used by the link checker, so a
 * link in content can only point to something that exists.
 */
export function knownRoutes({
  articles,
  protocols,
  help,
  labs,
  experiments,
  tools,
  glossary = [],
  subjects = [],
}) {
  const routes = new Set([
    "#learning",
    "#protocols",
    "#labs",
    "#glossary",
    "#references",
    "#help",
  ]);
  for (const c of categories) routes.add(`#learning/${c.id}`);
  for (const a of articles) routes.add(a.href);
  for (const p of protocols) routes.add(p.href);
  for (const h of help) routes.add(h.href);
  for (const l of labs) routes.add(`#labs/${l.id}`);
  for (const e of experiments) routes.add(`#labs/real/${e.id}`);
  for (const t of tools) routes.add(`#${t.id}`);
  for (const g of glossary) routes.add(`#glossary/${g.id}`);
  for (const [id] of subjects) routes.add(`#references/${id}`);
  return routes;
}

const directiveArgs = {
  diagram: (args, ctx) =>
    ({
      topology: () => args.length === 1,
      layers: () => args.length === 1,
      encapsulation: () => args.length === 1,
      header: () => ctx.headers.has(args[1]),
      sequence: () => ctx.sequences.has(args[1]),
    })[args[0]]?.() ?? false,
  lab: (args, ctx) => ctx.labIds.has(args[0]),
  experiment: (args, ctx) => ctx.experimentIds.has(args[0]),
};

/** Returns a list of human-readable problems; empty means the content is valid. */
export function validateCatalog(catalog, ctx) {
  const problems = [];
  const routes = knownRoutes({ ...catalog, ...ctx });
  const refIds = new Set(ctx.references.map((r) => r.id));
  const labIds = new Set(ctx.labs.map((l) => l.id));
  const experimentIds = new Set(ctx.experiments.map((e) => e.id));
  const toolIds = new Set(ctx.tools.map((t) => t.id));
  const protocolIds = new Set(catalog.protocols.map((p) => p.id));
  const articleIds = new Set(catalog.articles.map((a) => a.id));
  const dctx = { ...ctx, labIds, experimentIds };
  const check = (item, label) => {
    for (const href of linksOf(item.blocks))
      if (href.startsWith("#") && !routes.has(href))
        problems.push(`${label}: link interno inexistente ${href}`);
    for (const b of item.blocks)
      if (b.type === "directive" && !directiveArgs[b.name]?.(b.args, dctx))
        problems.push(
          `${label}: diretiva desconhecida ${b.name} ${b.args.join(" ")}`,
        );
    for (const r of item.refs || [])
      if (!refIds.has(r))
        problems.push(`${label}: referência inexistente ${r}`);
    for (const l of item.labs || [])
      if (!labIds.has(l) && !experimentIds.has(l.replace(/^real-/, "")))
        problems.push(`${label}: laboratório inexistente ${l}`);
    for (const t of item.tools || [])
      if (!toolIds.has(t))
        problems.push(`${label}: ferramenta inexistente ${t}`);
    for (const p of item.protocols || item.related || [])
      if (!protocolIds.has(p))
        problems.push(`${label}: protocolo inexistente ${p}`);
    for (const a of item.articles || [])
      if (!articleIds.has(a))
        problems.push(`${label}: artigo inexistente ${a}`);
  };
  for (const a of catalog.articles) {
    const label = a.path;
    if (!categoryById.has(a.category))
      problems.push(`${label}: categoria inexistente`);
    for (const key of ["title", "summary"])
      if (!a[key]) problems.push(`${label}: campo obrigatório ausente ${key}`);
    if (!Number.isInteger(a.order)) problems.push(`${label}: order inválido`);
    if (!a.refs.length) problems.push(`${label}: sem referências específicas`);
    if (a.headings.length < 3) problems.push(`${label}: menos de três seções`);
    check(a, label);
  }
  for (const p of catalog.protocols) {
    const label = p.path;
    for (const key of [
      "acronym",
      "name",
      "category",
      "kind",
      "layer",
      "purpose",
      "transport",
      "ports",
    ])
      if (!p.meta[key])
        problems.push(`${label}: campo obrigatório ausente ${key}`);
    if (!categoryById.has(p.category))
      problems.push(`${label}: categoria inexistente`);
    if (p.header && !ctx.headers.has(p.header))
      problems.push(`${label}: cabeçalho inexistente ${p.header}`);
    if (p.sequence && !ctx.sequences.has(p.sequence))
      problems.push(`${label}: sequência inexistente ${p.sequence}`);
    if (!p.refs.length) problems.push(`${label}: sem referências oficiais`);
    check(p, label);
  }
  for (const h of catalog.help) {
    const label = h.path;
    if (!h.title || !h.summary)
      problems.push(`${label}: título ou resumo ausente`);
    if (h.section === "tools" && !toolIds.has(h.tool))
      problems.push(`${label}: ferramenta inexistente ${h.tool}`);
    check(h, label);
  }
  return problems;
}
