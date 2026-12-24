import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import { date, number } from "./api.js";

export const ApiContext = createContext(null);
export function useApi() {
  return useContext(ApiContext);
}
/** Server scope (`/settings/server`), read once per session for the shell. */
export const ScopeContext = createContext({ loading: true });
export function useScope() {
  return useContext(ScopeContext);
}

/** Authorized networks from the server policy; there is no network selector. */
export function scopeText(scope) {
  const networks = scope.value?.data?.allowed_networks;
  if (!networks) return null;
  if (!networks.length) return "Nenhuma rede autorizada";
  return networks.length > 2
    ? `${networks.slice(0, 2).join(", ")} +${networks.length - 2}`
    : networks.join(", ");
}
export function useResource(path) {
  const api = useApi();
  const [state, setState] = useState({ loading: true });
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setState({ loading: true });
    api(path, { signal: controller.signal })
      .then((value) => {
        if (!controller.signal.aborted) setState({ value, loading: false });
      })
      .catch((error) => {
        if (!controller.signal.aborted)
          setState({ error: error.message, loading: false });
      });
    return () => controller.abort();
  }, [api, path, revision]);
  return { ...state, reload: useCallback(() => setRevision((n) => n + 1), []) };
}

export function useAction() {
  const api = useApi();
  const [state, setState] = useState({ busy: false });
  const pending = useRef(false);
  const run = async (path, body, method = "POST", timeout = 15000) => {
    if (pending.current) return;
    pending.current = true;
    setState({ busy: true });
    try {
      const value = await api(path, { method, body, timeout });
      setState({ busy: false, value });
      return value;
    } catch (error) {
      setState({ busy: false, error: error.message });
    } finally {
      pending.current = false;
    }
  };
  return {
    ...state,
    run,
    reset: () => {
      if (!pending.current) setState({ busy: false });
    },
    /* Client-side validation error shown in the same place as API errors. */
    fail: (message) => {
      if (!pending.current) setState({ busy: false, error: message });
    },
  };
}

/* Human labels for engine codes. The code stays visible next to the label. */
/** "1 registro" / "2 registros" with pt-BR number formatting. */
export function plural(count, singular, pluralForm) {
  return `${number(count)} ${count === 1 ? singular : pluralForm}`;
}
export const alertLabels = {
  icmp_no_reply: "ICMP sem resposta",
  latency: "Latência acima do limite",
  loss: "Perda acima do limite",
  utilization: "Utilização elevada da interface",
  service: "Serviço fora do estado esperado",
  certificate: "Certificado TLS inválido",
  expiry: "Certificado TLS perto da expiração",
  policy: "Política TLS não atendida",
  measurement: "Medição inconclusiva",
  association_changed: "Associação IP/MAC alterada",
};
export const eventLabels = {
  new_device: "Novo dispositivo observado",
  alert_opened: "Alerta aberto",
  alert_recovered: "Alerta recuperado",
  ip_mac_changed: "IP associado a outro MAC",
  mac_new_ip: "MAC com novo IP",
};
export const operationLabels = {
  connectivity: "Ping",
  trace: "Traceroute",
  protocol: "Protocolo",
  subnet: "Sub-rede",
  address: "Classificação IP",
  cidr: "CIDR",
  vlsm: "VLSM",
  packets: "Análise PCAP",
  monitor: "Ciclo do monitor",
  tls_audit: "Verificação TLS",
};
export function Labeled({ labels, code }) {
  if (code === null || code === undefined || code === "") return "—";
  return (
    <>
      {labels[code] || code}
      {labels[code] && <span className="code">{code}</span>}
    </>
  );
}

const statusTones = {
  ok: [
    "replied",
    "connected",
    "verified",
    "confirmed",
    "responded",
    "ok",
    "available",
    "up",
  ],
  attention: [
    "no_reply",
    "refused",
    "certificate_invalid",
    "handshake_error",
    "dns_error",
    "error",
    "unavailable",
    "down",
  ],
};
export const statusLabels = {
  replied: "Respondeu",
  no_reply: "Sem resposta",
  connected: "Conectado",
  verified: "Verificado",
  confirmed: "Confirmado",
  responded: "Respondeu",
  ok: "Sucesso",
  refused: "Recusado",
  certificate_invalid: "Certificado inválido",
  handshake_error: "Falha no handshake",
  dns_error: "Falha DNS",
  error: "Falha",
  timeout: "Sem resposta no prazo",
  inconclusive: "Inconclusivo",
  unavailable: "Indisponível",
  not_tested: "Não testado",
  skipped: "Ignorado",
  redirect: "Redirecionamento",
  measurement_error: "Erro de medição",
  up: "Ativa",
  down: "Inativa",
  unknown: "Desconhecido",
};
export function toneOf(status) {
  if (statusTones.ok.includes(status)) return "ok";
  if (statusTones.attention.includes(status)) return "attention";
  return "neutral";
}
/** Dot plus text: success, failure (rose) or inconclusive (hollow). */
export function Status({ value, tone, children }) {
  return (
    <span className={`status ${tone || toneOf(value)}`}>
      {children ?? statusLabels[value] ?? value ?? "—"}
    </span>
  );
}

