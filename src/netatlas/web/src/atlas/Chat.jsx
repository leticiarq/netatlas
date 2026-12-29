import { useEffect, useRef, useState } from "react";
import { Notice, useApi } from "../components.jsx";
import { handOffToAtlas, takeAtlasHandOff } from "../atlas-handoff.js";
import { answerBlocks, inlineTokens } from "./answer-text.js";
import { FlagNotes, Location, Recommendations, isRoute } from "./common.jsx";

const stages = {
  busca: "Pesquisando na base de conhecimento…",
  geracao: "Gerando a resposta com o modelo local…",
};

const groundingLabels = {
  kurose: "Cita trechos do livro de Kurose e Ross",
  netatlas: "Cita conteúdos do NetAtlas",
  kurose_e_netatlas:
    "Cita trechos do livro de Kurose e Ross e conteúdos do NetAtlas",
  conhecimento_geral:
    "Conhecimento geral do modelo: nenhuma fonte recuperada foi citada",
  sistema: "Resposta do sistema: o modelo local não foi consultado",
};

/** A reference from the API (knowledge-base metadata) in Location's shape. */
export function referenceLocation(ref) {
  const pair = (start, end) => (start ? [start, end || start] : undefined);
  return {
    document: ref.title,
    edition: ref.edition || undefined,
    chapter: ref.chapter || undefined,
    chapter_title: ref.chapter_title || undefined,
    section: ref.section || undefined,
    section_title: ref.section_title || undefined,
    pdf_pages: pair(ref.pdf_page_start, ref.pdf_page_end),
    printed_pages: pair(ref.printed_page_start, ref.printed_page_end),
    printed_pages_source: ref.printed_status || undefined,
  };
}

/** Inline tokens of a model answer; citations are buttons to the reference. */
function Inline({ tokens, anchor }) {
  return tokens.map((token, index) => {
    if (token.type === "cite")
      // A button, not a link: the hash belongs to the router.
      return (
        <button
          key={index}
          type="button"
          className="atlas-cite"
          aria-label={`Ir para ${token.id}`}
          onClick={() => {
            const target = document.getElementById(`${anchor}-${token.id}`);
            target?.scrollIntoView({ block: "nearest" });
            target?.focus();
          }}
        >
          {token.id.replace("fonte-", "")}
        </button>
      );
    if (token.type === "code") return <code key={index}>{token.text}</code>;
    if (token.children) {
      const Tag = token.type === "strong" ? "strong" : "em";
      return (
        <Tag key={index}>
          <Inline tokens={token.children} anchor={anchor} />
        </Tag>
      );
    }
    return token.text;
  });
}

/** Model text as React elements only; HTML in it stays visible as text. */
export function AnswerText({ text, anchor }) {
  const inline = (value) => (
    <Inline tokens={inlineTokens(value)} anchor={anchor} />
  );
  return answerBlocks(text).map((block, index) => {
    if (block.type === "code")
      return (
        <pre key={index} className="atlas-code" tabIndex="0">
          <code>{block.text}</code>
        </pre>
      );
    if (block.type === "list") {
      const Tag = block.ordered ? "ol" : "ul";
      return (
        <Tag key={index} start={block.start > 1 ? block.start : undefined}>
          {block.items.map((item, i) => (
            <li key={i}>{inline(item)}</li>
          ))}
        </Tag>
      );
    }
    return (
      <p
        key={index}
        className={block.type === "heading" ? "atlas-answer-title" : undefined}
      >
        {inline(block.text)}
      </p>
    );
  });
}

function References({ message, anchor }) {
  const cited = message.sources.filter((s) =>
    message.citations?.includes(s.id),
  );
  const others = message.sources.filter(
    (s) => !message.citations?.includes(s.id),
  );
  const item = (ref) => (
    <li
      key={ref.id}
      id={`${anchor}-${ref.id}`}
      className="atlas-result"
      tabIndex={-1}
    >
      <span className="atlas-ref-id">
        {ref.id} · {ref.origin === "kurose" ? "Livro" : "NetAtlas"}
      </span>
      <Location location={referenceLocation(ref)} />
      <FlagNotes flags={ref.flags?.filter((flag) => flag !== "ocr")} />
      {ref.origin === "netatlas" && isRoute(ref.route) && (
        <a className="tag-link" href={ref.route}>
          Abrir no NetAtlas
        </a>
      )}
    </li>
  );
  return (
    <>
      {cited.length > 0 && (
        <section aria-label="Fontes consultadas">
          <h3>Fontes consultadas</h3>
          <ol className="atlas-result-list">{cited.map(item)}</ol>
        </section>
      )}
      {others.length > 0 && (
        <details className="details">
          <summary>
            Outras fontes recuperadas e não citadas ({others.length})
          </summary>
          <ol className="atlas-result-list">{others.map(item)}</ol>
        </details>
      )}
    </>
  );
}

