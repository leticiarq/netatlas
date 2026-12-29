import { useEffect, useRef, useState } from "react";
import { handOffToAtlas, takeAtlasHandOff } from "../atlas-handoff.js";
import { Field, Notice, useAction } from "../components.jsx";
import { Answer } from "./Answer.jsx";
import { Excerpt, FlagNotes, Location, isRoute } from "./common.jsx";

const sources = [
  ["", "Todas as fontes ativas"],
  ["livro", "Livros importados"],
  ["netatlas-artigo", "Artigos do NetAtlas"],
  ["netatlas-protocolo", "Biblioteca de protocolos"],
  ["netatlas-glossario", "Glossário"],
  ["netatlas-ajuda", "Central de ajuda"],
];

function Results({ items }) {
  return (
    <ol className="atlas-result-list">
      {items.map((result) => (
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
  );
}

function searchNote(retrieval) {
  const time = `${Number(retrieval.seconds).toLocaleString("pt-BR", { maximumFractionDigits: 2 })} s`;
  return retrieval.mode === "hibrida"
    ? `Busca textual e semântica, em ${time}.`
    : `Busca textual, em ${time}${retrieval.reason ? ` (${retrieval.reason})` : ""}.`;
}

/** Atlas Conhecimento, the default mode: existing content, no generated text. */
export function Consult({ aiConfigured = false }) {
  const search = useAction();
  const [question, setQuestion] = useState("");
  const [context, setContext] = useState(null); // page being studied
  const [diagnostic, setDiagnostic] = useState(null);
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const pending = takeAtlasHandOff();
    if (pending?.query) setQuestion(pending.query);
    if (pending?.content) setContext(pending.content);
    if (pending?.diagnostic) {
      setDiagnostic(pending);
      search.run("/atlas/knowledge/answer", {
        question: "Explique este resultado de diagnóstico.",
        diagnostic: pending.diagnostic,
      });
    }
    // Runs once: the handoff is consumed on arrival.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = question.trim();
    if (!text) return search.fail("Escreva uma pergunta ou um termo.");
    setDiagnostic(null);
    const category = form.get("category");
    const chapter = form.get("chapter");
    if (category || chapter) {
      // A filtered question asks for passages, not for an explanation.
      const body = { question: text, limit: 8 };
      if (category) body.category = category;
      if (chapter) body.chapter = Number(chapter);
      return search.run("/atlas/knowledge/search", body);
    }
    const body = { question: text };
    if (context) body.content = context.route;
    await search.run("/atlas/knowledge/answer", body);
  }

  const data = search.value?.data;
  const found = data?.results.length
    ? `${data.results.length} trecho(s) encontrado(s), do mais ao menos relevante.`
    : "Nenhum trecho encontrado. Tente um sinônimo, a sigla ou o termo em inglês.";
  return (
    <section className="card" aria-labelledby="atlas-consult-title">
      <div className="card-heading">
        <div>
          <h2 id="atlas-consult-title">
            Atlas Conhecimento{" "}
            <span className="atlas-badge">Consulta local</span>
          </h2>
          <p>
            Reúne artigos, protocolos e referências da base local sobre a sua
            pergunta. Os textos já existiam: nada é gerado por IA nem enviado
            para fora deste servidor.
          </p>
        </div>
      </div>
      {context && isRoute(context.route) && (
        <p className="atlas-context">
          Conteúdo em estudo: <a href={context.route}>{context.title}</a>{" "}
          <button
            type="button"
            className="button small"
            onClick={() => setContext(null)}
          >
            Remover contexto
          </button>
        </p>
      )}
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
              placeholder={
                context
                  ? "Ex.: Explique este conteúdo."
                  : "Ex.: Como funciona o DHCP?"
              }
            />
          </div>
          <details className="details">
            <summary>Procurar trechos em uma fonte ou capítulo</summary>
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
          </details>
          <button className="primary" type="submit">
            {search.busy ? "Consultando…" : "Consultar"}
          </button>
        </fieldset>
      </form>
      {search.error && <Notice error>{search.error}</Notice>}
      {data && (
        <div className="atlas-results" aria-live="polite">
          {data.answer ? (
            <>
              <Answer answer={data.answer} diagnostic={diagnostic?.result} />
              {data.results.length > 0 && (
                <details className="details">
                  <summary>
                    Trechos encontrados na base ({data.results.length})
                  </summary>
                  <Results items={data.results} />
                </details>
              )}
              <p className="footnote" role="status">
                {searchNote(data.retrieval)}
              </p>
            </>
          ) : (
            <>
              <p className="footnote" role="status">
                {found}
              </p>
              <Results items={data.results} />
            </>
          )}
          {aiConfigured && (
            <a
              className="button small"
              href="#atlas/conversa"
              onClick={() =>
                handOffToAtlas({
                  content: context || undefined,
                  diagnostic: diagnostic?.diagnostic,
                })
              }
            >
              Continuar no Atlas IA
            </a>
          )}
        </div>
      )}
    </section>
  );
}
