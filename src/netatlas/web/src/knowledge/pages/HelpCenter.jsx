import { useMemo, useState } from "react";
import { PageHeader } from "../../components.jsx";
import { help } from "../content/index.js";
import { toolById } from "../content/tools.js";
import { Markdown } from "../components/Markdown.jsx";
import {
  NotFound,
  Pager,
  Reading,
  Related,
  SearchField,
  closing,
  useTitle,
} from "../components/common.jsx";
import { searchHelp } from "../lib/indexes.js";

const sections = [
  ["platform", "Conhecendo a plataforma"],
  ["tools", "Guia de ferramentas"],
  ["troubleshooting", "Resolução de problemas"],
];

function Home() {
  const [query, setQuery] = useState("");
  useTitle("Central de ajuda");
  const results = useMemo(
    () => (query.trim() ? searchHelp(query) : []),
    [query],
  );
  return (
    <>
      <PageHeader
        title="Central de ajuda"
        subtitle="Como usar o NetAtlas: visão geral, guia de cada ferramenta e roteiros para situações reais. Para aprender redes, use a área Aprender."
      />
      <section className="card">
        <SearchField
          id="help-search"
          label="Pesquisar na central de ajuda"
          placeholder="Ex.: site fora do ar, certificado, sub-rede, perda"
          value={query}
          onChange={setQuery}
          count={results.length}
        />
        {results.length > 0 && (
          <ul className="result-list" aria-label="Resultados da pesquisa">
            {results.map((r) => (
              <li key={r.href}>
                <a href={r.href}>{r.title}</a>
                {r.summary && <p>{r.summary}</p>}
              </li>
            ))}
          </ul>
        )}
      </section>
      {!query.trim() &&
        sections.map(([id, title]) => (
          <section key={id} aria-labelledby={`help-${id}`}>
            <h2 id={`help-${id}`} className="section-title">
              {title}
            </h2>
            <ul className="category-grid">
              {help
                .filter((h) => h.section === id)
                .map((h) => (
                  <li key={h.href} className="card category-card">
                    <h3>
                      <a href={h.href}>{h.title}</a>
                    </h3>
                    <p>{h.summary}</p>
                  </li>
                ))}
            </ul>
          </section>
        ))}
    </>
  );
}

function Page({ page }) {
  const siblings = help.filter((h) => h.section === page.section);
  const index = siblings.indexOf(page);
  const sectionTitle = sections.find(([id]) => id === page.section)[1];
  const tool = page.tool && toolById.get(page.tool);
  return (
    <Reading
      crumbs={[["Central de ajuda", "#help"], [sectionTitle], [page.title]]}
      eyebrow={sectionTitle}
      title={page.title}
      summary={page.summary}
      headings={[...page.headings, ...closing(page)]}
    >
      {tool && (
        <p>
          <a className="button primary" href={`#${tool.id}`}>
            Abrir {tool.title}
          </a>
        </p>
      )}
      <Markdown blocks={page.blocks} />
      <Related labs={page.labs} tools={page.tools} articles={page.articles} />
      {tool && (
        <p>
          <a className="button primary" href={`#${tool.id}`}>
            Abrir {tool.title}
          </a>
        </p>
      )}
      <Pager
        label={sectionTitle}
        previous={siblings[index - 1]}
        next={siblings[index + 1]}
      />
    </Reading>
  );
}

export function HelpCenter({ params = [] }) {
  if (!params.length) return <Home />;
  const href = `#help/${params.join("/")}`;
  const page = help.find((h) => h.href === href);
  if (!page)
    return (
      <NotFound
        what="Guia"
        back="#help"
        backLabel="Voltar para a Central de ajuda"
      />
    );
  return <Page key={page.href} page={page} />;
}