export function Notice({ children, error = false, quiet = false }) {
  return (
    <div
      className={`notice ${error ? "notice-error" : ""} ${quiet ? "notice-quiet" : ""}`}
      role={error ? "alert" : "status"}
    >
      {children}
    </div>
  );
}
export function Loading({ children = "Carregando observações…" }) {
  return (
    <p className="empty" role="status">
      <span className="loading">{children}</span>
    </p>
  );
}
export function Resource({ state, children, quiet = false }) {
  if (state.loading) return <Loading />;
  if (state.error && quiet)
    return (
      <p className="empty">
        Sem dados para este painel. Consulte o erro no topo da página.
      </p>
    );
  if (state.error)
    return (
      <div>
        <Notice error>{state.error}</Notice>
        <button className="small" onClick={state.reload}>
          Tentar novamente
        </button>
      </div>
    );
  return children(state.value);
}
export function PageHeader({ title, subtitle, children }) {
  return (
    <div className="page-header">
      <div>
        <h1>{title}</h1>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {children && <div className="page-actions">{children}</div>}
    </div>
  );
}
export function Panel({ title, note, children, action, className = "" }) {
  return (
    <section className={`card ${className}`}>
      <div className="card-heading">
        <div>
          <h2>{title}</h2>
          {note && <p>{note}</p>}
        </div>
        {action && <div className="card-actions">{action}</div>}
      </div>
      {children}
    </section>
  );
}
export function Field({ label, children, ...props }) {
  const id = useId();
  return (
    <div className={`field ${props.type === "checkbox" ? "check" : ""}`}>
      <label htmlFor={id}>{label}</label>
      {children ? (
        <select id={id} {...props}>
          {children}
        </select>
      ) : (
        <input id={id} {...props} />
      )}
    </div>
  );
}
/**
 * Captions stay in the accessibility tree (they name the table) but are not
 * drawn: the surrounding card title already labels it visually. `bare` skips
 * the focusable scroll region for tables that are themselves visually hidden.
 */
