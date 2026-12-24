// Validates the educational content: every Markdown file parses, every link,
// directive, reference, lab, tool and protocol it names exists, required
// sections are present, and no file carries raw HTML.
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { join, relative } from "node:path";
import test from "node:test";

import { learnLinks } from "../../src/netatlas/web/src/learn-links-data.js";
import {
  buildArticles,
  buildHelp,
  buildProtocols,
  knownRoutes,
  validateCatalog,
} from "../../src/netatlas/web/src/knowledge/lib/catalog.js";
import { categories } from "../../src/netatlas/web/src/knowledge/content/categories.js";
import { experiments } from "../../src/netatlas/web/src/knowledge/content/experiments.js";
import { glossary } from "../../src/netatlas/web/src/knowledge/content/glossary.js";
import {
  headerIds,
  headers,
} from "../../src/netatlas/web/src/knowledge/content/headers.js";
import { labs } from "../../src/netatlas/web/src/knowledge/content/labs.js";
import {
  referenceSubjects,
  references,
} from "../../src/netatlas/web/src/knowledge/content/references.js";
import { sequenceIds } from "../../src/netatlas/web/src/knowledge/content/sequences.js";
import { tools } from "../../src/netatlas/web/src/knowledge/content/tools.js";

const web = new URL("../../src/netatlas/web/src/", import.meta.url).pathname;
const contentDir = join(web, "knowledge/content");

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

const all = readTree(contentDir);
const pick = (prefix) =>
  Object.fromEntries(Object.entries(all).filter(([p]) => p.startsWith(prefix)));
const catalog = {
  articles: buildArticles(pick("./learning/")),
  protocols: buildProtocols(pick("./protocols/")),
  help: buildHelp(pick("./help/")),
};
const ctx = {
  references,
  labs,
  experiments,
  tools,
  glossary,
  subjects: referenceSubjects,
  headers: new Set(headerIds),
  sequences: new Set(sequenceIds),
};
const routes = knownRoutes({ ...catalog, ...ctx });

test("every content file is valid and links only to existing content", () => {
  assert.deepEqual(validateCatalog(catalog, ctx), []);
});

test("every category has content and the planned articles exist", () => {
  for (const c of categories) {
    const items = catalog.articles.filter((a) => a.category === c.id);
    assert.ok(items.length >= 3, `categoria ${c.id} com poucos conteúdos`);
  }
  assert.ok(catalog.articles.length >= 75);
});

test("the protocol library covers the required protocols", () => {
  const required =
    "ethernet arp ndp ipv4 ipv6 icmp icmpv6 tcp udp quic dns dhcp http https tls ssh ftp sftp smtp pop3 imap snmp ntp rip ospf bgp".split(
      " ",
    );
  const ids = catalog.protocols.map((p) => p.id);
  for (const id of required) assert.ok(ids.includes(id), `protocolo ${id}`);
  for (const p of catalog.protocols) {
    // Ports are a convention of protocols carried by TCP or UDP; protocols
    // carried directly by the link or by IP must say they use no port.
    if (/não usa portas/i.test(p.meta.ports)) continue;
    // TCP and UDP are the transports themselves: they define the port fields.
    if (p.id === "tcp" || p.id === "udp") {
      assert.match(
        p.meta.ports,
        /define portas de 16 bits/i,
        `${p.id} define portas`,
      );
      continue;
    }
    assert.match(p.meta.transport, /TCP|UDP/, `${p.id}: portas sem TCP/UDP`);
    assert.match(p.meta.ports, /\d/, `${p.id}: portas sem número`);
  }
  for (const id of [
    "ethernet",
    "arp",
    "ndp",
    "ipv4",
    "ipv6",
    "icmp",
    "icmpv6",
    "ospf",
  ])
    assert.match(
      catalog.protocols.find((p) => p.id === id).meta.ports,
      /não usa portas/i,
      `${id} não usa portas`,
    );
});

test("the help center has the overview, every tool guide and the troubleshooting guides", () => {
  const tooling = catalog.help.filter((h) => h.section === "tools");
  assert.deepEqual(
    tooling.map((h) => h.tool).sort(),
    tools.map((t) => t.id).sort(),
  );
  assert.ok(catalog.help.some((h) => h.href === "#help/platform"));
  const troubleshooting = catalog.help.filter(
    (h) => h.section === "troubleshooting",
  );
  assert.equal(troubleshooting.length, 12);
});

test("data files only point to existing articles, routes and protocols", () => {
  const articleIds = new Set(catalog.articles.map((a) => a.id));
  const protocolIds = new Set(catalog.protocols.map((p) => p.id));
  for (const item of [...labs, ...experiments]) {
    for (const a of item.articles || [])
      assert.ok(articleIds.has(a), `${item.id}: ${a}`);
    for (const p of item.protocols || [])
      assert.ok(protocolIds.has(p), `${item.id}: ${p}`);
  }
  for (const g of glossary) {
    assert.ok(routes.has(g.link), `glossário ${g.id}: ${g.link}`);
    for (const r of g.related)
      assert.ok(routes.has(`#glossary/${r}`), `glossário ${g.id}: ${r}`);
  }
  for (const [page, links] of Object.entries(learnLinks)) {
    assert.ok(routes.has(`#${page}`), `ferramenta ${page}`);
    for (const [, href] of links)
      assert.ok(routes.has(href), `${page}: ${href}`);
  }
  const interpret = readFileSync(join(web, "interpret.js"), "utf8");
  for (const [href] of interpret.matchAll(/#[a-z][a-z0-9/-]*/g))
    assert.ok(routes.has(href), `interpret.js: ${href}`);
});

test("content files never carry raw HTML", () => {
  for (const [path, raw] of Object.entries(all)) {
    let fenced = false;
    for (const line of raw.split("\n")) {
      if (line.startsWith("```")) fenced = !fenced;
      if (fenced) continue;
      const prose = line.replace(/`[^`]*`/g, "");
      assert.doesNotMatch(
        prose,
        /<\/?[a-z][a-z0-9-]*(\s[^>]*)?>|<!--|&[a-z]+;/i,
        `${path}: ${line}`,
      );
    }
  }
});

test("header layouts add up to their specified sizes", () => {
  const expected = {
    ipv4: 160,
    ipv6: 320,
    tcp: 160,
    udp: 64,
    icmp: 64,
    arp: 224,
    dns: 96,
  };
  for (const [id, bits] of Object.entries(expected)) {
    const fixed = headers[id].fields
      .filter((f) => !f.variable && !f.optional)
      .reduce((sum, f) => sum + f.size, 0);
    assert.equal(fixed, bits, `${id}: ${fixed} bits`);
  }
  // Ethernet II without preamble/SFD counted separately: 7 + 1 + 6 + 6 + 2 + 4.
  const ethernet = headers.ethernet.fields
    .filter((f) => !f.variable && !f.optional)
    .reduce((sum, f) => sum + f.size, 0);
  assert.equal(ethernet, 26);
});

test("references are https links with a subject and no duplicates", () => {
  const subjects = new Set(referenceSubjects.map(([id]) => id));
  const ids = new Set();
  for (const r of references) {
    assert.ok(!ids.has(r.id), `referência duplicada ${r.id}`);
    ids.add(r.id);
    assert.match(r.url, /^https:\/\//, r.id);
    assert.ok(subjects.has(r.subject), `${r.id}: assunto ${r.subject}`);
  }
});
