import { useState } from "react";
import {
  ago,
  bitRate,
  csv,
  date,
  formValues,
  number,
  uncertainty,
} from "./api.js";
import {
  ActionState,
  Collection,
  Field,
  JsonDetails,
  Labeled,
  Metric,
  Notice,
  PageHeader,
  Panel,
  ProtocolStats,
  Resource,
  Status,
  Table,
  Trend,
  alertLabels,
  operationLabels,
  plural,
  scopeText,
  statusLabels,
  useAction,
  useResource,
  useScope,
} from "./components.jsx";
import { Interpretation } from "./interpretation.jsx";
import { ExplainWithAtlas } from "./atlas-explain.jsx";

const mono = (value) => <span className="mono">{value ?? "—"}</span>;

const availabilityColumns = [
  ["host", "Destino", (r) => mono(r.host)],
  ["method", "Método"],
  ["port", "Porta"],
  [
    "percent",
    "Amostras com resposta/sucesso",
    (r) => number(r.reply_sample_percent ?? r.success_percent, "%"),
  ],
  ["unknown_samples", "Inconclusivas"],
];
const interfaceColumns = [
  ["interface", "Interface", (r) => mono(r.interface)],
  ["state", "Estado", (r) => <Status value={r.state} />],
  ["rx_bits_per_second", "RX", (r) => number(r.rx_bits_per_second, " bit/s")],
  ["tx_bits_per_second", "TX", (r) => number(r.tx_bits_per_second, " bit/s")],
  [
    "utilization_percent",
    "Utilização",
    (r) => number(r.utilization_percent, "%"),
  ],
];
export const deviceColumns = [
  ["ips", "Endereço IP", (r) => (r.ips?.length ? mono(r.ips.join(", ")) : "—")],
  ["mac", "Endereço MAC", (r) => mono(r.mac)],
  ["interface", "Interface", (r) => mono(r.interface)],
  [
    "manufacturer",
    "Fabricante estimado",
    (r) => r.manufacturer || "Não identificado",
  ],
  ["last_seen", "Última observação", (r) => date(r.last_seen)],
];

function AlertList({ alerts }) {
  if (!alerts.length)
    return (
      <p className="empty">
        Nenhum alerta no último relatório. Isso não comprova ausência de
        problemas.
      </p>
    );
  return (
    <ul className="alert-list" aria-label="Alertas ativos recentes">
      {alerts.map((alert) => (
        <li key={`${alert.kind}:${alert.subject}`}>
          <strong>
            {alertLabels[alert.kind] || alert.kind}:{" "}
            <span className="mono">{alert.subject}</span>
          </strong>
          <small>
            <span title={date(alert.last_seen)}>{ago(alert.last_seen)}</span> ·{" "}
            <span className="mono">{alert.kind}</span>
          </small>
        </li>
      ))}
    </ul>
  );
}

