import { useId, useState } from "react";
import { headers } from "../content/headers.js";
import { layoutFields, offsets } from "../lib/layout.js";

const unitName = (unit, size) =>
  unit === "bytes"
    ? `${size} ${size === 1 ? "byte" : "bytes"}`
    : `${size} bits`;

function FieldDetail({ field, unit }) {
  return (
    <div className="field-detail">
      <h4>{field.name}</h4>
      <dl>
        <div>
          <dt>Tamanho</dt>
          <dd>{field.sizeLabel || unitName(unit, field.size)}</dd>
        </div>
        <div>
          <dt>Finalidade</dt>
          <dd>{field.purpose}</dd>
        </div>
        <div>
          <dt>Valor de exemplo</dt>
          <dd className="mono">{field.example}</dd>
        </div>
        <div>
          <dt>Como interpretar</dt>
          <dd>{field.interpret}</dd>
        </div>
      </dl>
      {field.sub && (
        <table className="compact">
          <caption>Subcampos de {field.name}</caption>
          <thead>
            <tr>
              <th scope="col">Subcampo</th>
              <th scope="col">Bits</th>
              <th scope="col">Significado</th>
            </tr>
          </thead>
          <tbody>
            {field.sub.map(([name, bits, meaning]) => (
              <tr key={name}>
                <td>{name}</td>
                <td>{bits}</td>
                <td>{meaning}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

/** Packet header with one selectable control per field (keyboard: Tab, Enter). */
export function HeaderDiagram({ id }) {
  const header = headers[id];
  const [selected, setSelected] = useState(header.fields[0].key);
  const labelId = useId();
  const field = header.fields.find((f) => f.key === selected);
  const bits = header.unit === "bits";
  const segments = bits ? layoutFields(header.fields) : null;
  const rows = bits ? Math.max(...segments.map((s) => s.row + s.rows)) : 1;
  const select = (key) => setSelected(key);
  return (
    <figure className="diagram header-diagram" aria-labelledby={labelId}>
      <figcaption id={labelId}>
        <strong>{header.title}</strong>
        <span>
          {header.note} Fonte: {header.source}.
        </span>
      </figcaption>
      {bits ? (
        <div className="bit-ruler" aria-hidden="true">
          {[0, 8, 16, 24].map((n) => (
            <span key={n}>{n}</span>
          ))}
          <span>31</span>
        </div>
      ) : null}
      <div
        className={bits ? "bit-grid" : "byte-strip"}
        style={bits ? { gridTemplateRows: `repeat(${rows}, auto)` } : undefined}
        role="group"
        aria-label={`Campos do ${header.title}. Selecione um campo para ver os detalhes.`}
      >
        {bits
          ? segments.map((s) => (
              <button
                type="button"
                key={`${s.field.key}-${s.part}`}
                className={`bit-field ${s.field.variable ? "variable" : ""} ${
                  s.field.key === selected ? "is-selected" : ""
                }`}
                aria-pressed={s.field.key === selected}
                style={{
                  gridColumn: `${s.column + 1} / span ${s.span}`,
                  gridRow: `${s.row + 1} / span ${s.rows}`,
                }}
                onClick={() => select(s.field.key)}
                tabIndex={s.part === 0 ? 0 : -1}
                aria-label={`${s.field.name}, ${
                  s.field.sizeLabel || unitName("bits", s.field.size)
                }${s.parts > 1 ? `, parte ${s.part + 1} de ${s.parts}` : ""}`}
              >
                <span className="bit-name">
                  {s.field.short}
                  {s.part > 0 ? " (cont.)" : ""}
                </span>
                <span className="bit-size">
                  {s.field.sizeLabel || s.field.size}
                </span>
              </button>
            ))
          : header.fields.map((f) => (
              <button
                type="button"
                key={f.key}
                className={`byte-field ${f.optional ? "optional" : ""} ${
                  f.variable ? "variable" : ""
                } ${f.key === selected ? "is-selected" : ""}`}
                aria-pressed={f.key === selected}
                style={{ flexGrow: f.variable ? 14 : f.size }}
                onClick={() => select(f.key)}
                aria-label={`${f.name}, ${f.sizeLabel || unitName("bytes", f.size)}${
                  f.optional ? ", opcional" : ""
                }`}
              >
                <span className="bit-name">{f.short}</span>
                <span className="bit-size">{f.sizeLabel || f.size}</span>
              </button>
            ))}
      </div>
      <div className="diagram-detail" aria-live="polite">
        <FieldDetail field={field} unit={header.unit} />
      </div>
      <details className="details">
        <summary>Ver todos os campos em tabela</summary>
        <div className="table-scroll">
          <table className="compact">
            <caption>Campos do {header.title}</caption>
            <thead>
              <tr>
                <th scope="col">Campo</th>
                <th scope="col">Posição</th>
                <th scope="col">Tamanho</th>
                <th scope="col">Finalidade</th>
              </tr>
            </thead>
            <tbody>
              {offsets(header.fields).map(({ field: f, offset }) => (
                <tr key={f.key}>
                  <td>{f.name}</td>
                  <td>
                    {f.variable
                      ? "após os campos fixos"
                      : `${header.unit === "bits" ? "bit" : "byte"} ${offset}`}
                  </td>
                  <td>{f.sizeLabel || unitName(header.unit, f.size)}</td>
                  <td>{f.purpose}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </figure>
  );
}
