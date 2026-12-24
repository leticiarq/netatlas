/** Search documents built from the catalog (pure: no Vite imports). */
import { categoryById } from "../content/categories.js";
import { experiments } from "../content/experiments.js";
import { glossary } from "../content/glossary.js";
import { labs } from "../content/labs.js";
import { createIndex } from "./search.js";

export const weights = {
  acronym: 14,
  title: 10,
  keywords: 7,
  category: 4,
  headings: 3,
  summary: 2,
  body: 1,
};

export function articleDocs(items) {
  return items.map((a) => ({
    kind: "article",
    id: a.id,
    title: a.title,
    href: a.href,
    summary: a.summary,
    context: categoryById.get(a.category)?.title,
    fields: {
      title: a.title,
      keywords: a.keywords,
      category: [
        categoryById.get(a.category)?.title,
        ...(categoryById.get(a.category)?.keywords || []),
      ].join(" "),
      headings: a.headings.map((h) => h.text),
      summary: a.summary,
      body: a.text,
    },
  }));
}

export function protocolDocs(items) {
  return items.map((p) => ({
    kind: "protocol",
    id: p.id,
    title: `${p.acronym} · ${p.name}`,
    href: p.href,
    summary: p.purpose,
    context: p.layer,
    fields: {
      acronym: p.acronym,
      title: p.name,
      keywords: p.keywords,
      category: [p.layer, categoryById.get(p.category)?.title].join(" "),
      summary: p.purpose,
      body: p.text,
    },
  }));
}

export const labDocs = labs.map((l) => ({
  kind: "lab",
  id: l.id,
  title: `LAB-${String(l.number).padStart(2, "0")} · ${l.title}`,
  href: `#labs/${l.id}`,
  summary: l.summary,
  context: "Simulação",
  fields: {
    title: l.title,
    keywords: l.concepts,
    summary: `${l.summary} ${l.objective}`,
    body: l.instructions.join(" "),
  },
}));

export const experimentDocs = experiments.map((e) => ({
  kind: "experiment",
  id: e.id,
  title: e.title,
  href: `#labs/real/${e.id}`,
  summary: e.summary,
  context: "Ferramentas do NetAtlas",
  fields: { title: e.title, summary: e.summary, body: e.steps.join(" ") },
}));

export const glossaryDocs = glossary.map((g) => ({
  kind: "glossary",
  id: g.id,
  title: g.term,
  href: `#glossary/${g.id}`,
  summary: g.definition,
  context: g.en ? `inglês: ${g.en}` : undefined,
  fields: {
    acronym: g.term,
    title: [g.term, g.en, g.full].filter(Boolean).join(" "),
    keywords: g.related,
    summary: g.definition,
  },
}));

export const helpDocs = (items) =>
  items.map((h) => ({
    kind: "help",
    id: h.id,
    title: h.title,
    href: h.href,
    summary: h.summary,
    context: "Central de ajuda",
    fields: {
      title: h.title,
      keywords: h.keywords,
      headings: h.headings.map((x) => x.text),
      summary: h.summary,
      body: h.text,
    },
  }));

/** One index over every kind of content (Aprender search). */
export function buildAllIndex({ articles, protocols, help }) {
  return createIndex(
    [
      ...articleDocs(articles),
      ...protocolDocs(protocols),
      ...labDocs,
      ...experimentDocs,
      ...glossaryDocs,
      ...helpDocs(help),
    ],
    weights,
  );
}
