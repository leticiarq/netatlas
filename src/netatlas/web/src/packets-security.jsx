import { useState } from "react";
import { date, formValues, number, uncertainty } from "./api.js";
import {
  ActionState,
  Field,
  JsonDetails,
  Metric,
  Notice,
  PageHeader,
  Pagination,
  Panel,
  ProtocolStats,
  Resource,
  Labeled,
  Status,
  Table,
  alertLabels,
  useAction,
  useResource,
} from "./components.jsx";
import { Consent, DiagnosticResult, targetOf } from "./pages.jsx";

export async function encodePcap(file) {
  if (!file || file.size < 24 || file.size > 1125000)
    throw new Error("Escolha um PCAP clássico entre 24 e 1.125.000 bytes.");
  const bytes = new Uint8Array(await file.arrayBuffer());
  let binary = "";
  for (let i = 0; i < bytes.length; i += 8192)
    binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return btoa(binary);
}

function PacketResult({ data }) {
  const [page, setPage] = useState(0);
  return (
    <>
      <div className="metrics">
        <Metric
          label="Pacotes examinados"
          value={data.examined}
          detail={
            data.limited
              ? "Leitura limitada pela contagem"
              : "Fim do arquivo alcançado"
          }
        />
        <Metric label="Pacotes após filtros" value={data.statistics.packets} />
        <Metric label="Bytes originais" value={data.statistics.bytes} />
        <Metric
          label="Cabeçalhos malformados"
          value={data.statistics.malformed}
        />
      </div>
      <Panel title="Pacotes retornados pelo motor">
        <Table
          caption="Cabeçalhos dos pacotes analisados"
          columns={[
            ["timestamp", "Timestamp", (r) => date(r.timestamp * 1000)],
            [
              "source_ip",
              "Origem",
              (r) => (
                <span className="mono">
                  {`${r.source_ip || r.source_mac || "—"}${r.source_port === undefined ? "" : ` : ${r.source_port}`}`}
                </span>
              ),
            ],
            [
              "destination_ip",
              "Destino",
              (r) => (
                <span className="mono">
                  {`${r.destination_ip || r.destination_mac || "—"}${r.destination_port === undefined ? "" : ` : ${r.destination_port}`}`}
                </span>
              ),
            ],
            ["protocols", "Camadas", (r) => r.protocols.join(" / ")],
            ["size", "Bytes"],
            [
              "flags",
              "Flags",
              (r) =>
                [
                  r.malformed && "Malformado",
                  r.truncated && "Truncado",
                  ...(r.tcp_flags || []),
                ]
                  .filter(Boolean)
                  .join(", ") || "—",
            ],
            [
              "headers",
              "Cabeçalhos",
              (r) => (
                <JsonDetails data={r.headers} title="Inspecionar cabeçalhos" />
              ),
            ],
          ]}
          rows={data.packets.slice(page * 25, page * 25 + 25)}
        />
        <Pagination
          label={`Pacotes ${data.packets.length ? page * 25 + 1 : 0}–${Math.min(data.packets.length, page * 25 + 25)} de ${data.packets.length}`}
          previous={page > 0}
          next={(page + 1) * 25 < data.packets.length}
          onPrevious={() => setPage((n) => n - 1)}
          onNext={() => setPage((n) => n + 1)}
        />
      </Panel>
      <Panel title="Estatísticas por protocolo">
        <ProtocolStats statistics={data.statistics} />
      </Panel>
      <Notice quiet>
        O arquivo bruto e o payload não são persistidos. Apenas cabeçalhos e
        estatísticas selecionados entram no histórico. Filtros valem para o
        prefixo examinado; taxa do PCAP não é throughput útil.
      </Notice>
    </>
  );
}

export function PacketAnalysis() {
  const action = useAction();
  const [fileError, setFileError] = useState("");
  const [reading, setReading] = useState(false);
  async function submit(event) {
    event.preventDefault();
    setFileError("");
    const form = event.currentTarget;
    const f = formValues(event);
    setReading(true);
    try {
      const pcap_base64 = await encodePcap(form.elements.pcap.files[0]);
      await action.run("/packets/analyze", {
        pcap_base64,
        count: Number(f.count),
        ...(f.protocol ? { protocol: f.protocol } : {}),
        ...(f.host.trim() ? { host: f.host.trim() } : {}),
        ...(f.port === "" ? {} : { port: Number(f.port) }),
      });
    } catch (error) {
      setFileError(error.message);
    } finally {
      setReading(false);
    }
  }
  return (
    <>
      <PageHeader
        title="Análise de pacotes"
        subtitle="Importação limitada de PCAP Ethernet clássico fornecido pelo operador."
      />
      <div className="split">
        <Panel title="Importar e filtrar PCAP">
          <form onSubmit={submit}>
            <fieldset disabled={action.busy || reading}>
              <legend className="sr-only">Arquivo e filtros de análise</legend>
              <Field
                label="Arquivo PCAP (até 1.125.000 bytes)"
                type="file"
                name="pcap"
                accept=".pcap,application/vnd.tcpdump.pcap"
                required
              />
              <div className="form-grid">
                <Field
                  label="Máximo de pacotes examinados"
                  type="number"
                  name="count"
                  min="1"
                  max="1000"
                  defaultValue="100"
                  required
                />
                <Field label="Protocolo" name="protocol">
                  <option value="">Todos</option>
                  {[
                    "Ethernet",
                    "ARP",
                    "IPv4",
                    "IPv6",
                    "ICMP",
                    "TCP",
                    "UDP",
                    "DNS",
                  ].map((p) => (
                    <option key={p}>{p}</option>
                  ))}
                </Field>
                <Field
                  label="Filtro de IP literal (opcional)"
                  name="host"
                  maxLength="64"
                />
                <Field
                  label="Filtro de porta (opcional)"
                  name="port"
                  type="number"
                  min="0"
                  max="65535"
                />
              </div>
              <button className="primary block" type="submit">
                Analisar arquivo
              </button>
            </fieldset>
          </form>
          {reading && !action.busy && (
            <Notice>Lendo arquivo selecionado…</Notice>
          )}
          {fileError && <Notice error>{fileError}</Notice>}
        </Panel>
        <Panel title="Captura ao vivo">
          <p>
            <Status tone="neutral">
              Captura não disponível pela API desta etapa.
            </Status>
          </p>
          <p className="footnote">
            A CLI possui um helper restrito de captura de SYN IPv4 sem payload (
            <span className="mono">netatlas packets capture</span>). A interface
            web não solicita privilégios nem executa comandos de captura. Gere o
            PCAP pela CLI ou outra ferramenta autorizada e importe-o ao lado.
          </p>
        </Panel>
      </div>
      <ActionState state={action}>
        {(data) => (
          <PacketResult key={JSON.stringify(data.statistics)} data={data} />
        )}
      </ActionState>
    </>
  );
}

