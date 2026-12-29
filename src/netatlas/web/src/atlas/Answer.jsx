import { Interpretation } from "../interpretation.jsx";
import { interpretMeasure } from "../interpret.js";
import { Markdown } from "../knowledge/components/Markdown.jsx";
import { parseMarkdown } from "../knowledge/lib/markdown.js";
import { Notice } from "../components.jsx";
import {
  Excerpt,
  FlagNotes,
  Location,
  Recommendations,
  isRoute,
} from "./common.jsx";

/** Content written for NetAtlas, rendered by the educational area's parser. */
function Body({ markdown }) {
  return (
    <div className="reading-body">
      <Markdown blocks={parseMarkdown(markdown)} />
    </div>
  );
}

function Comparison({ value }) {
  if (!value) return null;
  return (
    <section aria-label="Comparação">
      <h4>Comparação</h4>
      {value.markdown ? (
        <>
          <Body markdown={value.markdown} />
          <p className="footnote">
            Tabela do artigo{" "}
            <a href={value.source.route}>{value.source.title}</a>.
          </p>
        </>
      ) : (
        <dl className="atlas-facts">
          {value.items.map((item) => (
            <div key={item.route}>
              <dt>{item.term}</dt>
              <dd className="atlas-fact-text">{item.text}</dd>
            </div>
          ))}
        </dl>
      )}
    </section>
  );
}

/** Where the book treats the subject. Private: location and short excerpts. */
function BookReferences({ items }) {
  if (!items.length) return null;
  return (
    <section aria-label="Referências do livro">
      <h4>Onde está no livro</h4>
      <ol className="atlas-result-list">
        {items.map((item) => (
          <li key={item.chunk_id} className="atlas-result">
            <Location location={item.location} authors={item.authors} />
            <details className="details">
              <summary>Ver excerto</summary>
              <Excerpt segments={item.excerpt} />
              <FlagNotes flags={item.flags} />
            </details>
          </li>
        ))}
      </ol>
    </section>
  );
}

/** The three next steps, only when the related content exists. */
function Actions({ subject, related }) {
  const steps = [
    ["Estudar este conteúdo", subject, "button primary"],
    ["Experimentar na prática", related.labs[0], "button"],
    ["Abrir ferramenta", related.tools[0], "button"],
  ].filter(([, item]) => item && isRoute(item.route));
  if (!steps.length) return null;
  return (
    <div className="atlas-row-actions">
      {steps.map(([label, item, look]) => (
        <a key={label} className={look} href={item.route}>
          {label}
          <span className="sr-only">: {item.title}</span>
        </a>
      ))}
    </div>
  );
}

/** A structured answer made of existing content; `diagnostic` stays local. */
export function Answer({ answer, diagnostic }) {
  const reading = interpretMeasure(answer.measure);
  const book = <BookReferences items={answer.references} />;
  const bookFirst = answer.category === "bibliografia";
  return (
    <article className="atlas-structured" aria-label="Resposta do Atlas">
      {answer.answered && (
        <p className="atlas-ref-id">{answer.category_label}</p>
      )}
      <h3>{answer.subject?.title || "Sem resposta para esta pergunta"}</h3>
      {answer.notice && <Notice quiet>{answer.notice}</Notice>}
      {diagnostic && <Interpretation data={diagnostic} />}
      {reading && <Interpretation reading={reading} />}
      {bookFirst && book}
      {answer.definition ? (
        <p className="atlas-definition">
          <strong>{answer.definition.term}:</strong> {answer.definition.text}{" "}
          <a href={answer.definition.route}>Glossário</a>
        </p>
      ) : (
        answer.summary && <p className="atlas-definition">{answer.summary}</p>
      )}
      {answer.facts.length > 0 && (
        <dl className="atlas-facts" aria-label="Características principais">
          {answer.facts.map((fact) => (
            <div key={fact.label}>
              <dt>{fact.label}</dt>
              <dd className="atlas-fact-text">{fact.value}</dd>
            </div>
          ))}
        </dl>
      )}
      <Comparison value={answer.comparison} />
      {answer.sections.map((section) => (
        <section key={section.title} aria-label={section.title}>
          <h4>{section.title}</h4>
          <Body markdown={section.markdown} />
        </section>
      ))}
      {answer.diagram && (
        <details className="details">
          <summary>Ver diagrama</summary>
          <Body markdown={answer.diagram} />
        </details>
      )}
      <Actions subject={answer.subject} related={answer.related} />
      {!bookFirst && book}
      <Recommendations value={answer.related} title="Conteúdos relacionados" />
    </article>
  );
}