export function Table({
  caption,
  columns,
  rows,
  empty = "Nenhuma observação disponível.",
  bare = false,
}) {
  const table = (
    <table>
      <caption>{caption}</caption>
      <thead>
        <tr>
          {columns.map(([key, label]) => (
            <th key={key} scope="col">
              {label}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.length ? (
          rows.map((row, i) => (
            <tr key={row.id ?? i}>
              {columns.map(([key, , render]) => (
                <td key={key}>{render ? render(row) : (row[key] ?? "—")}</td>
              ))}
            </tr>
          ))
        ) : (
          <tr>
            <td colSpan={columns.length} className="empty">
              {empty}
            </td>
          </tr>
        )}
      </tbody>
    </table>
  );
  if (bare) return table;
  return (
    <div
      className="table-scroll"
      role="region"
      aria-label={caption}
      tabIndex="0"
    >
      {table}
    </div>
  );
}
export function JsonDetails({
  data,
  title = "Dados e cabeçalhos retornados pelo motor",
}) {
  return (
    <details className="details">
      <summary>{title}</summary>
      <pre>{JSON.stringify(data, null, 2)}</pre>
    </details>
  );
}
export function ActionState({ state, children, idle = null }) {
  return (
    <div aria-live="polite" aria-busy={state.busy}>
      {state.busy && (
        <Notice>
          <span className="loading">
            Operação em andamento. Aguarde; não repita a solicitação.
          </span>
        </Notice>
      )}
      {state.error && <Notice error>{state.error}</Notice>}
      {state.value
        ? children?.(state.value.data)
        : !state.busy && !state.error && idle}
    </div>
  );
}
export function Pagination({ label, previous, next, onPrevious, onNext }) {
  return (
    <div className="pagination">
      <span>{label}</span>
      <div>
        <button className="small" disabled={!previous} onClick={onPrevious}>
          Anterior
        </button>
        <button className="small" disabled={!next} onClick={onNext}>
          Próxima
        </button>
      </div>
    </div>
  );
}
export function Collection({
  path,
  title,
  note,
  columns,
  select = (x) => x,
  filter = null,
  children = null,
}) {
  const [offset, setOffset] = useState(0);
  const state = useResource(`${path}?limit=20&offset=${offset}`);
  return (
    <Panel
      title={title}
      note={note}
      action={
        <button
          className="small"
          onClick={state.reload}
          disabled={state.loading}
        >
          Atualizar
        </button>
      }
    >
      {children}
      <Resource state={state}>
        {(page) => (
          <>
            <Table
              caption={title}
              columns={columns}
              rows={page.items
                .map((item) => ({
                  ...select(item.data),
                  id: item.id,
                  created_at: item.created_at,
                }))
                .filter(filter || (() => true))}
            />
            <Pagination
              label={`${plural(page.total, "registro", "registros")} na coleção · página ${offset / 20 + 1}`}
              previous={offset > 0}
              next={offset + 20 < page.total}
              onPrevious={() => setOffset(Math.max(0, offset - 20))}
              onNext={() => setOffset(offset + 20)}
            />
          </>
        )}
      </Resource>
    </Panel>
  );
}
export function Metric({ label, value, unit, detail, tone }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{number(value, unit)}</strong>
      {detail && <small className={tone ? `tone-${tone}` : ""}>{detail}</small>}
    </div>
  );
}

function useWidth() {
  const ref = useRef(null);
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const element = ref.current;
    if (!element) return;
    setWidth(element.clientWidth);
    const observer = new ResizeObserver(([entry]) =>
      setWidth(entry.contentRect.width),
    );
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return [ref, width];
}
function niceScale(max) {
  const raw = Math.max(max, 1) / 5;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step =
    [1, 2, 2.5, 5, 10].map((f) => f * power).find((s) => s >= raw) ||
    10 * power;
  return { step, top: Math.ceil(Math.max(max, 1) / step) * step };
}
function clock(value) {
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime())
    ? ""
    : parsed.toLocaleTimeString("pt-BR", {
        hour: "2-digit",
        minute: "2-digit",
      });
}
/**
 * Line chart in sample order: x is the retained sample index (not wall-clock
 * spacing); null values break the line instead of being interpolated.
 */
