/** Search indexes over the catalog loaded by Vite. */
import { articles, help, protocols } from "../content/index.js";
import {
  buildAllIndex,
  glossaryDocs,
  helpDocs,
  protocolDocs,
  weights,
} from "./docs.js";
import { createIndex, search } from "./search.js";

const allIndex = buildAllIndex({ articles, protocols, help });
const protocolIndex = createIndex(protocolDocs(protocols), weights);
const glossaryIndex = createIndex(glossaryDocs, weights);
const helpIndex = createIndex(helpDocs(help), weights);

export const searchAll = (query) => search(allIndex, query, 40);
export const searchProtocols = (query) => search(protocolIndex, query, 60);
export const searchGlossary = (query) => search(glossaryIndex, query, 200);
export const searchHelp = (query) => search(helpIndex, query, 40);
