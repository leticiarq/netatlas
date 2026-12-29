/* Shared Atlas pieces: where a result comes from, its excerpt, extraction
   warnings and recommended NetAtlas links. Text from the API is rendered as
   React text nodes only; links are accepted only as internal "#" routes. */

export const isRoute = (value) =>
  typeof value === "string" && /^#[a-z0-9/-]+$/.test(value);

const flagNotes = {
  figure: "Inclui legenda de figura; o conteúdo gráfico não foi interpretado.",
  table: "Inclui tabela; a extração não preserva as colunas.",
  formula:
    "Contém fórmula; índices e expoentes podem ter se perdido na extração.",
  unreadable:
    "Algumas linhas de figuras ou equações eram ilegíveis e foram omitidas.",
  ocr: "Texto reconhecido por OCR local; pode haver erros de reconhecimento.",
};

export function pageText(location) {
  const parts = [];
  const range = (pair) =>
    pair && (pair[0] === pair[1] ? `${pair[0]}` : `${pair[0]}–${pair[1]}`);
  if (location.printed_pages) {
    const kind =
      location.printed_pages_source === "verified" ? "verificada" : "inferida";
    parts.push(`página impressa ${range(location.printed_pages)} (${kind})`);
  }
  if (location.pdf_pages)
    parts.push(`página ${range(location.pdf_pages)} do PDF`);
  return parts.join(" · ");
}

export function Location({ location, authors }) {
  const lines = [
    [location.document, location.edition && `${location.edition} edição`]
      .filter(Boolean)
      .join(", "),
    authors?.length > 0 && authors.join(" e "),
    location.chapter &&
      `Capítulo ${location.chapter}${location.chapter_title ? ` — ${location.chapter_title}` : ""}`,
    location.section &&
      `Seção ${location.section}${location.section_title ? ` ${location.section_title}` : ""}`,
    !location.section && location.section_title,
    pageText(location),
  ].filter(Boolean);
  return (
    <p className="atlas-location">
      {lines.map((line, index) => (
        <span key={index}>{line}</span>
      ))}
    </p>
  );
}

export function Excerpt({ segments }) {
  if (!segments?.length) return null;
  return (
    <p className="atlas-excerpt">
      {segments.map((segment, index) =>
        segment.match ? (
          <mark key={index}>{segment.text}</mark>
        ) : (
          <span key={index}>{segment.text}</span>
        ),
      )}
    </p>
  );
}

export function FlagNotes({ flags }) {
  const notes = (flags || []).filter((flag) => flagNotes[flag]);
  if (!notes.length) return null;
  return (
    <ul className="atlas-flags">
      {notes.map((flag) => (
        <li key={flag}>{flagNotes[flag]}</li>
      ))}
    </ul>
  );
}

const groups = [
  ["tools", "Ferramentas do NetAtlas"],
  ["articles", "Artigos"],
  ["protocols", "Protocolos"],
  ["labs", "Laboratórios"],
];

export function Recommendations({ value, title = "Para continuar" }) {
  const present = groups.filter(([key]) => value?.[key]?.length);
  if (!present.length) return null;
  return (
    <section className="atlas-recommendations" aria-label={title}>
      <h3>{title}</h3>
      {present.map(([key, label]) => (
        <div key={key}>
          <h4>{label}</h4>
          <ul className="chip-list">
            {value[key]
              .filter((item) => isRoute(item.route))
              .map((item) => (
                <li key={item.route}>
                  <a className="tag-link" href={item.route}>
                    {item.title}
                  </a>
                </li>
              ))}
          </ul>
        </div>
      ))}
      {value.tools?.length > 0 && (
        <p className="footnote">
          O Atlas não executa ferramentas. Abra a ferramenta, revise o destino e
          confirme a operação; a autorização do servidor continua valendo.
        </p>
      )}
    </section>
  );
}
