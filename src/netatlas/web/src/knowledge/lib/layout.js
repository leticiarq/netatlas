/**
 * Places header fields on rows of `width` bits. A field that crosses a row
 * boundary is split into segments; consecutive full-row segments of the same
 * field are merged into one segment spanning several rows. Variable-length
 * fields always take one full row of their own.
 */
export function layoutFields(fields, width = 32) {
  const segments = [];
  let row = 0;
  let column = 0;
  for (const field of fields) {
    if (field.variable) {
      if (column) {
        row += 1;
        column = 0;
      }
      segments.push({ field, row, column: 0, span: width, rows: 1, part: 0 });
      row += 1;
      continue;
    }
    let remaining = field.size;
    let part = 0;
    while (remaining > 0) {
      const span = Math.min(remaining, width - column);
      const last = segments[segments.length - 1];
      if (
        span === width &&
        column === 0 &&
        last?.field === field &&
        last.span === width
      )
        last.rows += 1;
      else segments.push({ field, row, column, span, rows: 1, part: part++ });
      remaining -= span;
      column += span;
      if (column === width) {
        row += 1;
        column = 0;
      }
    }
  }
  const parts = new Map();
  for (const s of segments) parts.set(s.field, (parts.get(s.field) || 0) + 1);
  return segments.map((s) => ({ ...s, parts: parts.get(s.field) }));
}

/** Total fixed size in the header's unit, and the offset of each field. */
export function offsets(fields) {
  let offset = 0;
  return fields.map((field) => {
    const start = offset;
    if (!field.variable) offset += field.size;
    return { field, offset: start };
  });
}