export function Security() {
  const audit = useResource("/security/audit");
  const action = useAction();
  const [target, setTarget] = useState("");
  async function tls(event) {
    event.preventDefault();
    const f = formValues(event);
    setTarget(`${f.host.trim()}:${Number(f.port)}`);
    await action.run(`/security/tls?port=${Number(f.port)}`, {
      host: f.host.trim(),
      timeout: Number(f.timeout),
    });
  }
  return (
    <>
      <PageHeader
        title="Segurança"
        subtitle="Certificados TLS, hipóteses do motor e condições das verificações cadastradas."
      />
      <Notice>
        Auditoria básica não é IDS, IPS ou análise completa de segurança. Novo
        dispositivo ou mudança de associação não confirma ataque. Alertas e
        eventos ficam em <a href="#alerts">Alertas</a>. {uncertainty}
      </Notice>
      <div className="split">
        <Panel title="Verificar certificado TLS">
          <form onSubmit={tls}>
            <fieldset disabled={action.busy}>
              <legend className="sr-only">Validação TLS sob demanda</legend>
              <div className="form-grid">
                <Field
                  label="IP autorizado para TLS"
                  name="host"
                  required
                  maxLength="253"
                />
                <Field
                  label="Porta TLS autorizada"
                  name="port"
                  type="number"
                  min="1"
                  max="65535"
                  defaultValue="443"
                  required
                />
                <Field
                  label="Timeout TLS (segundos)"
                  name="timeout"
                  type="number"
                  min="0.5"
                  max="5"
                  step="0.5"
                  defaultValue="2"
                  required
                />
              </div>
              <Consent />
              <button className="primary block" type="submit">
                Verificar TLS
              </button>
            </fieldset>
          </form>
          <p className="footnote">
            Valida cadeia, datas e identidade do IP literal. Certificados
            válidos apenas para um nome DNS podem falhar corretamente.
          </p>
        </Panel>
        <Panel
          title={
            action.value
              ? `Resultado de ${target || targetOf(action.value.data)}`
              : "Resultado"
          }
        >
          <ActionState
            state={action}
            idle={
              <p className="empty">
                Informe um host autorizado e clique em Verificar TLS.
              </p>
            }
          >
            {(data) => (
              <>
                <Table
                  caption="Validação do certificado TLS"
                  columns={[
                    ["status", "Estado", (r) => <Status value={r.status} />],
                    ["version", "Versão TLS"],
                    ["not_after", "Validade até", (r) => date(r.not_after)],
                    [
                      "expires_in_days",
                      "Dias restantes",
                      (r) => number(r.expires_in_days),
                    ],
                    [
                      "chain",
                      "Cadeia verificada",
                      (r) =>
                        r.chain_verified === true
                          ? "Sim"
                          : "Sem evidência válida",
                    ],
                  ]}
                  rows={[data]}
                />
                <h3>Evidência do motor</h3>
                <DiagnosticResult data={data} />
              </>
            )}
          </ActionState>
        </Panel>
      </div>
      <Panel
        title="Hipóteses e limitações do motor"
        action={
          <button
            className="small"
            onClick={audit.reload}
            disabled={audit.loading}
          >
            Atualizar auditoria
          </button>
        }
      >
        <Resource state={audit}>
          {({ data }) =>
            data ? (
              <>
                <Table
                  caption="Hipóteses, não conclusões de ataque"
                  columns={[
                    [
                      "condition",
                      "Condição",
                      (r) => (
                        <Labeled labels={alertLabels} code={r.condition} />
                      ),
                    ],
                    [
                      "subject",
                      "Recurso",
                      (r) => <span className="mono">{r.subject ?? "—"}</span>,
                    ],
                    ["hypothesis", "Hipótese"],
                  ]}
                  rows={data.possible_problems}
                />
                <h3>Limitações</h3>
                <ul className="limitations">
                  {data.limitations.map((note, i) => (
                    <li key={i}>{note}</li>
                  ))}
                </ul>
              </>
            ) : (
              <p className="empty">
                Execute um ciclo configurado para gerar o relatório de
                políticas.
              </p>
            )
          }
        </Resource>
      </Panel>
    </>
  );
}