function seconds(value) {
  return `${Number(value || 0).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} s`;
}

function AtlasMessage({ message, index }) {
  const anchor = `atlas-${index}`;
  const done = message.status === "done";
  return (
    <article
      className="atlas-message atlas-answer"
      aria-label="Resposta do Atlas"
    >
      {message.stage && !done && message.status === "streaming" && (
        <p className="atlas-stage" role="status">
          <span className="loading">{stages[message.stage]}</span>
        </p>
      )}
      {message.rewrite?.length > 0 && (
        <p className="atlas-muted">
          A busca foi complementada com termos técnicos sugeridos pelo modelo:{" "}
          {message.rewrite.join(", ")}.
        </p>
      )}
      {message.text && (
        <div className="atlas-answer-text">
          <AnswerText text={message.text} anchor={anchor} />
        </div>
      )}
      {message.status === "cancelled" && (
        <Notice quiet>
          Resposta cancelada. O texto parcial não foi verificado.
        </Notice>
      )}
      {message.status === "error" && <Notice error>{message.error}</Notice>}
      {done && (
        <>
          <p className={`atlas-grounding atlas-grounding-${message.grounding}`}>
            {groundingLabels[message.grounding]}
          </p>
          {message.grounding !== "sistema" && (
            <p className="atlas-muted">
              Texto gerado por IA experimental; pode conter erros. Confira nas
              referências.
            </p>
          )}
          {!message.evidence_ok && (
            <Notice quiet>
              Evidências insuficientes: as fontes encontradas podem não
              responder completamente à pergunta.
            </Notice>
          )}
          {message.warnings?.length > 0 && (
            <ul
              className="atlas-flags"
              aria-label="Verificação das referências"
            >
              {message.warnings.map((warning) => (
                <li key={warning}>Verificação: {warning}.</li>
              ))}
            </ul>
          )}
          <References message={message} anchor={anchor} />
          <Recommendations value={message.recommendations} />
          {message.timings?.first_token_s !== undefined && (
            <p className="footnote">
              Busca {seconds(message.timings.search_original_s)}
              {message.timings.rewrite_s !== undefined &&
                ` · reformulação ${seconds(message.timings.rewrite_s)}`}
              {` · primeiro trecho ${seconds(message.timings.first_token_s)}`}
              {` · total ${seconds(message.timings.total_s)}`}
            </p>
          )}
        </>
      )}
    </article>
  );
}

function ModelState({ status, content }) {
  if (!status)
    return <p className="atlas-muted">Verificando o modelo local…</p>;
  if (status.available)
    return (
      <p className="atlas-model atlas-model-on" role="status">
        Modo assistente · modelo local {status.model}
        {status.parameters ? ` (${status.parameters})` : ""} disponível
        {status.loaded ? " e carregado" : "; carrega na primeira pergunta"}.
      </p>
    );
  return (
    <div className="atlas-model atlas-model-off" role="status">
      <p>
        Modo assistente indisponível: {status.reason}. O NetAtlas não usa
        serviços externos como alternativa.
      </p>
      <a
        className="button small"
        href="#atlas"
        onClick={() => content && handOffToAtlas({ query: content.title })}
      >
        Usar o modo consulta (sem IA)
      </a>
    </div>
  );
}