export function Dashboard() {
  const overview = useResource("/overview");
  const monitor = useResource("/monitoring");
  const history = useResource("/diagnostics/history?limit=50&offset=0");
  const devices = useResource("/devices?limit=5&offset=0");
  const scope = scopeText(useScope());
  const data = monitor.value?.data;
  const first = data?.availability?.find((row) => row.method === "icmp_reply");
  const performance = data?.performance?.find(
    (row) => row.host === first?.host && row.mean_sample_rtt_ms !== undefined,
  );
  const lastSample = data?.history?.at(-1);
  const iface = data?.interfaces?.find(
    (row) =>
      typeof row.rx_bits_per_second === "number" &&
      typeof row.tx_bits_per_second === "number",
  );
  const [rate, rateUnit] = bitRate(
    iface && iface.rx_bits_per_second + iface.tx_bits_per_second,
  );
  const ping = history.value?.items.find(
    (item) => item.data.kind === "connectivity",
  );
  const jitter = ping?.data.result.delay_variation_ms;
  const busy = overview.loading || monitor.loading || history.loading;
  return (
    <>
      <PageHeader
        title="Painel"
        subtitle={
          monitor.loading
            ? "Carregando a última verificação…"
            : lastSample
              ? `Última verificação: ${date(lastSample.at)}`
              : "Nenhum ciclo de monitoramento registrado"
        }
      >
        {scope && <span className="chip">Escopo: {scope}</span>}
        <button
          disabled={busy || devices.loading}
          onClick={() => {
            overview.reload();
            monitor.reload();
            history.reload();
            devices.reload();
          }}
        >
          Atualizar<span className="sr-only"> visão geral</span>
        </button>
        <a className="button primary" href="#monitoring">
          Nova verificação
        </a>
      </PageHeader>
      {overview.error && <Notice error>{overview.error}</Notice>}
      {monitor.error && <Notice error>{monitor.error}</Notice>}
      <div className="metrics">
        <Metric
          label="Latência média"
          value={performance?.mean_sample_rtt_ms}
          unit=" ms"
          detail={
            first
              ? `RTT médio ICMP · ${first.host}`
              : "Aguardando amostras ICMP"
          }
        />
        <Metric
          label="Jitter"
          value={jitter}
          unit=" ms"
          detail={
            !ping
              ? "Nenhum ping no histórico recente"
              : typeof jitter === "number"
                ? `Último ping · ${ping.data.result.destination}`
                : "Indisponível: requer duas ou mais respostas no ping"
          }
        />
        <Metric
          label="Taxa observada"
          value={rate}
          unit={rateUnit}
          detail={
            iface
              ? `RX + TX · ${iface.interface} · todo o tráfego local`
              : "Configure interfaces no monitoramento"
          }
        />
        <Metric
          label="Perda de pacotes"
          value={performance?.packet_loss_percent}
          unit="%"
          detail={
            performance?.sent
              ? `${number(performance.received)} de ${number(performance.sent)} respostas ICMP`
              : "Aguardando amostras ICMP"
          }
        />
      </div>
      <div className="grid-main">
        <Panel
          title="Latência nas amostras retidas"
          note="RTT médio ICMP por ciclo de monitoramento, na ordem das amostras"
        >
          <Resource state={monitor} quiet>
            {({ data }) => (
              <Trend samples={data?.history || []} showTable={false} />
            )}
          </Resource>
        </Panel>
        <Panel
          title="Alertas abertos"
          note={
            overview.value
              ? plural(
                  overview.value.data.alerts,
                  "registro de alerta",
                  "registros de alerta",
                )
              : undefined
          }
          action={
            <a className="button small" href="#alerts">
              Ver todos
            </a>
          }
        >
          <Resource state={monitor} quiet>
            {({ data }) => (
              <AlertList alerts={(data?.alerts || []).slice(-5).reverse()} />
            )}
          </Resource>
        </Panel>
      </div>
      <Panel
        title="Dispositivos encontrados"
        note={
          overview.value
            ? `${plural(overview.value.data.devices, "observação", "observações")} de inventário e monitoramento`
            : undefined
        }
        action={
          <a className="button small" href="#devices">
            Ver todos
          </a>
        }
      >
        <Resource state={devices}>
          {(page) => (
            <Table
              caption="Dispositivos encontrados recentemente"
              columns={deviceColumns}
              rows={page.items.map((item) => ({ ...item.data, id: item.id }))}
              empty="Nenhum dispositivo observado. Atualize o inventário em Dispositivos."
            />
          )}
        </Resource>
      </Panel>
      <div className="grid-halves">
        <Panel
          title="Utilização das interfaces"
          note="Maior direção RX/TX sobre a capacidade nominal"
        >
          <Resource state={monitor} quiet>
            {({ data }) => (
              <Table
                caption="Medições das interfaces"
                columns={interfaceColumns}
                rows={data?.interfaces || []}
                empty="Configure interfaces e execute um ciclo para obter taxas."
              />
            )}
          </Resource>
        </Panel>
        <Panel
          title="Distribuição de protocolos"
          note="Último PCAP entre os 50 diagnósticos mais recentes"
        >
          <Resource state={history}>
            {(page) => (
              <ProtocolStats
                statistics={
                  page.items.find((item) => item.data.kind === "packets")?.data
                    .result.statistics
                }
              />
            )}
          </Resource>
        </Panel>
      </div>
      <Panel
        title="Disponibilidade por verificação"
        note="Percentual de amostras com resposta; não representa tempo ligado"
      >
        <Resource state={monitor} quiet>
          {({ data }) => (
            <Table
              caption="Disponibilidade nas amostras retidas"
              columns={availabilityColumns}
              rows={data?.availability || []}
            />
          )}
        </Resource>
      </Panel>
      <Panel title="Interfaces locais" note="Inspeção passiva do servidor">
        <Resource state={overview} quiet>
          {({ data }) => (
            <Table
              caption="Interfaces do servidor"
              columns={[
                ["name", "Nome", (r) => mono(r.name)],
                ["state", "Estado", (r) => <Status value={r.state} />],
                ["kind", "Tipo"],
                [
                  "ipv4",
                  "IPv4",
                  (r) =>
                    mono(
                      r.ipv4
                        ?.map((a) => `${a.address}/${a.prefix}`)
                        .join(", ") || "—",
                    ),
                ],
                [
                  "ipv6",
                  "IPv6",
                  (r) =>
                    mono(
                      r.ipv6
                        ?.map((a) => `${a.address}/${a.prefix}`)
                        .join(", ") || "—",
                    ),
                ],
              ]}
              rows={data.interfaces}
            />
          )}
        </Resource>
      </Panel>
      <Notice quiet>
        {uncertainty} Contagens de dispositivos são observações por origem, não
        ativos únicos. Percentuais excluem medições inconclusivas quando
        definido pelo motor.
      </Notice>
    </>
  );
}

