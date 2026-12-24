/**
 * Hash routing with path segments: "#learning/transport/tcp" becomes
 * { page: "learning", params: ["transport", "tcp"] }. Segments are limited to
 * lowercase slugs so a crafted hash can never reach anything but a lookup.
 */
const segment = /^[a-z0-9][a-z0-9-]*$/;

export function parseHash(hash, known) {
  const parts = String(hash || "")
    .replace(/^#\/?/, "")
    .split("/")
    .filter(Boolean);
  const [page, ...params] = parts;
  if (!page || !known.has(page) || !parts.every((p) => segment.test(p)))
    return { page: "dashboard", params: [] };
  return { page, params: params.slice(0, 4) };
}

export function hrefOf(page, ...params) {
  return `#${[page, ...params.filter(Boolean)].join("/")}`;
}
