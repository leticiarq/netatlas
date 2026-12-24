import { Diagram } from "../diagrams/index.jsx";
import { experimentById } from "../content/experiments.js";
import { labById } from "../content/labs.js";

/* Everything is rendered as React elements from parsed data: no HTML string
   from a content file ever reaches the DOM. */
export function Inline({ tokens }) {
  return tokens.map((t, i) => {
    if (t.type === "text") return t.text;
    if (t.type === "code") return <code key={i}>{t.text}</code>;
    if (t.type === "strong")
      return (
        <strong key={i}>
          <Inline tokens={t.children} />
        </strong>
      );
    if (t.type === "em")
      return (
        <em key={i}>
          <Inline tokens={t.children} />
        </em>
      );
    if (t.type === "link") {
      const external = t.href.startsWith("https://");
      return (
        <a
          key={i}
          href={t.href}
          {...(external
            ? { target: "_blank", rel: "noopener noreferrer" }
            : {})}
        >
          <Inline tokens={t.children} />
          {external && <span className="sr-only"> (abre em nova aba)</span>}
        </a>
      );
    }
    return null;
  });
}

function LabCard({ id }) {
  const lab = labById.get(id);
  return (
    <aside className="inline-card" aria-label={`Laboratório ${lab.title}`}>
      <span className="inline-card-kind">
        Laboratório simulado {String(lab.number).padStart(2, "0")}
      </span>
      <strong>{lab.title}</strong>
      <p>{lab.summary}</p>
      <a className="button small" href={`#labs/${lab.id}`}>
        Abrir laboratório<span className="sr-only">: {lab.title}</span>
      </a>
    </aside>
  );
}

function ExperimentCard({ id }) {
  const experiment = experimentById.get(id);
  return (
    <aside
      className="inline-card"
      aria-label={`Experimento real ${experiment.title}`}
    >
      <span className="inline-card-kind">Experimento real</span>
      <strong>{experiment.title}</strong>
      <p>{experiment.summary}</p>
      <a className="button small" href={`#labs/real/${experiment.id}`}>
        Abrir experimento<span className="sr-only">: {experiment.title}</span>
      </a>
    </aside>
  );
}

function Block({ block }) {
  switch (block.type) {
    case "heading": {
      const Tag = `h${block.level}`;
      return (
        <Tag id={block.id} tabIndex="-1">
          {block.text}
        </Tag>
      );
    }
    case "paragraph":
      return (
        <p>
          <Inline tokens={block.children} />
        </p>
      );
    case "list": {
      const Tag = block.ordered ? "ol" : "ul";
      return (
        <Tag
          start={block.ordered && block.start !== 1 ? block.start : undefined}
        >
          {block.items.map((item, i) => (
            <li key={i}>
              <Inline tokens={item} />
            </li>
          ))}
        </Tag>
      );
    }
    case "table":
      return (
        <div className="table-scroll">
          <table className="compact content-table">
            <thead>
              <tr>
                {block.head.map((cell, i) => (
                  <th scope="col" key={i}>
                    <Inline tokens={cell} />
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {block.rows.map((row, r) => (
                <tr key={r}>
                  {row.map((cell, c) => (
                    <td key={c}>
                      <Inline tokens={cell} />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    case "code":
      return (
        <pre
          className="content-code"
          tabIndex="0"
          aria-label={block.lang ? `Exemplo (${block.lang})` : "Exemplo"}
        >
          <code>{block.text}</code>
        </pre>
      );
    case "note":
      return (
        <p className="content-note">
          <Inline tokens={block.children} />
        </p>
      );
    case "qa":
      return (
        <details className="review-question">
          <summary>
            <Inline tokens={block.question} />
          </summary>
          <p>
            <Inline tokens={block.answer} />
          </p>
        </details>
      );
    case "directive":
      if (block.name === "diagram") return <Diagram args={block.args} />;
      if (block.name === "lab") return <LabCard id={block.args[0]} />;
      if (block.name === "experiment")
        return <ExperimentCard id={block.args[0]} />;
      return null;
    default:
      return null;
  }
}

export function Markdown({ blocks }) {
  return blocks.map((block, i) => <Block key={i} block={block} />);
}
