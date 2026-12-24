import { PageHeader } from "../../components.jsx";
import { references, referenceSubjects } from "../content/references.js";
import { Crumbs, NotFound, useTitle } from "../components/common.jsx";

function RefTable({ items, caption }) {
  return (
    <div className="table-scroll">
      <table className="compact ref-table">
        <caption>{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Título</th>
            <th scope="col">Autor ou instituição</th>
            <th scope="col">Tipo</th>
            <th scope="col">Idioma</th>
            <th scope="col">Nível</th>
            <th scope="col">Acesso</th>
          </tr>
        </thead>
        <tbody>
          {items.map((r) => (
            <tr key={r.id}>
              <td>
                <a href={r.url} target="_blank" rel="noopener noreferrer">
                  {r.title}
                  <span className="sr-only"> (abre em nova aba)</span>
                </a>
                {r.status && <small className="ref-status">{r.status}</small>}
                {r.verified === "restricted" && (
                  <small className="ref-status">
                    Link não verificável automaticamente: a editora bloqueia
                    clientes automatizados. Não é um link quebrado comprovado.
                  </small>
                )}
              </td>
              <td>{r.author}</td>
              <td>{r.type}</td>
              <td>{r.language}</td>
              <td>{r.level}</td>
              <td>{r.access}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function References({ params: [subject] = [] }) {
  const entry = referenceSubjects.find(([id]) => id === subject);
  useTitle(entry ? `Referências · ${entry[1]}` : "Referências");
  if (subject && !entry)
    return (
      <NotFound
        what="Assunto"
        back="#references"
        backLabel="Voltar para Referências"
      />
    );
  const subjects = entry ? [entry] : referenceSubjects;
  return (
    <>
      {entry && <Crumbs items={[["Referências", "#references"], [entry[1]]]} />}
      <PageHeader
        title={entry ? `Referências · ${entry[1]}` : "Referências"}
        subtitle="Materiais oficiais e acadêmicos verificados, organizados por assunto. Cada artigo também lista suas próprias referências."
      />
      {!entry && (
        <nav className="card subject-index" aria-label="Assuntos">
          <ul className="chip-list">
            {referenceSubjects.map(([id, title]) => (
              <li key={id}>
                <a className="tag-link" href={`#references/${id}`}>
                  {title}
                </a>
              </li>
            ))}
          </ul>
          <p className="footnote">
            Links verificados em 24/12/2026. RFCs indicam quando foram
            atualizadas ou substituídas; prefira sempre a versão vigente.
          </p>
        </nav>
      )}
      {subjects.map(([id, title]) => (
        <section className="card" key={id} aria-labelledby={`subject-${id}`}>
          <h2 id={`subject-${id}`}>{title}</h2>
          <RefTable
            caption={`Referências de ${title}`}
            items={references.filter((r) => r.subject === id)}
          />
        </section>
      ))}
    </>
  );
}
