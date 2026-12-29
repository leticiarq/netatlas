/* In-memory handoff from another page to the Atlas conversation (for example
   a diagnostic the user chose to share). Nothing is written to storage; the
   value is read once and cleared. */
let pending = null;

export function handOffToAtlas(item) {
  pending = item;
}

export function takeAtlasHandOff() {
  const value = pending;
  pending = null;
  return value;
}
