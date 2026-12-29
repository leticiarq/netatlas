import { useMemo, useState } from "react";
import { PageHeader } from "../../components.jsx";
import { categories, categoryById } from "../content/categories.js";
import { articles, articleById, protocols } from "../content/index.js";
import { labs } from "../content/labs.js";
import { Markdown } from "../components/Markdown.jsx";
import {
  Crumbs,
  NotFound,
  Pager,
  Reading,
  RefList,
  closing,
  Related,
  SearchField,
  useTitle,
} from "../components/common.jsx";
import { searchAll } from "../lib/indexes.js";

const studyOrder = [...categories].sort((a, b) => a.study - b.study);
const kindLabel = {
  article: "Artigo",
  protocol: "Protocolo",
  lab: "Laboratório",
  glossary: "Glossário",
  help: "Central de ajuda",
  experiment: "Experimento real",
};

function Results({ query }) {
  const results = useMemo(() => searchAll(query.value), [query.value]);
  return (
    <>
      <SearchField
        id="learn-search"
        label="Pesquisar conteúdos, protocolos e termos"
        placeholder="Ex.: handshake, máscara, DNS, roteamento, wireless"
        value={query.value}
        onChange={query.set}
        count={results.length}
      />
      {query.value.trim() && results.length > 0 && (
        <ul className="result-list" aria-label="Resultados da pesquisa">
          {results.map((r) => (
            <li key={`${r.kind}-${r.id}`}>
              <a href={r.href}>{r.title}</a>
              <small>
                {kindLabel[r.kind]}
                {r.context ? ` · ${r.context}` : ""}
              </small>
              {r.summary && <p>{r.summary}</p>}
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

function Home() {
  const [value, set] = useState("");
  useTitle("Aprender");
  return (
    <>
      <PageHeader
        title="Redes de Computadores"
        subtitle="Conteúdo original em português, com abordagem top-down inspirada em Kurose e Ross, simulações e experimentos com as ferramentas do NetAtlas."
      />
      <section className="card" aria-labelledby="search-title">
        <h2 id="search-title" className="sr-only">
          Pesquisa
        </h2>
        <Results query={{ value, set }} />
      </section>
      {!value.trim() && (
        <>
          <section aria-labelledby="categories-title">
            <h2 id="categories-title" className="section-title">
              Categorias de estudo
            </h2>
            <ul className="category-grid">
              {categories.map((c) => {
                const items = articles.filter((a) => a.category === c.id);
                return (
                  <li key={c.id} className="card category-card">
                    <h3>
                      <a href={`#learning/${c.id}`}>{c.title}</a>
                    </h3>
                    <p>{c.description}</p>
                    <small>
                      {items.length}{" "}
                      {items.length === 1 ? "conteúdo" : "conteúdos"} · etapa{" "}
                      {c.study} da ordem sugerida
                    </small>
                  </li>
                );
              })}
            </ul>
          </section>
          <div className="grid-halves">
            <section className="card" aria-labelledby="order-title">
              <h2 id="order-title">Sugestão de ordem de estudo</h2>
              <p className="footnote">
                Comece pelos fundamentos e pelas medidas de desempenho; depois
                desça da aplicação até a camada física, como em uma abordagem
                top-down, e termine com redes sem fio, segurança e redes
                modernas.
              </p>
              <ol className="study-order">
                {studyOrder.map((c) => (
                  <li key={c.id}>
                    <a href={`#learning/${c.id}`}>{c.title}</a>
                  </li>
                ))}
              </ol>
            </section>
            <section className="card" aria-labelledby="practice-title">
              <h2 id="practice-title">Pratique</h2>
              <p>
                {labs.length} laboratórios simulados rodam no navegador, sem
                tráfego de rede. Os experimentos reais usam as ferramentas do
                NetAtlas, sempre com destinos autorizados.
              </p>
              <ul className="link-list">
                <li>
                  <a href="#labs">Laboratórios e experimentos</a>
                </li>
                <li>
                  <a href="#protocols">
                    Biblioteca de {protocols.length} protocolos
                  </a>
                </li>
                <li>
                  <a href="#glossary">Glossário</a>
                </li>
                <li>
                  <a href="#references">Referências confiáveis</a>
                </li>
              </ul>
            </section>
          </div>
          <section className="card" aria-labelledby="protocols-title">
            <h2 id="protocols-title">Protocolos relacionados</h2>
            <ul className="chip-list">
              {protocols.map((p) => (
                <li key={p.id}>
                  <a className="tag-link" href={p.href} title={p.name}>
                    {p.acronym}
                  </a>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </>
  );
}

function Category({ category }) {
  useTitle(category.title);
  const items = articles.filter((a) => a.category === category.id);
  const position = studyOrder.indexOf(category);
  return (
    <>
      <Crumbs items={[["Aprender", "#learning"], [category.title]]} />
      <PageHeader title={category.title} subtitle={category.description} />
      <section className="card" aria-labelledby="contents-title">
        <h2 id="contents-title">Conteúdos</h2>
        <ol className="article-list">
          {items.map((a) => (
            <li key={a.id}>
              <a href={a.href}>{a.title}</a>
              <p>{a.summary}</p>
            </li>
          ))}
        </ol>
      </section>
      <Pager
        label="Categorias na ordem de estudo"
        previous={
          studyOrder[position - 1] && {
            href: `#learning/${studyOrder[position - 1].id}`,
            title: studyOrder[position - 1].title,
          }
        }
        next={
          studyOrder[position + 1] && {
            href: `#learning/${studyOrder[position + 1].id}`,
            title: studyOrder[position + 1].title,
          }
        }
      />
    </>
  );
}

function Article({ article }) {
  const category = categoryById.get(article.category);
  const siblings = articles.filter((a) => a.category === article.category);
  const index = siblings.indexOf(article);
  return (
    <Reading
      crumbs={[
        ["Aprender", "#learning"],
        [category.title, `#learning/${category.id}`],
        [article.title],
      ]}
      eyebrow={category.title}
      title={article.title}
      summary={article.summary}
      headings={[...article.headings, ...closing(article)]}
      route={article.href}
    >
      <Markdown blocks={article.blocks} />
      <Related
        labs={article.labs}
        tools={article.tools}
        protocols={article.protocols}
      />
      <RefList ids={article.refs} />
      <Pager
        label={`Conteúdos de ${category.title}`}
        previous={siblings[index - 1]}
        next={siblings[index + 1]}
      />
      <p className="footnote">
        <a href={`#learning/${category.id}`}>Voltar para {category.title}</a>
      </p>
    </Reading>
  );
}

export function Learn({ params: [categoryId, slug] = [] }) {
  if (!categoryId) return <Home />;
  const category = categoryById.get(categoryId);
  if (!category)
    return (
      <NotFound
        what="Categoria"
        back="#learning"
        backLabel="Voltar para Aprender"
      />
    );
  if (!slug) return <Category category={category} />;
  const article = articleById.get(`${categoryId}/${slug}`);
  if (!article)
    return (
      <NotFound
        what="Conteúdo"
        back={`#learning/${categoryId}`}
        backLabel={`Voltar para ${category.title}`}
      />
    );
  return <Article key={article.id} article={article} />;
}
