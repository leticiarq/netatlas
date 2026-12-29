// Exports the educational catalog's metadata (routes, titles, summaries,
// keywords, glossary and references) to src/netatlas/atlas/catalog.json, so
// the Python assistant links only to pages that exist. Article bodies are not
// copied: the backend reads the same Markdown files. Run after editing content:
//   npm --prefix src/netatlas/web run atlas:catalog
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

import {
  buildArticles,
  buildHelp,
  buildProtocols,
} from "../src/knowledge/lib/catalog.js";
import { experiments } from "../src/knowledge/content/experiments.js";
import { glossary } from "../src/knowledge/content/glossary.js";
import { labs } from "../src/knowledge/content/labs.js";
import { references } from "../src/knowledge/content/references.js";
import { tools } from "../src/knowledge/content/tools.js";
import { learnLinks } from "../src/learn-links-data.js";

const here = fileURLToPath(new URL(".", import.meta.url));
const contentDir = join(here, "../src/knowledge/content");
export const catalogPath = join(here, "../../atlas/catalog.json");

function readTree(dir) {
  const files = {};
  for (const entry of readdirSync(dir, {
    withFileTypes: true,
    recursive: true,
  })) {
    if (!entry.isFile() || !entry.name.endsWith(".md")) continue;
    const path = join(entry.parentPath, entry.name);
    files[`./${relative(contentDir, path)}`] = readFileSync(path, "utf8");
  }
  return files;
}

const pick = (all, prefix) =>
  Object.fromEntries(Object.entries(all).filter(([p]) => p.startsWith(prefix)));
const byId = (a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);

export function buildAtlasCatalog() {
  const all = readTree(contentDir);
  const articles = buildArticles(pick(all, "./learning/"));
  const protocols = buildProtocols(pick(all, "./protocols/"));
  const help = buildHelp(pick(all, "./help/"));
  const guides = new Map(help.filter((h) => h.tool).map((h) => [h.tool, h]));
  return {
    version: 1,
    tools: tools.map((t) => {
      const guide = guides.get(t.id);
      return {
        id: t.id,
        title: t.title,
        route: `#${t.id}`,
        summary: guide?.summary ?? null,
        guide: guide?.href ?? null,
        keywords: guide?.keywords ?? [],
        articles: guide?.articles ?? [],
        labs: guide?.labs ?? [],
        learn: learnLinks[t.id] ?? null,
      };
    }),
    articles: articles
      .map((a) => ({
        id: a.id,
        title: a.title,
        summary: a.summary,
        route: a.href,
        file: `learning/${a.id}.md`,
        level: a.level ?? null,
        keywords: a.keywords,
        protocols: a.protocols,
        labs: a.labs,
        tools: a.tools,
        refs: a.refs,
      }))
      .sort(byId),
    protocols: protocols
      .map((p) => ({
        id: p.id,
        acronym: p.acronym,
        name: p.name,
        route: p.href,
        file: `protocols/${p.id}.md`,
        purpose: p.purpose,
        keywords: p.keywords,
        related: p.related,
        labs: p.labs,
        tools: p.tools,
        articles: p.articles,
        refs: p.refs,
      }))
      .sort(byId),
    help: help
      .map((h) => ({
        id: h.section === "platform" ? h.id : `${h.section}/${h.id}`,
        title: h.title,
        summary: h.summary,
        route: h.href,
        file: h.path.replace(/^\.\//, ""),
        tool: h.tool ?? null,
      }))
      .sort(byId),
    labs: labs.map((l) => ({
      id: l.id,
      title: l.title,
      summary: l.summary,
      route: `#labs/${l.id}`,
      concepts: l.concepts ?? [],
    })),
    experiments: experiments.map((e) => ({
      id: e.id,
      title: e.title,
      summary: e.summary,
      route: `#labs/real/${e.id}`,
      tool: e.tool ?? null,
    })),
    glossary: glossary.map((g) => ({
      id: g.id,
      term: g.term,
      en: g.en ?? null,
      definition: g.definition,
      route: `#glossary/${g.id}`,
      link: g.link ?? null,
    })),
    references: references.map((r) => ({
      id: r.id,
      title: r.title,
      author: r.author ?? null,
      type: r.type ?? null,
      url: r.url,
      status: r.status ?? null,
      verified: r.verified ?? null,
    })),
  };
}

export function serialize(catalog) {
  return `${JSON.stringify(catalog, null, 1)}\n`;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  writeFileSync(catalogPath, serialize(buildAtlasCatalog()));
  console.log(
    `catálogo do Atlas escrito em ${relative(process.cwd(), catalogPath)}`,
  );
}
