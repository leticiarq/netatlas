// The Atlas backend links only to routes listed in its catalog. This test
// fails when educational content changes without regenerating the catalog
// (npm --prefix src/netatlas/web run atlas:catalog).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import {
  buildAtlasCatalog,
  catalogPath,
} from "../../src/netatlas/web/scripts/atlas-catalog.mjs";

test("atlas catalog.json is up to date with the educational content", () => {
  const stored = JSON.parse(readFileSync(catalogPath, "utf8"));
  assert.deepEqual(stored, buildAtlasCatalog());
});

test("atlas catalog routes are internal fragments and references are https", () => {
  const catalog = buildAtlasCatalog();
  for (const key of [
    "tools",
    "articles",
    "protocols",
    "help",
    "labs",
    "experiments",
    "glossary",
  ]) {
    for (const item of catalog[key]) assert.match(item.route, /^#[a-z0-9/-]+$/);
  }
  for (const ref of catalog.references) assert.match(ref.url, /^https:\/\//);
});
