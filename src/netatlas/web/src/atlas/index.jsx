import { Notice, PageHeader, useResource } from "../components.jsx";
import { Chat } from "./Chat.jsx";
import { Consult } from "./Consult.jsx";
import { Knowledge } from "./Knowledge.jsx";
import "../knowledge/knowledge.css";
import "./atlas.css";

const knowledge = ["", "Atlas Conhecimento — consulta local"];
const ai = ["conversa", "Atlas IA — respostas generativas"];
const base = ["knowledge", "Base de conhecimento"];

/** #atlas (Atlas Conhecimento, the default), #atlas/conversa (Atlas IA, only
 *  when the server has a provider configured) and #atlas/knowledge. */
export function Atlas({ params = [] }) {
  const status = useResource("/atlas/status");
  const aiConfigured = status.value?.data?.ai?.configured === true;
  const sections = aiConfigured ? [knowledge, ai, base] : [knowledge, base];
  const current = [ai[0], base[0]].includes(params[0]) ? params[0] : "";
  return (
    <>
      <PageHeader
        title="Atlas"
        subtitle="Assistente de Redes de Computadores do NetAtlas: explicações, referências e práticas a partir da base de conhecimento local."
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
      {current === base[0] ? (
        <Knowledge />
      ) : current === ai[0] && aiConfigured ? (
        <Chat />
      ) : current === ai[0] && status.loading ? null : (
        <>
          {current === ai[0] && (
            <Notice quiet>
              O Atlas IA não está configurado nesta instalação. O Atlas
              Conhecimento funciona sem ele.
            </Notice>
          )}
          <Consult aiConfigured={aiConfigured} />
        </>
      )}
    </>
  );
}