export function Devices() {
  const action = useAction();
  const [revision, setRevision] = useState(0);
  const [query, setQuery] = useState("");
  const needle = query.trim().toLowerCase();
  return (
    <>
      <PageHeader
        title="Dispositivos"
        subtitle="Associações IP/MAC observadas no cache de vizinhos e nos ciclos do monitor."
      >
        <button
          className="primary"
          disabled={action.busy}
          onClick={async () => {
            if (await action.run("/devices/refresh")) setRevision((n) => n + 1);
          }}
        >
          Atualizar inventário passivo
        </button>
      </PageHeader>
      <ActionState state={action}>
        {(data) => (
          <Notice>
            Inventário atualizado: {number(data.devices.length)} observações.
            Novos nesta coleta: {number(data.new_devices.length)}.
          </Notice>
        )}
      </ActionState>
      <Collection
        key={revision}
        path="/devices"
        title="Dispositivos observados"
        note="Atualizar consulta o cache local do servidor; não inicia varredura."
        columns={[
          ...deviceColumns,
          ["first_seen", "Primeira observação", (r) => date(r.first_seen)],
        ]}
        filter={
          needle
            ? (row) =>
                [row.ips?.join(" "), row.mac, row.interface, row.manufacturer]
                  .join(" ")
                  .toLowerCase()
                  .includes(needle)
            : null
        }
      >
        <div className="toolbar">
          <div className="field filter">
            <label htmlFor="device-filter">
              Filtrar nesta página por IP, MAC, interface ou fabricante
            </label>
            <input
              id="device-filter"
              type="search"
              value={query}
              maxLength="64"
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
        </div>
      </Collection>
      <Notice quiet>
        Fabricante por OUI é uma estimativa. MAC local pode ser aleatório.
        Origens de inventário e monitoramento podem registrar o mesmo
        dispositivo; cache vazio não prova ausência. Um dispositivo novo não é
        uma ameaça confirmada.
      </Notice>
    </>
  );
}

export function Consent() {
  return (
    <Field
      label="Confirmo autorização para este destino, porta e tráfego."
      type="checkbox"
      name="authorized"
      required
    />
  );
}

/** Target shown in result titles and history, from the engine's own fields. */
export function targetOf(result) {
  if (!result || typeof result !== "object") return "—";
  return (
    result.destination ??
    result.host ??
    result.server ??
    result.url ??
    result.cidr ??
    result.network ??
    result.address ??
    result.input ??
    "—"
  );
}
/** One-line summary of a stored diagnostic result for the history table. */
export function summarize(kind, r) {
  if (!r || typeof r !== "object") return "—";
  if (kind === "connectivity")
    return `${number(r.rtt_avg_ms, " ms")} · perda ${number(r.packet_loss_percent, "%")}`;
  if (kind === "trace" && r.hops) return `${number(r.hops.length)} saltos`;
  if (kind === "vlsm" && r.allocations)
    return `${number(r.allocations.length)} alocações`;
  if (kind === "cidr")
    return `${number((r.subnets || r.collapsed || []).length)} redes`;
  if (kind === "packets" && r.statistics)
    return `${number(r.statistics.packets)} pacotes após filtros`;
  if (kind === "monitor")
    return `${number(r.samples_retained)} amostras retidas`;
  if (kind === "subnet") return `${number(r.host_count)} hosts`;
  const status = r.status ?? r.http?.status ?? r.tls?.status;
  if (status)
    return `${statusLabels[status] || status}${r.expires_in_days !== undefined ? ` · expira em ${number(r.expires_in_days)} dias` : ""}`;
  return "—";
}
export const historyColumns = [
  [
    "kind",
    "Operação",
    (r) => <Labeled labels={operationLabels} code={r.kind} />,
  ],
  ["created_at", "Concluído em", (r) => date(r.created_at)],
  ["target", "Destino", (r) => mono(targetOf(r.result))],
  ["summary", "Resultado", (r) => summarize(r.kind, r.result)],
  [
    "result",
    "Evidências",
    (r) => <JsonDetails data={r.result} title="Consultar resultado" />,
  ],
];

