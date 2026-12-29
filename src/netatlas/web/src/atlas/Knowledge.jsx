import { useEffect, useState } from "react";
import {
  Notice,
  Panel,
  Resource,
  Status,
  Table,
  plural,
  useAction,
  useResource,
} from "../components.jsx";

const statusText = {
  pending: ["Aguardando", "neutral"],
  processing: ["Processando", "attention"],
  indexed: ["Indexado", "ok"],
  partial: ["Indexado com limitações", "attention"],
  error: ["Erro", "attention"],
  removed: ["Removido", "neutral"],
};
const origins = { import: "Importado", netatlas: "NetAtlas" };

function DocumentStatus({ doc }) {
  const [label, tone] = statusText[doc.status] ?? [doc.status, "neutral"];
  return <Status tone={tone}>{label}</Status>;
}

function progress(doc) {
  if (doc.kind !== "pdf") return "—";
  return `${doc.pages_done}/${doc.page_count ?? "?"} páginas`;
}

/* While a job runs the status is polled; nothing polls when idle. */
function useJobPolling(status) {
  const running = status.value?.data?.job?.running;
  const { reload } = status;
  useEffect(() => {
    if (!running) return;
    const timer = setTimeout(reload, 2000);
    return () => clearTimeout(timer);
  }, [running, reload, status.value]);
}

function Job({ job, onCancel, busy }) {
  if (!job) return null;
  const share =
    job.total && job.done != null ? ` — ${job.done}/${job.total} páginas` : "";
  const kind = job.kind === "reindex" ? "Reindexação" : "Processamento";
  if (job.running)
    return (
      <Notice>
        {kind} em andamento{share}. A geração de respostas fica pausada até o
        fim.{" "}
        <button className="small" onClick={onCancel} disabled={busy}>
          Pausar
        </button>
      </Notice>
    );
  if (job.error) return <Notice error>{`${kind}: ${job.error}`}</Notice>;
  return <Notice quiet>{`${kind} concluído.`}</Notice>;
}

function Confirm({ text, action, onConfirm, onCancel, busy }) {
  return (
    <div className="atlas-confirm" role="group" aria-label="Confirmação">
      <p>{text}</p>
      <button className="primary small" onClick={onConfirm} disabled={busy}>
        {action}
      </button>
      <button className="small" onClick={onCancel} disabled={busy}>
        Cancelar
      </button>
    </div>
  );
}

