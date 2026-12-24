import { useEffect, useMemo, useState } from "react";
import { PageHeader } from "../../components.jsx";
import { glossary, glossaryById } from "../content/glossary.js";
import { SearchField, useTitle } from "../components/common.jsx";
import { normalize } from "../lib/search.js";
import { searchGlossary } from "../lib/indexes.js";

const sorted = [...glossary].sort((a, b) =>
  a.term.localeCompare(b.term, "pt-BR", { sensitivity: "base" }),
);
const letterOf = (term) => normalize(term)[0].toUpperCase();

export function Glossary({ params: [focus] = [] }) {
  const [query, setQuery] = useState("");
  useTitle("Glossário");
  const shown = useMemo(() => {
    if (!query.trim()) return sorted;
    const ids = new Set(searchGlossary(query).map((r) => r.id));
    return sorted.filter((g) => ids.has(g.id));
  }, [query]);
  useEffect(() => {
    // #glossary/<id> opens the page on that term.
    if (!focus || !glossaryById.has(focus)) return;
    const target = document.getElementById(`term-${focus}`);
    target?.scrollIntoView({ block: "center" });
    target?.focus({ preventScroll: true });
  }, [focus]);
  const letters = [...new Set(shown.map((g) => letterOf(g.term)))];
  return (
    <>
      <PageHeader
        title="Glossário"
        subtitle={`${glossary.length} termos em ordem alfabética, com o nome em inglês, conceitos relacionados e link para a explicação completa.`}
      />
      <section className="card">
        <SearchField
          id="glossary-search"
          label="Pesquisar termos"
          placeholder="Termo, sigla ou nome em inglês"
          value={query}
          onChange={setQuery}
          count={shown.length}
        />
        {!query.trim() && (
          <nav className="letter-index" aria-label="Letras do glossário">
            {letters.map((l) => (
              <button
                type="button"
                className="small ghost"
                key={l}
                onClick={() => {
                  const target = document.getElementById(`letter-${l}`);
                  target?.scrollIntoView();
                  target?.focus({ preventScroll: true });
                }}
              >
                {l}
              </button>
            ))}
          </nav>
        )}
      </section>
      {letters.map((letter) => (
        <section
          className="card glossary-letter"
          key={letter}
          aria-labelledby={`letter-${letter}`}
        >
          <h2 id={`letter-${letter}`} tabIndex="-1">
            {letter}
          </h2>
          <dl className="glossary-list">
            {shown
              .filter((g) => letterOf(g.term) === letter)
              .map((g) => (
                <div
                  key={g.id}
                  id={`term-${g.id}`}
                  tabIndex="-1"
                  className={g.id === focus ? "is-focused" : undefined}
                >
                  <dt>
                    {g.term}
                    {g.en && <span lang="en"> · {g.en}</span>}
                  </dt>
                  <dd>
                    {g.full && (
                      <span className="glossary-full" lang="en">
                        {g.full}.{" "}
                      </span>
                    )}
                    {g.definition}
                    <span className="glossary-links">
                      {g.related.length > 0 && (
                        <>
                          Relacionados:{" "}
                          {g.related
                            .map((id) => glossaryById.get(id))
                            .filter(Boolean)
                            .map((r, i) => (
                              <span key={r.id}>
                                {i > 0 && ", "}
                                <a href={`#glossary/${r.id}`}>{r.term}</a>
                              </span>
                            ))}
                          {" · "}
                        </>
                      )}
                      <a href={g.link}>
                        Explicação completa
                        <span className="sr-only">: {g.term}</span>
                      </a>
                    </span>
                  </dd>
                </div>
              ))}
          </dl>
        </section>
      ))}
    </>
  );
}
