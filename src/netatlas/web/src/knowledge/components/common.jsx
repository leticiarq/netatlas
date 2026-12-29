import { AskAtlas } from "../../atlas-ask.jsx";
import { useEffect } from "react";
import { referenceById } from "../content/references.js";
import { labById } from "../content/labs.js";
import { toolById } from "../content/tools.js";
import { articleById, protocolById } from "../content/index.js";
import { categoryById } from "../content/categories.js";

/** Refines the document title set by the shell ("NetAtlas · <menu>"). */
export function useTitle(title) {
  useEffect(() => {
    document.title = `NetAtlas · ${title}`;
  }, [title]);
}

export function Crumbs({ items }) {
  return (
    <nav className="crumbs" aria-label="Você está em">
      <ol>
        {items.map(([label, href], i) => (
          <li key={label}>
            {href && i < items.length - 1 ? (
              <a href={href}>{label}</a>
            ) : (
              <span aria-current={i === items.length - 1 ? "page" : undefined}>
                {label}
              </span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
}

export function SearchField({
  id,
  label,
  value,
  onChange,
  placeholder,
  count,
}) {
  return (
    <div className="search-field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        type="search"
        value={value}
        maxLength="80"
        placeholder={placeholder}
        autoComplete="off"
        onChange={(e) => onChange(e.target.value)}
      />
      {value.trim() && (
        <p className="search-count" role="status">
          {count === 0
            ? "Nenhum resultado. Tente um sinônimo, a sigla ou o termo em inglês."
            : `${count} ${count === 1 ? "resultado" : "resultados"}`}
        </p>
      )}
    </div>
  );
}

/* Sections are buttons, not anchors: the hash is the route. */
function jump(id) {
  const target = document.getElementById(id);
  if (!target) return;
  target.scrollIntoView({
    behavior: matchMedia("(prefers-reduced-motion: reduce)").matches
      ? "auto"
      : "smooth",
    block: "start",
  });
  target.focus({ preventScroll: true });
}

export function Toc({ headings }) {
  if (headings.length < 3) return null;
  const items = (
    <ol>
      {headings.map((h) => (
        <li key={h.id}>
          <button type="button" className="toc-link" onClick={() => jump(h.id)}>
            {h.text}
          </button>
        </li>
      ))}
    </ol>
  );
  return (
    <>
      <nav className="toc toc-side" aria-label="Nesta página">
        <h2>Nesta página</h2>
        {items}
      </nav>
      <details className="toc toc-inline">
        <summary>Nesta página ({headings.length} seções)</summary>
        <nav aria-label="Nesta página (compacto)">{items}</nav>
      </details>
    </>
  );
}

export function RefList({ ids, title = "Referências para aprofundamento" }) {
  const refs = ids.map((id) => referenceById.get(id)).filter(Boolean);
  if (!refs.length) return null;
  return (
    <section className="ref-section" aria-labelledby="refs-title">
      <h2 id="refs-title" tabIndex="-1">
        {title}
      </h2>
      <ul className="ref-list">
        {refs.map((r) => (
          <li key={r.id}>
            <a href={r.url} target="_blank" rel="noopener noreferrer">
              {r.title}
              <span className="sr-only"> (abre em nova aba)</span>
            </a>
            <span>
              {r.author} · {r.type} · {r.language} · {r.access}
            </span>
            {r.status && <small>{r.status}</small>}
          </li>
        ))}
      </ul>
    </section>
  );
}

/** Labs, tools, protocols and articles linked from an item's metadata. */
export function Related({
  labs = [],
  tools = [],
  protocols = [],
  articles = [],
}) {
  const groups = [
    [
      "Laboratórios",
      labs
        .map((id) => labById.get(id))
        .filter(Boolean)
        .map((l) => [
          `#labs/${l.id}`,
          `LAB-${String(l.number).padStart(2, "0")} · ${l.title}`,
        ]),
    ],
    [
      "Ferramentas do NetAtlas",
      tools
        .map((id) => toolById.get(id))
        .filter(Boolean)
        .map((t) => [`#${t.id}`, t.title]),
    ],
    [
      "Protocolos",
      protocols
        .map((id) => protocolById.get(id))
        .filter(Boolean)
        .map((p) => [p.href, `${p.acronym} · ${p.name}`]),
    ],
    [
      "Conteúdos relacionados",
      articles
        .map((id) => articleById.get(id))
        .filter(Boolean)
        .map((a) => [
          a.href,
          `${a.title} (${categoryById.get(a.category).title})`,
        ]),
    ],
  ].filter(([, items]) => items.length);
  if (!groups.length) return null;
  return (
    <section className="related" aria-labelledby="related-title">
      <h2 id="related-title" tabIndex="-1">
        Pratique e aprofunde
      </h2>
      <div className="related-grid">
        {groups.map(([title, items]) => (
          <div key={title}>
            <h3>{title}</h3>
            <ul>
              {items.map(([href, label]) => (
                <li key={href}>
                  <a href={href}>{label}</a>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </section>
  );
}

export function NotFound({ what, back, backLabel }) {
  useTitle(`${what} não encontrado`);
  return (
    <div className="card">
      <h1>{what} não encontrado</h1>
      <p>O endereço não corresponde a nenhum conteúdo disponível.</p>
      <a className="button" href={back}>
        {backLabel}
      </a>
    </div>
  );
}

/** Reading layout: header, optional side table of contents, body. */
export function Reading({
  crumbs,
  eyebrow,
  title,
  summary,
  headings = [],
  route,
  children,
}) {
  useTitle(title);
  return (
    <article className="reading">
      <Crumbs items={crumbs} />
      <header className="reading-header">
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1>{title}</h1>
        {summary && <p className="reading-summary">{summary}</p>}
        {route && <AskAtlas route={route} title={title} />}
      </header>
      <div
        className={
          headings.length >= 3 ? "reading-grid" : "reading-grid no-toc"
        }
      >
        <Toc headings={headings} />
        <div className="reading-body">{children}</div>
      </div>
    </article>
  );
}

/** Table-of-contents entries for the standard closing sections. */
export function closing(item, refsTitle = "Referências") {
  const related = ["labs", "tools", "protocols", "related", "articles"].some(
    (key) => item[key]?.length,
  );
  return [
    ...(related ? [{ id: "related-title", text: "Pratique e aprofunde" }] : []),
    ...(item.refs?.length ? [{ id: "refs-title", text: refsTitle }] : []),
  ];
}

/** Previous/next links inside an ordered list. */
export function Pager({ previous, next, label }) {
  if (!previous && !next) return null;
  return (
    <nav className="pager" aria-label={label}>
      {previous ? (
        <a href={previous.href} className="pager-prev">
          <small>Anterior</small>
          {previous.title}
        </a>
      ) : (
        <span />
      )}
      {next ? (
        <a href={next.href} className="pager-next">
          <small>Próximo</small>
          {next.title}
        </a>
      ) : (
        <span />
      )}
    </nav>
  );
}
