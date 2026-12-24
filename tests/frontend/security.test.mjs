import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";

const web = new URL("../../src/netatlas/web/", import.meta.url);

test("lockfile pins registry artifacts with integrity and limits production dependencies", async () => {
  const lock = JSON.parse(
    await readFile(new URL("package-lock.json", web), "utf8"),
  );
  assert.equal(lock.lockfileVersion, 3);
  assert.deepEqual(Object.keys(lock.packages[""].dependencies).sort(), [
    "react",
    "react-dom",
  ]);
  for (const [name, entry] of Object.entries(lock.packages)) {
    if (!name) continue;
    assert.match(entry.resolved, /^https:\/\/registry\.npmjs\.org\//, name);
    assert.match(entry.integrity, /^sha512-/, name);
  }
});

test("app sources have no persistent credential storage, HTML injection or dynamic execution", async () => {
  for (const name of await readdir(new URL("src/", web))) {
    if (!/\.(js|jsx)$/.test(name)) continue;
    const source = await readFile(new URL(`src/${name}`, web), "utf8");
    assert.doesNotMatch(
      source,
      /localStorage|sessionStorage|document\.cookie|dangerouslySetInnerHTML|\binnerHTML\s*=|\beval\s*\(|new\s+Function\s*\(/,
      name,
    );
  }
  const html = await readFile(new URL("dist/index.html", web), "utf8");
  assert.doesNotMatch(html, /https?:\/\//);
  assert.match(html, /src="\/ui\/assets\/[^"]+\.js"/);
});