/** Assistant mode: conversation with the local model, verified references. */
export function Chat() {
  const api = useApi();
  const [status, setStatus] = useState(null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [shared, setShared] = useState(null);
  const [content, setContent] = useState(null);
  const [error, setError] = useState(null);
  const conversation = useRef(null);
  const controller = useRef(null);
  const busy = messages.some((m) => m.status === "streaming");

  useEffect(() => {
    let alive = true;
    api("/atlas/model", { timeout: 8000 })
      .then((result) => alive && setStatus(result.data))
      .catch(
        (failure) =>
          alive && setStatus({ available: false, reason: failure.message }),
      );
    return () => {
      alive = false;
      controller.current?.abort();
    };
  }, [api]);

  const update = (patch) =>
    setMessages((list) => {
      const copy = list.slice();
      const last = { ...copy[copy.length - 1] };
      copy[copy.length - 1] =
        typeof patch === "function" ? patch(last) : { ...last, ...patch };
      return copy;
    });

  async function send(text, diagnostic) {
    setError(null);
    const body = { message: text };
    if (conversation.current) body.conversation_id = conversation.current;
    if (diagnostic) body.diagnostic = diagnostic;
    if (content) body.content = content.route;
    setMessages((list) => [
      ...list,
      { role: "user", text, diagnostic: Boolean(diagnostic) },
      {
        role: "atlas",
        status: "streaming",
        stage: "busca",
        text: "",
        sources: [],
      },
    ]);
    controller.current = new AbortController();
    try {
      await api.stream("/atlas/chat", {
        body,
        signal: controller.current.signal,
        onEvent(event) {
          if (event.type === "start")
            conversation.current = event.conversation_id;
          else if (event.type === "stage") update({ stage: event.stage });
          else if (event.type === "retrieval")
            update({ sources: event.sources, rewrite: event.rewrite_terms });
          else if (event.type === "token")
            update((last) => ({ ...last, text: last.text + event.text }));
          else if (event.type === "done")
            update({ ...event, text: event.answer, status: "done" });
          else if (event.type === "cancelled") update({ status: "cancelled" });
          else if (event.type === "error")
            update({ status: "error", error: event.message });
        },
      });
      update((last) =>
        last.status === "streaming"
          ? {
              ...last,
              status: "error",
              error: "A resposta terminou sem conclusão.",
            }
          : last,
      );
    } catch (failure) {
      update((last) =>
        controller.current?.signal.aborted
          ? { ...last, status: "cancelled" }
          : { ...last, status: "error", error: failure.message },
      );
    } finally {
      controller.current = null;
    }
  }

  useEffect(() => {
    const pending = takeAtlasHandOff();
    if (pending?.content) setContent(pending.content);
    if (pending?.diagnostic) {
      setShared(pending.diagnostic);
      send("Explique este resultado de diagnóstico.", pending.diagnostic);
    }
    // Runs once: the handoff is consumed on arrival.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function submit(event) {
    event.preventDefault();
    const text = question.trim();
    if (!text) return setError("Escreva uma pergunta.");
    setQuestion("");
    send(text);
  }

  async function cancel() {
    controller.current?.abort();
    try {
      await api("/atlas/chat/cancel", { method: "POST", body: {} });
    } catch {
      /* the aborted request already stops the generation */
    }
  }

  async function restart() {
    const id = conversation.current;
    conversation.current = null;
    setMessages([]);
    setShared(null);
    setContent(null);
    if (id)
      try {
        await api(`/atlas/conversations/${id}`, { method: "DELETE" });
      } catch {
        /* conversations also expire on the server */
      }
  }

  return (
    <section className="card atlas-chat" aria-labelledby="atlas-chat-title">
      <div className="card-heading">
        <div>
          <h2 id="atlas-chat-title">
            Conversa com o Atlas{" "}
            <span className="atlas-badge">Experimental</span>
          </h2>
          <p>
            As respostas são geradas por um modelo pequeno no seu computador e
            podem conter erros, mesmo quando citam fontes: verifique nas
            referências. O Atlas não executa comandos nem operações de rede.
          </p>
        </div>
        <button
          type="button"
          className="button small"
          onClick={restart}
          disabled={busy || (!messages.length && !content)}
        >
          Nova conversa
        </button>
      </div>
      <ModelState status={status} content={content} />
      {content && isRoute(content.route) && (
        <p className="atlas-context">
          Conteúdo em estudo: <a href={content.route}>{content.title}</a>
        </p>
      )}
      {shared && (
        <details className="details">
          <summary>Dados do diagnóstico compartilhados nesta conversa</summary>
          <pre className="mono">{JSON.stringify(shared, null, 2)}</pre>
        </details>
      )}
      <div className="atlas-thread" aria-live="polite">
        {messages.map((message, index) =>
          message.role === "user" ? (
            <p key={index} className="atlas-message atlas-question-bubble">
              {message.text}
            </p>
          ) : (
            <AtlasMessage key={index} message={message} index={index} />
          ),
        )}
      </div>
      <form className="atlas-consult-form" onSubmit={submit}>
        <fieldset disabled={!status?.available}>
          <legend className="sr-only">Nova mensagem</legend>
          <div className="field atlas-question">
            <label htmlFor="atlas-chat-question">Sua pergunta</label>
            <textarea
              id="atlas-chat-question"
              rows="3"
              value={question}
              maxLength="500"
              onChange={(e) => setQuestion(e.target.value)}
              placeholder={
                messages.length
                  ? "Ex.: Explique de maneira mais simples."
                  : content
                    ? "Ex.: Quais são os pontos principais deste conteúdo?"
                    : "Ex.: Qual a diferença entre controle de fluxo e de congestionamento?"
              }
            />
          </div>
          <div className="atlas-row-actions">
            <button className="primary" type="submit" disabled={busy}>
              Enviar
            </button>
            {busy && (
              <button type="button" className="button" onClick={cancel}>
                Cancelar resposta
              </button>
            )}
          </div>
        </fieldset>
      </form>
      {error && <Notice error>{error}</Notice>}
    </section>
  );
}