function StatusMetric({ status }) {
  return (
    <div className="metric">
      <span>Estado observado</span>
      <strong className="metric-status">
        <Status value={status} />
      </strong>
      {status && <small className="mono">{status}</small>}
    </div>
  );
}
export function DiagnosticResult({ data }) {
  const ping = data.sent !== undefined && data.received !== undefined;
  const status =
    data.status ??
    data.http?.status ??
    data.tls?.status ??
    data.tcp?.status ??
    (ping ? (data.received > 0 ? "replied" : "no_reply") : undefined);
  const elapsed = data.connect_ms ?? data.elapsed_ms ?? data.http?.elapsed_ms;
  const version = data.version ?? data.tls?.version;
  return (
    <>
      <div className="result-metrics">
        {ping ? (
          <>
            <Metric
              label="Latência mínima"
              value={data.rtt_min_ms}
              unit=" ms"
            />
            <Metric label="Latência média" value={data.rtt_avg_ms} unit=" ms" />
            <Metric
              label="Latência máxima"
              value={data.rtt_max_ms}
              unit=" ms"
            />
            <Metric
              label="Jitter"
              value={data.delay_variation_ms}
              unit=" ms"
              detail={
                typeof data.delay_variation_ms === "number"
                  ? undefined
                  : "Requer duas ou mais respostas"
              }
            />
            <Metric
              label="Perda de pacotes"
              value={data.packet_loss_percent}
              unit="%"
            />
            <Metric
              label="Respostas recebidas"
              value={`${number(data.received)} de ${number(data.sent)}`}
            />
          </>
        ) : (
          <>
            <StatusMetric status={status} />
            {data.hops ? (
              <Metric label="Saltos registrados" value={data.hops.length} />
            ) : (
              <Metric label="Tempo da verificação" value={elapsed} unit=" ms" />
            )}
            {data.http?.http_status !== undefined && (
              <Metric label="Código HTTP" value={data.http.http_status} />
            )}
            {version && <Metric label="Versão TLS" value={version} />}
            {data.expires_in_days !== undefined && (
              <Metric
                label="Dias até expirar"
                value={data.expires_in_days}
                tone={data.expires_in_days < 30 ? "attention" : undefined}
                detail={
                  data.expires_in_days < 30 ? "Menos de 30 dias" : undefined
                }
              />
            )}
          </>
        )}
      </div>
      {data.hops && (
        <Table
          caption="Saltos do traceroute"
          columns={[
            ["hop", "Salto"],
            [
              "probes",
              "Respostas",
              (r) =>
                r.probes.map((p, i) => (
                  <div key={i}>
                    <span className="mono">{p.address || "*"}</span> ·{" "}
                    {number(p.rtt_ms, " ms")} {p.annotation || ""}
                  </div>
                )),
            ],
          ]}
          rows={data.hops}
        />
      )}
      {data.queries && (
        <Table
          caption="Respostas DNS por tipo"
          columns={[
            ["type", "Tipo"],
            ["status", "Estado", (r) => <Status value={r.status} />],
            ["elapsed_ms", "Tempo", (r) => number(r.elapsed_ms, " ms")],
            [
              "records",
              "Registros",
              (r) =>
                r.records?.map((record, i) => (
                  <div key={i} className="mono">
                    {record.value}
                  </div>
                )) || "—",
            ],
          ]}
          rows={Object.entries(data.queries).map(([type, value]) => ({
            type,
            ...value,
          }))}
        />
      )}
      <Interpretation data={data} />
      <ExplainWithAtlas data={data} />
      <JsonDetails data={data} />
      <p className="footnote">
        {data.note || uncertainty} HTTP 200 na API indica que houve um resultado
        de diagnóstico, não que o destino está disponível.
      </p>
    </>
  );
}
/** Result card for the right-hand column of the diagnostic layouts. */
export function ResultPanel({ action, idle, target }) {
  return (
    <Panel
      title={
        action.value
          ? `Resultado de ${target || targetOf(action.value.data)}`
          : "Resultado"
      }
    >
      <ActionState state={action} idle={<p className="empty">{idle}</p>}>
        {(data) => <DiagnosticResult data={data} />}
      </ActionState>
    </Panel>
  );
}

