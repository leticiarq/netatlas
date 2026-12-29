import { PageHeader } from "../components.jsx";
import { Chat } from "./Chat.jsx";
import { Consult } from "./Consult.jsx";
import { Knowledge } from "./Knowledge.jsx";
import "./atlas.css";

const sections = [
  ["", "Consulta (sem IA)"],
  ["conversa", "Conversa (IA experimental)"],
  ["knowledge", "Base de conhecimento"],
];

/** #atlas (query mode, the default), #atlas/conversa (AI), #atlas/knowledge. */
export function Atlas({ params = [] }) {
  const current = sections.some(([id]) => id && id === params[0])
    ? params[0]
    : "";
  return (
    <>
      <PageHeader
        title="Atlas"
        subtitle="Assistente de Redes de Computadores do NetAtlas, para pesquisar em livros e conteúdos com referências."
      />
      <nav className="segmented" aria-label="Seções do Atlas">
        {sections.map(([id, label]) => (
          <a
            key={id}
            className="button small"
            href={id ? `#atlas/${id}` : "#atlas"}
            aria-current={current === id ? "page" : undefined}
          >
            {label}
          </a>
        ))}
      </nav>
      {current === "knowledge" ? (
        <Knowledge />
      ) : current === "conversa" ? (
        <Chat />
      ) : (
        <Consult />
      )}
    </>
  );
}
