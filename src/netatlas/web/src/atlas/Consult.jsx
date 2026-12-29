import { useEffect, useState } from "react";
import { takeAtlasHandOff } from "../atlas-handoff.js";
import { Field, Notice, useAction } from "../components.jsx";
import {
  Excerpt,
  FlagNotes,
  Location,
  Recommendations,
  isRoute,
} from "./common.jsx";

const sources = [
  ["", "Todas as fontes ativas"],
  ["livro", "Livros importados"],
  ["netatlas-artigo", "Artigos do NetAtlas"],
  ["netatlas-protocolo", "Biblioteca de protocolos"],
  ["netatlas-glossario", "Glossário"],
  ["netatlas-ajuda", "Central de ajuda"],
];

/** Query mode: a search over the local knowledge base, with no AI model. */
export function Consult() {
  const search = useAction();
  const [question, setQuestion] = useState("");
  useEffect(() => {
    const pending = takeAtlasHandOff();
    if (pending?.query) setQuestion(pending.query);
  }, []);
  async function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = question.trim();
    if (!text) return search.fail("Escreva uma pergunta ou um termo.");
    const body = { question: text, limit: 8 };
    if (form.get("category")) body.category = form.get("category");
    const chapter = form.get("chapter");
    if (chapter) body.chapter = Number(chapter);
    await search.run("/atlas/knowledge/search", body);
  }
  const data = search.value?.data;
  return (
    <section className="card" aria-labelledby="atlas-consult-title">
      <div className="card-heading">
        <div>
          <h2 id="atlas-consult-title">Consulta à base de conhecimento</h2>
          <p>
            Pesquisa local nos livros importados e nos conteúdos do NetAtlas.
            Mostra onde o assunto está; não gera texto com IA.
          </p>
        </div>
      </div>
      <form className="atlas-consult-form" onSubmit={submit}>
        <fieldset disabled={search.busy}>
          <legend className="sr-only">Pesquisa</legend>
          <div className="field atlas-question">
            <label htmlFor="atlas-consult-question">Pergunta ou termo</label>
            <input
              id="atlas-consult-question"
              type="search"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              maxLength="500"
              autoComplete="off"
              placeholder="Ex.: diferença entre controle de fluxo e congestionamento"
            />
          </div>
          <div className="form-grid">
            <Field label="Fonte" name="category" defaultValue="">
              {sources.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </Field>
            <Field
              label="Capítulo (opcional)"
              name="chapter"
              type="number"
              min="1"
              max="99"
              inputMode="numeric"
            />
          </div>
          <button className="primary" type="submit">
            {search.busy ? "Pesquisando…" : "Pesquisar"}
          </button>
        </fieldset>
      </form>
      {search.error && <Notice error>{search.error}</Notice>}
      {data && (
        <div className="atlas-results" aria-live="polite">
          <p className="footnote" role="status">
            {data.results.length
              ? `${data.results.length} trecho(s) encontrado(s), do mais ao menos relevante.`
              : "Nenhum trecho encontrado. Tente um sinônimo, a sigla ou o termo em inglês."}
          </p>
          <ol className="atlas-result-list">
            {data.results.map((result) => (
              <li key={result.chunk_id} className="atlas-result">
                <Location location={result.location} />
                <Excerpt segments={result.excerpt} />
                <FlagNotes flags={result.flags} />
                {isRoute(result.location.route) && (
                  <a className="tag-link" href={result.location.route}>
                    Abrir no NetAtlas
                  </a>
                )}
              </li>
            ))}
          </ol>
          <Recommendations value={data.recommendations} />
        </div>
      )}
    </section>
  );
}