const diagnosticKinds = {
  ping: "Ping (ICMP)",
  trace: "Traceroute UDP",
  dns: "DNS",
  tcp: "TCP",
  http: "HTTP",
  https: "HTTPS",
  tls: "TLS",
};
const diagnosticHints = {
  ping: "Envia um Echo ICMP ao destino. Ausência de resposta não prova indisponibilidade.",
  trace:
    "Requer as portas 33434 até 33434 + saltos autorizadas. Cada linha mostra um salto, com endereço e tempo de resposta.",
  dns: "Consulta o servidor DNS informado na porta autorizada.",
  tcp: "Testa a abertura de conexão TCP na porta informada.",
  http: "Usa o caminho /, sem seguir redirecionamentos.",
  https: "Usa o caminho /, sem seguir redirecionamentos.",
  tls: "Valida o certificado para o IP literal.",
};

const recordTypes = ["A", "AAAA", "CNAME", "MX", "TXT"];

/**
 * Diagnostic form and result, shared by the tool pages and by the real
 * experiments of the educational area: same fields, consent, endpoints,
 * timeouts and server-side authorization in both places.
 */
function DiagnosticPanels({ kinds }) {
  const [kind, setKind] = useState(kinds[0]);
  const [target, setTarget] = useState("");
  const action = useAction();
  async function submit(event) {
    event.preventDefault();
    const f = formValues(event);
    const body = { host: f.host.trim(), timeout: Number(f.timeout) };
    let path = "/diagnostics/connectivity";
    if (kind === "trace") {
      path = "/routing/trace";
      body.max_hops = Number(f.max_hops);
    } else if (kind !== "ping") {
      path = "/diagnostics/protocols";
      body.protocol = kind;
      body.port = Number(f.port);
      if (kind === "dns") {
        body.domain = f.domain.trim();
        const types = new FormData(event.currentTarget).getAll("record_types");
        if (!types.length) {
          action.fail("Selecione ao menos um tipo de registro DNS.");
          return;
        }
        if (types.length < recordTypes.length) body.record_types = types;
      }
    }
    setTarget(
      kind === "dns" ? `${f.domain.trim()} via ${body.host}` : body.host,
    );
    await action.run(path, body, "POST", kind === "trace" ? 65000 : 15000);
  }
  return (
    <div className="split">
      <Panel title="Executar um diagnóstico">
        {kinds.length > 1 && (
          <Field
            label="Tipo de diagnóstico"
            value={kind}
            disabled={action.busy}
            onChange={(e) => {
              setKind(e.target.value);
              action.reset();
            }}
          >
            {kinds.map((value) => (
              <option key={value} value={value}>
                {diagnosticKinds[value]}
              </option>
            ))}
          </Field>
        )}
        <form key={kind} onSubmit={submit}>
          <fieldset disabled={action.busy}>
            <legend>
              {kinds.length > 1
                ? "Destino e limites"
                : `${diagnosticKinds[kind]} · destino e limites`}
            </legend>
            <div className="form-grid">
              <Field
                label={
                  kind === "dns"
                    ? "IP do servidor DNS autorizado"
                    : "IP de destino autorizado"
                }
                name="host"
                placeholder="IP literal IPv4 ou IPv6"
                required
                maxLength="253"
              />
              {kind === "dns" && (
                <Field
                  label="Domínio da consulta DNS"
                  name="domain"
                  placeholder="Domínio a consultar"
                  maxLength="253"
                  required
                />
              )}
              {!["ping", "trace"].includes(kind) && (
                <Field
                  label="Porta autorizada"
                  type="number"
                  name="port"
                  min="1"
                  max="65535"
                  defaultValue={
                    ["tls", "https"].includes(kind)
                      ? 443
                      : kind === "dns"
                        ? 53
                        : 80
                  }
                  required
                />
              )}
              {kind === "trace" && (
                <Field
                  label="Máximo de saltos"
                  type="number"
                  name="max_hops"
                  min="1"
                  max="16"
                  defaultValue="8"
                  required
                />
              )}
              <Field
                label="Timeout (segundos)"
                type="number"
                name="timeout"
                min="0.5"
                max={kind === "trace" ? "3" : "5"}
                step="0.5"
                defaultValue={kind === "trace" ? 1 : 2}
                required
              />
            </div>
            {kind === "dns" && (
              <fieldset className="checks">
                <legend>Tipos de registro</legend>
                {recordTypes.map((type) => (
                  <Field
                    key={type}
                    label={type}
                    type="checkbox"
                    name="record_types"
                    value={type}
                    defaultChecked
                  />
                ))}
              </fieldset>
            )}
            <Consent />
            <button className="primary block" type="submit">
              Executar diagnóstico
            </button>
          </fieldset>
        </form>
        <p className="footnote">{diagnosticHints[kind]}</p>
      </Panel>
      <ResultPanel
        action={action}
        target={target}
        idle="Preencha os campos e execute o diagnóstico. O resultado aparece aqui e fica salvo no histórico."
      />
    </div>
  );
}