export function LineChart({ labels, series, unit = " ms", height = 240 }) {
  const [ref, width] = useWidth();
  const [hover, setHover] = useState(null);
  const pad = { left: 46, right: 14, top: 12, bottom: 30 };
  const values = series.flatMap((s) => s.values).filter(Number.isFinite);
  const { step, top } = niceScale(Math.max(...values, 0));
  const plotW = Math.max(1, width - pad.left - pad.right);
  const plotH = height - pad.top - pad.bottom;
  const count = labels.length;
  const x = (i) =>
    pad.left + (count > 1 ? (i * plotW) / (count - 1) : plotW / 2);
  const y = (v) => pad.top + plotH - (v / top) * plotH;
  const ticks = Array.from({ length: Math.round(top / step) + 1 }, (_, i) =>
    Number((i * step).toFixed(6)),
  );
  const labelEvery = Math.max(1, Math.ceil(count / Math.max(1, plotW / 70)));
  const segments = (vals) => {
    const parts = [];
    let current = [];
    vals.forEach((v, i) => {
      if (Number.isFinite(v)) current.push(`${x(i)},${y(v)}`);
      else if (current.length) {
        parts.push(current);
        current = [];
      }
    });
    if (current.length) parts.push(current);
    return parts;
  };
  function move(event) {
    const box = event.currentTarget.getBoundingClientRect();
    const position = event.clientX - box.left;
    const index =
      count > 1 ? Math.round(((position - pad.left) / plotW) * (count - 1)) : 0;
    setHover(Math.min(count - 1, Math.max(0, index)));
  }
  return (
    <div className="chart" ref={ref} aria-hidden="true">
      {width > 0 && (
        <svg
          width={width}
          height={height}
          onPointerMove={move}
          onPointerLeave={() => setHover(null)}
        >
          {ticks.map((t) => (
            <g key={t}>
              <line
                className={t === 0 ? "axis" : "grid"}
                x1={pad.left}
                x2={width - pad.right}
                y1={y(t)}
                y2={y(t)}
              />
              <text x={pad.left - 10} y={y(t) + 4} textAnchor="end">
                {number(t)}
                {unit.trim()}
              </text>
            </g>
          ))}
          {labels.map(
            (label, i) =>
              i % labelEvery === 0 && (
                <text key={i} x={x(i)} y={height - 8} textAnchor="middle">
                  {clock(label)}
                </text>
              ),
          )}
          {hover !== null && (
            <line
              className="guide"
              x1={x(hover)}
              x2={x(hover)}
              y1={pad.top}
              y2={pad.top + plotH}
            />
          )}
          {series.map((s, index) => (
            <g key={s.name}>
              {segments(s.values).map((points, i) =>
                points.length > 1 ? (
                  <polyline
                    key={i}
                    className={`series series-${index % 4}`}
                    points={points.join(" ")}
                  />
                ) : null,
              )}
              {s.values.map(
                (v, i) =>
                  Number.isFinite(v) && (
                    <circle
                      key={i}
                      className={`marker series-${index % 4}`}
                      cx={x(i)}
                      cy={y(v)}
                      r={hover === i ? 5 : 3.5}
                    />
                  ),
              )}
            </g>
          ))}
        </svg>
      )}
      {hover !== null && width > 0 && (
        <div
          className="tooltip"
          style={{
            left: Math.min(Math.max(0, x(hover) + 12), width - 160),
          }}
        >
          <span>{date(labels[hover])}</span>
          {series.map((s) => (
            <div key={s.name}>
              {s.name}: {number(s.values[hover], unit)}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
export function Trend({
  samples,
  field = "rtt_avg_ms",
  title = "Latência por amostra",
  unit = " ms",
  showTable = true,
}) {
  const rows = samples.flatMap((sample) =>
    sample.targets.flatMap((target) =>
      target.icmp
        ? [{ at: sample.at, host: target.host, value: target.icmp[field] }]
        : [],
    ),
  );
  const hosts = [...new Set(rows.map((row) => row.host))];
  const hasValues = rows.some((row) => typeof row.value === "number");
  const series = hosts.map((host) => ({
    name: host,
    values: samples.map((sample) => {
      const target = sample.targets.find((t) => t.host === host);
      const value = target?.icmp?.[field];
      return typeof value === "number" ? value : null;
    }),
  }));
  return (
    <>
      {hasValues ? (
        <>
          <LineChart
            labels={samples.map((sample) => sample.at)}
            series={series}
            unit={unit}
          />
          <div className="legend" aria-hidden="true">
            {hosts.map((host, i) => (
              <span key={host} className={`series-${i % 4}`}>
                <i />
                <span className="mono">{host}</span>
              </span>
            ))}
          </div>
        </>
      ) : (
        <div className="chart-empty">
          <p className="empty">Aguardando amostras de latência</p>
        </div>
      )}
      <div className={showTable ? "chart-table" : "sr-only"}>
        <Table
          caption={title}
          bare={!showTable}
          columns={[
            ["at", "Observação", (r) => date(r.at)],
            ["host", "Destino", (r) => <span className="mono">{r.host}</span>],
            ["value", "Valor", (r) => number(r.value, unit)],
          ]}
          rows={rows}
        />
      </div>
    </>
  );
}
export function ProtocolStats({ statistics }) {
  const rows = Object.entries(statistics?.protocols || {}).map(
    ([protocol, data]) => ({ protocol, ...data }),
  );
  const max = Math.max(1, ...rows.map((row) => row.packets));
  return (
    <>
      {rows.length > 0 && (
        <div className="protocol-bars" aria-hidden="true">
          {rows.map((row) => (
            <div key={row.protocol}>
              <span>{row.protocol}</span>
              <meter min="0" max={max} value={row.packets} />
              <span>{number(row.packets)}</span>
            </div>
          ))}
        </div>
      )}
      <Table
        caption="Pacotes por camada de protocolo"
        columns={[
          ["protocol", "Protocolo"],
          ["packets", "Pacotes", (r) => number(r.packets)],
          ["bytes", "Bytes", (r) => number(r.bytes)],
        ]}
        rows={rows}
        empty="Importe um PCAP para obter estatísticas reais."
      />
      <p className="footnote">
        Contagem por camada: um pacote pode aparecer em mais de um protocolo.
      </p>
    </>
  );
}
