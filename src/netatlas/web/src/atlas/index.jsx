import { PageHeader } from "../components.jsx";
import { Consult } from "./Consult.jsx";
import { Knowledge } from "./Knowledge.jsx";
import "./atlas.css";

const sections = [
  ["", "Consulta"],
  ["knowledge", "Base de conhecimento"],
];

/** #atlas (query mode) and #atlas/knowledge (knowledge base management). */
export function Atlas({ params = [] }) {
  const current = params[0] === "knowledge" ? "knowledge" : "";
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
      {current === "knowledge" ? <Knowledge /> : <Consult />}
    </>
  );
}