function DiagnosticRunner({ title, subtitle, kinds }) {
  return (
    <>
      <PageHeader title={title} subtitle={subtitle} />
      <DiagnosticPanels kinds={kinds} />
      <Collection
        path="/diagnostics/history"
        title="Histórico de diagnósticos"
        columns={historyColumns}
      />
    </>
  );
}

/** One diagnostic kind, without page header or history (real experiments). */
export function EmbeddedDiagnostic({ kind }) {
  return <DiagnosticPanels kinds={[kind]} />;
}
export function Connectivity() {
  return (
    <DiagnosticRunner
      title="Conectividade"
      subtitle="Testes explícitos, limitados e restritos ao escopo autorizado no servidor."
      kinds={Object.keys(diagnosticKinds)}
    />
  );
}
export function Latency() {
  return (
    <DiagnosticRunner
      title="Latência e perda"
      subtitle="Ping ICMP com latência mínima, média e máxima, jitter e perda."
      kinds={["ping"]}
    />
  );
}
export function Routes() {
  return (
    <DiagnosticRunner
      title="Rotas"
      subtitle="Traceroute UDP limitado em saltos até um destino autorizado."
      kinds={["trace"]}
    />
  );
}
export function Services() {
  return (
    <DiagnosticRunner
      title="Serviços e protocolos"
      subtitle="DNS, TCP, HTTP, HTTPS e TLS em portas autorizadas."
      kinds={["dns", "tcp", "http", "https", "tls"]}
    />
  );
}

const subnetSummary = [
  ["cidr", "Rede"],
  ["netmask", "Máscara"],
  ["broadcast", "Broadcast"],
  ["first_host", "Primeiro host"],
  ["last_host", "Último host"],
  ["total_addresses", "Total de endereços"],
  ["host_count", "Hosts utilizáveis"],
];