/** Knowledge base management: state, documents and maintenance actions. */
export function Knowledge() {
  const status = useResource("/atlas/status");
  const documents = useResource("/atlas/knowledge/documents");
  const action = useAction();
  const [confirm, setConfirm] = useState(null);
  const [showBuiltin, setShowBuiltin] = useState(false);
  useJobPolling(status);
  const jobRunning = status.value?.data?.job?.running;
  const reloadDocuments = documents.reload;
  useEffect(() => {
    if (!jobRunning) reloadDocuments();
  }, [jobRunning, reloadDocuments]);

  async function run(path, body, method = "POST") {
    setConfirm(null);
    const result = await action.run(path, body, method);
    status.reload();
    documents.reload();
    return result;
  }
  const docPath = (doc, suffix) =>
    `/atlas/knowledge/documents/${doc.id}/${suffix}`;

  return (
    <>
      <Panel
        title="Estado da base"
        note="Base local e privada. O texto dos livros importados nunca sai deste computador."
      >
        <Resource state={status}>
          {({ data }) => {
            if (!data.enabled)
              return (
                <Notice>
                  O Atlas está desativado no servidor (NETATLAS_ATLAS_ENABLED).
                </Notice>
              );
            const k = data.knowledge;
            if (!k.available)
              return (
                <Notice error>
                  {`Base de conhecimento indisponível: ${k.error}`}
                </Notice>
              );
            return (
              <>
                <dl className="atlas-facts">
                  <div>
                    <dt>Documentos importados</dt>
                    <dd>{k.imported}</dd>
                  </div>
                  <div>
                    <dt>Conteúdos do NetAtlas</dt>
                    <dd>{k.builtin}</dd>
                  </div>
                  <div>
                    <dt>Pesquisáveis</dt>
                    <dd>{k.searchable}</dd>
                  </div>
                  <div>
                    <dt>Trechos ativos</dt>
                    <dd>{k.chunks.toLocaleString("pt-BR")}</dd>
                  </div>
                </dl>
                <Job
                  job={data.job}
                  busy={action.busy}
                  onCancel={() => run("/atlas/knowledge/job/cancel")}
                />
              </>
            );
          }}
        </Resource>
      </Panel>
      <Panel
        title="Documentos"
        note="Livros e PDFs são importados pela linha de comando: netatlas knowledge import ARQUIVO --process."
        action={
          <label className="atlas-toggle">
            <input
              type="checkbox"
              checked={showBuiltin}
              onChange={(e) => setShowBuiltin(e.target.checked)}
            />{" "}
            Mostrar conteúdos do NetAtlas
          </label>
        }
      >
        {action.error && <Notice error>{action.error}</Notice>}
        {confirm && (
          <Confirm
            {...confirm}
            busy={action.busy}
            onCancel={() => setConfirm(null)}
          />
        )}
        <Resource state={documents}>
          {({ data }) => {
            const rows = data.filter(
              (doc) => showBuiltin || doc.origin === "import",
            );
            return (
              <Table
                caption="Documentos da base de conhecimento"
                columns={[
                  [
                    "title",
                    "Documento",
                    (doc) => (
                      <>
                        <strong>{doc.title}</strong>
                        <br />
                        <span className="atlas-muted">
                          {[
                            origins[doc.origin],
                            doc.edition && `${doc.edition} edição`,
                            doc.category,
                          ]
                            .filter(Boolean)
                            .join(" · ")}
                        </span>
                      </>
                    ),
                  ],
                  ["status", "Estado", (doc) => <DocumentStatus doc={doc} />],
                  ["pages", "Extração", progress],
                  [
                    "chunks",
                    "Trechos",
                    (doc) => doc.chunk_count.toLocaleString("pt-BR"),
                  ],
                  [
                    "enabled",
                    "Nas respostas",
                    (doc) => (doc.enabled ? "Ativo" : "Desativado"),
                  ],
                  [
                    "actions",
                    "Ações",
                    (doc) => (
                      <div className="atlas-row-actions">
                        <button
                          className="small"
                          disabled={action.busy || jobRunning}
                          onClick={() =>
                            run(
                              docPath(doc, "enabled"),
                              { enabled: !doc.enabled },
                              "PUT",
                            )
                          }
                        >
                          {doc.enabled ? "Desativar" : "Ativar"}
                        </button>
                        {doc.origin === "import" && (
                          <>
                            {doc.kind === "pdf" &&
                              doc.pages_done < (doc.page_count ?? 0) && (
                                <button
                                  className="small"
                                  disabled={action.busy || jobRunning}
                                  onClick={() => run(docPath(doc, "process"))}
                                >
                                  Retomar extração
                                </button>
                              )}
                            <button
                              className="small"
                              disabled={action.busy || jobRunning}
                              onClick={() => run(docPath(doc, "reindex"))}
                            >
                              Reindexar
                            </button>
                            <button
                              className="small"
                              disabled={action.busy || jobRunning}
                              onClick={() =>
                                setConfirm({
                                  text: `Remover “${doc.title}” da base? A cópia privada e o índice serão apagados; o arquivo original não é alterado.`,
                                  action: "Remover",
                                  onConfirm: () =>
                                    run(docPath(doc, "remove"), {
                                      confirm: true,
                                    }),
                                })
                              }
                            >
                              Remover
                            </button>
                          </>
                        )}
                      </div>
                    ),
                  ],
                ]}
                rows={rows}
                empty="Nenhum livro importado. Use netatlas knowledge import na linha de comando."
              />
            );
          }}
        </Resource>
      </Panel>
      <Panel title="Manutenção do índice">
        <div className="atlas-row-actions">
          <button
            className="small"
            disabled={action.busy}
            onClick={() =>
              run("/atlas/knowledge/index/check", undefined, "GET")
            }
          >
            Verificar integridade
          </button>
          <button
            className="small"
            disabled={action.busy || jobRunning}
            onClick={() => run("/atlas/knowledge/sync")}
          >
            Atualizar conteúdos do NetAtlas
          </button>
          <button
            className="small"
            disabled={action.busy || jobRunning}
            onClick={() =>
              setConfirm({
                text: "Limpar o índice? Os trechos serão apagados; as páginas extraídas são mantidas e os livros podem ser reindexados sem novo OCR.",
                action: "Limpar índice",
                onConfirm: () =>
                  run("/atlas/knowledge/index/clear", { confirm: true }),
              })
            }
          >
            Limpar índice
          </button>
        </div>
        {action.value?.data && "ok" in action.value.data && (
          <p className="footnote" role="status">
            {action.value.data.ok
              ? `Índice íntegro: ${plural(action.value.data.chunks, "trecho", "trechos")}.`
              : "O índice apresentou inconsistências. Limpe e reindexe."}
          </p>
        )}
      </Panel>
    </>
  );
}
