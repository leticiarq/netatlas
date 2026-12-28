import { PageHeader } from "../components.jsx";
import { Chat } from "./Chat.jsx";
import { Consult } from "./Consult.jsx";
import { Knowledge } from "./Knowledge.jsx";
import "./atlas.css";

const sections = [
  ["", "Conversa"],
  ["consulta", "Consulta (sem IA)"],
  ["knowledge", "Base de conhecimento"],
];

/** #atlas (assistant), #atlas/consulta (query mode), #atlas/knowledge. */
export function Atlas({ params = [] }) {
  const current = sections.some(([id]) => id && id === params[0])
    ? params[0]
    : "";
  return (
    <>
      <PageHeader
        title="Atlas"
        subtitle="Assistente de Redes de Computadores do NetAtlas, apoiado em livros e conteúdos verificáveis."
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
      ) : current === "consulta" ? (
        <Consult />
      ) : (
        <Chat />
      )}
    </>
  );
}