export function IPTools() {
  const [kind, setKind] = useState("subnet");
  const action = useAction();
  async function submit(event) {
    event.preventDefault();
    const f = formValues(event);
    let body;
    if (kind === "address") body = { address: f.network.trim() };
    else if (kind === "cidr")
      body = {
        networks: csv(f.networks),
        ...(f.prefix === "" ? {} : { [f.operation]: Number(f.prefix) }),
      };
    else if (kind === "vlsm")
      body = {
        network: f.network.trim(),
        requirements: csv(f.requirements),
        point_to_point: f.point_to_point === "on",
      };
    else body = { network: f.network.trim() };
    await action.run(`/addressing/${kind}`, body);
  }
  return (
    <>
      <PageHeader
        title="Sub-redes"
        subtitle="Planejamento IPv4 e IPv6 com os cálculos do motor Python. Nenhum tráfego de rede."
      />
      <div className="split">
        <Panel title="Calcular">
          <Field
            label="Operação IP"
            value={kind}
            disabled={action.busy}
            onChange={(e) => {
              setKind(e.target.value);
              action.reset();
            }}
          >
            {[
              ["subnet", "Calculadora de sub-rede"],
              ["address", "Classificar IPv4 / IPv6"],
              ["cidr", "CIDR: agregar e subdividir"],
              ["vlsm", "Planejamento VLSM"],
            ].map(([v, l]) => (
              <option key={v} value={v}>
                {l}
              </option>
            ))}
          </Field>
          <form key={kind} onSubmit={submit}>
            <fieldset disabled={action.busy}>
              <legend>Parâmetros de cálculo</legend>
              {kind === "cidr" ? (
                <>
                  <div className="field">
                    <label htmlFor="cidr-networks">
                      Redes CIDR (uma por linha ou separadas por vírgula)
                    </label>
                    <textarea
                      id="cidr-networks"
                      name="networks"
                      required
                      maxLength="17000"
                      rows="4"
                    />
                  </div>
                  <div className="form-grid">
                    <Field label="Operação opcional" name="operation">
                      <option value="new_prefix">Subdividir</option>
                      <option value="supernet_prefix">Super-rede</option>
                    </Field>
                    <Field
                      label="Prefixo opcional (vazio para agregar)"
                      type="number"
                      name="prefix"
                      min="0"
                      max="128"
                    />
                  </div>
                </>
              ) : (
                <Field
                  label={
                    kind === "address"
                      ? "Endereço IPv4 ou IPv6"
                      : "Rede com prefixo IPv4 ou IPv6"
                  }
                  name="network"
                  required
                  maxLength="64"
                  placeholder={
                    kind === "address"
                      ? "Endereço IP literal"
                      : "Endereço/prefixo, ex.: /24"
                  }
                />
              )}
              {kind === "vlsm" && (
                <>
                  <Field
                    label="Demandas de hosts separadas por vírgula"
                    name="requirements"
                    required
                    maxLength="4000"
                  />
                  <Field
                    label="Permitir /31 e /32 para ponto a ponto IPv4"
                    type="checkbox"
                    name="point_to_point"
                  />
                </>
              )}
              <button className="primary block" type="submit">
                Calcular
              </button>
            </fieldset>
          </form>
          <p className="footnote">
            A máscara pode ser informada como prefixo (/24). O cálculo usa o
            motor do servidor e fica salvo no histórico.
          </p>
        </Panel>
        <Panel title="Resultado do cálculo">
          <ActionState
            state={action}
            idle={
              <p className="empty">
                Informe os parâmetros e clique em Calcular.
              </p>
            }
          >
            {(data) => (
              <>
                {data.netmask && (
                  <dl className="key-values">
                    {subnetSummary.map(([key, label]) => (
                      <div key={key}>
                        <dt>{label}</dt>
                        <dd>
                          {key === "broadcast" && !data.broadcast
                            ? "Não se aplica"
                            : number(data[key])}
                        </dd>
                      </div>
                    ))}
                  </dl>
                )}
                {data.netmask && <h3>Todas as propriedades</h3>}
                <Table
                  caption="Propriedades do cálculo"
                  columns={[
                    ["key", "Propriedade"],
                    ["value", "Valor", (r) => mono(r.value)],
                  ]}
                  rows={Object.entries(data)
                    .filter(([, v]) => typeof v !== "object" || v === null)
                    .map(([key, value]) => ({
                      key,
                      value:
                        typeof value === "boolean"
                          ? value
                            ? "Sim"
                            : "Não"
                          : value,
                    }))}
                />
                {data.allocations && (
                  <Table
                    caption="Alocações VLSM"
                    columns={[
                      ["request_index", "Demanda (índice)"],
                      ["requested_hosts", "Hosts solicitados"],
                      ["cidr", "Rede alocada", (r) => mono(r.cidr)],
                      [
                        "first_host",
                        "Primeiro host",
                        (r) => mono(r.first_host),
                      ],
                      ["last_host", "Último host", (r) => mono(r.last_host)],
                    ]}
                    rows={data.allocations}
                  />
                )}
                {(data.collapsed || data.subnets) && (
                  <Table
                    caption="Redes CIDR resultantes"
                    columns={[["cidr", "Rede", (r) => mono(r.cidr)]]}
                    rows={(data.subnets || data.collapsed).map((cidr) => ({
                      cidr,
                    }))}
                  />
                )}
                <JsonDetails data={data} />
                <p className="footnote">
                  Inteiros grandes são preservados como texto decimal exato.
                  Contagem de hosts segue a política do motor; não valida um
                  projeto SLAAC ou a atribuição real de endereços.
                </p>
              </>
            )}
          </ActionState>
        </Panel>
      </div>
    </>
  );
}
