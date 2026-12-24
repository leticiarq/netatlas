/**
 * Loads every content file at build time (Vite glob import, raw text) and
 * builds the catalog once, when the educational chunk is first loaded.
 */
import { buildArticles, buildHelp, buildProtocols } from "../lib/catalog.js";

const learning = import.meta.glob("./learning/**/*.md", {
  query: "?raw",
  import: "default",
  eager: true,
});
const protocolFiles = import.meta.glob("./protocols/*.md", {
  query: "?raw",
  import: "default",
  eager: true,
});
const helpFiles = import.meta.glob("./help/**/*.md", {
  query: "?raw",
  import: "default",
  eager: true,
});

export const articles = buildArticles(learning);
export const protocols = buildProtocols(protocolFiles);
export const help = buildHelp(helpFiles);
export const articleById = new Map(articles.map((a) => [a.id, a]));
export const protocolById = new Map(protocols.map((p) => [p.id, p]));
