import { useState } from "react";
import { csv, date, formValues, number, uncertainty } from "./api.js";
import {
  ActionState,
  Collection,
  Field,
  JsonDetails,
  Notice,
  PageHeader,
  Panel,
  Resource,
  Status,
  Table,
  Trend,
  useAction,
  useResource,
} from "./components.jsx";
import { Consent } from "./pages.jsx";

const thresholdFields = [
  ["latency_ms", "Limite de RTT (ms)", 100, 0.1, 60000],
  ["loss_percent", "Limite de perda (%)", 20, 0, 100],
  ["utilization_percent", "Limite de utilização (%)", 80, 0, 100],
  ["tls_expiry_days", "Alerta de expiração TLS (dias)", 30, 0, 365],
  ["latency_factor", "Fator da baseline de RTT", 2, 1.1, 100],
  ["consecutive", "Amostras consecutivas para confirmação", 2, 1, 10],
];

function MonitorEditor({ initial, onSaved }) {
  const action = useAction();
  const [targets, setTargets] = useState([
    { host: "", icmp: true, services: [] },
  ]);
  const [inputError, setInputError] = useState("");
  const patch = (index, values) =>
    setTargets((rows) =>
      rows.map((row, i) => (i === index ? { ...row, ...values } : row)),
    );
  const patchService = (index, serviceIndex, values) =>
    patch(index, {
      services: targets[index].services.map((s, i) =>
        i === serviceIndex ? { ...s, ...values } : s,
      ),
    });
  const serviceCount = targets.reduce(
    (n, target) => n + target.services.length,
    0,
  );
  async function save(event) {
    event.preventDefault();
    setInputError("");
    const f = formValues(event);
    const configured = targets
      .filter((target) => target.host.trim())
      .map((target) => ({
        ...target,
        host: target.host.trim(),
        services: target.services.map((service) => ({
          ...service,
          port: Number(service.port),
        })),
      }));
    const interfaces = csv(f.interfaces);
    if (targets.some((t) => !t.host.trim() && t.services.length)) {
      setInputError("Preencha o IP do destino que contém serviços.");
      return;
    }
    if (!configured.length && !interfaces.length) {
      setInputError("Configure pelo menos um destino ou uma interface.");
      return;
    }
    const config = {
      targets: configured,
      interfaces,
      neighbors: f.neighbors === "on",
      wireless: f.wireless === "on",
      interval_seconds: 5,
      timeout_seconds: Number(f.timeout_seconds),
      retention_days: Number(f.retention_days),
      max_samples: Number(f.max_samples),
      thresholds: Object.fromEntries(
        thresholdFields.map(([key]) => [key, Number(f[key])]),
      ),
    };
    config.thresholds.require_tls = f.require_tls === "on";
    if (await action.run("/settings/monitor", { config }, "PUT")) onSaved();
  }
  if (initial)
    return (
      <>
        <Notice>
          Configuração persistida. O motor requer outro diretório de estado para
          alterar uma configuração existente, preservando escopos e baselines.
        </Notice>
        <JsonDetails
          data={initial}
          title="Consultar configuração de verificações e políticas"
        />
      </>
    );
  return (
    <form onSubmit={save}>
      <fieldset disabled={action.busy}>
        <legend>Destinos autorizados · até 4 IPs e 4 serviços no total</legend>
        {targets.map((target, index) => (
          <div className="target-editor" key={index}>
            <div className="form-grid">
              <Field
                label={`IP do destino ${index + 1}`}
                value={target.host}
                maxLength="253"
                onChange={(e) => patch(index, { host: e.target.value })}
              />
              <Field
                label={`ICMP do destino ${index + 1}`}
                type="checkbox"
                checked={target.icmp}
                onChange={(e) => patch(index, { icmp: e.target.checked })}
              />
            </div>
            {target.services.map((service, serviceIndex) => (
              <div className="service-editor" key={serviceIndex}>
                <div className="form-grid">
                  <Field
                    label={`Protocolo ${index + 1}.${serviceIndex + 1}`}
                    value={service.protocol}
                    onChange={(e) =>
                      patchService(index, serviceIndex, {
                        protocol: e.target.value,
                        expected: "available",
                      })
                    }
                  >
                    <option value="tcp">TCP</option>
                    <option value="tls">TLS</option>
                    <option value="udp_dns">UDP DNS</option>
                  </Field>
                  <Field
                    label={`Porta ${index + 1}.${serviceIndex + 1}`}
                    type="number"
                    min="1"
                    max="65535"
                    required
                    value={service.port}
                    onChange={(e) =>
                      patchService(index, serviceIndex, {
                        port: e.target.value,
                      })
                    }
                  />
                  <Field
                    label={`Política ${index + 1}.${serviceIndex + 1}`}
                    value={service.expected}
                    onChange={(e) =>
                      patchService(index, serviceIndex, {
                        expected: e.target.value,
                      })
                    }
                  >
                    <option value="available">Esperar disponibilidade</option>
                    {service.protocol === "tcp" && (
                      <option value="closed">
                        Esperar recusa TCP (fechado)
                      </option>
                    )}
                  </Field>
                  <Field
                    label={`TLS mínimo ${index + 1}.${serviceIndex + 1}`}
                    value={service.min_tls_version}
                    onChange={(e) =>
                      patchService(index, serviceIndex, {
                        min_tls_version: e.target.value,
                      })
                    }
                  >
                    <option value="TLSv1.2">TLSv1.2</option>
                    <option value="TLSv1.3">TLSv1.3</option>
                  </Field>
                </div>
                <button
                  type="button"
                  className="small ghost"
                  onClick={() =>
                    patch(index, {
                      services: target.services.filter(
                        (_, i) => i !== serviceIndex,
                      ),
                    })
                  }
                >
                  Remover serviço {index + 1}.{serviceIndex + 1}
                </button>
              </div>
            ))}
            <div className="toolbar">
              <button
                type="button"
                className="small"
                disabled={serviceCount >= 4}
                onClick={() =>
                  patch(index, {
                    services: [
                      ...target.services,
                      {
                        protocol: "tcp",
                        port: 443,
                        expected: "available",
                        min_tls_version: "TLSv1.2",
                      },
                    ],
                  })
                }
              >
                Adicionar serviço ao destino {index + 1}
              </button>
              <button
                type="button"
                className="small ghost"
                onClick={() =>
                  setTargets((rows) => rows.filter((_, i) => i !== index))
                }
              >
                Remover destino {index + 1}
              </button>
            </div>
          </div>
        ))}
        <button
          type="button"
          className="small"
          disabled={targets.length >= 4}
          onClick={() =>
            setTargets((rows) => [
              ...rows,
              { host: "", icmp: true, services: [] },
            ])
          }
        >
          Adicionar destino
        </button>
        <div className="form-grid" style={{ marginTop: 20 }}>
          <Field
            label="Interfaces locais (até 2, separadas por vírgula)"
            name="interfaces"
            maxLength="31"
          />
          <Field
            label="Timeout por serviço (segundos)"
            name="timeout_seconds"
            type="number"
            min="0.2"
            max="2"
            step="0.1"
            defaultValue="2"
            required
          />
          <Field
            label="Retenção do monitor (dias)"
            name="retention_days"
            type="number"
            min="1"
            max="90"
            defaultValue="7"
            required
          />
          <Field
            label="Máximo de amostras retidas"
            name="max_samples"
            type="number"
            min="1"
            max="100"
            defaultValue="100"
            required
          />
        </div>
        <div className="checks">
          <Field
            label="Consultar vizinhos nas interfaces selecionadas"
            type="checkbox"
            name="neighbors"
          />
          <Field
            label="Consultar estado Wi-Fi sem scan"
            type="checkbox"
            name="wireless"
          />
        </div>
        <h3>Políticas de alerta</h3>
        <p className="footnote">
          Os limites abaixo definem quando um alerta é aberto. Alertas aparecem
          no Painel e em Alertas após um ciclo.
        </p>
        <div className="form-grid">
          {thresholdFields.map(([key, label, value, min, max]) => (
            <Field
              key={key}
              label={label}
              name={key}
              type="number"
              min={min}
              max={max}
              step={key === "consecutive" ? 1 : "any"}
              defaultValue={value}
              required
            />
          ))}
        </div>
        <Field
          label="Exigir evidência TLS para os serviços cadastrados"
          type="checkbox"
          name="require_tls"
        />
        <p className="footnote">
          Intervalo mínimo fixo de 5 s após o ciclo. Salvar não inicia coleta.
          Cadastre somente IPs e portas já autorizados no ambiente do servidor.
        </p>
        <button type="submit" className="primary">
          Salvar configuração inicial
        </button>
      </fieldset>
      {inputError && <Notice error>{inputError}</Notice>}
      <ActionState state={action} />
    </form>
  );
}

export function Monitoring() {
  const [revision, setRevision] = useState(0);
  const config = useResource("/settings/monitor");
  const report = useResource("/monitoring");
  const action = useAction();
  return (
    <>
      <PageHeader
        title="Monitoramento"
        subtitle="Ciclos sob demanda, sem coleta automática ou tarefas em segundo plano."
      />
      <div className="split">
        <Panel
          title="Nova verificação"
          note="Executa um ciclo com a configuração salva"
        >
          <form
            onSubmit={async (event) => {
              event.preventDefault();
              if (
                await action.run("/monitoring/run", undefined, "POST", 150000)
              ) {
                report.reload();
                setRevision((value) => value + 1);
              }
            }}
          >
            <fieldset disabled={action.busy || !config.value?.data}>
              <legend className="sr-only">
                Executar um ciclo com a configuração persistida
              </legend>
              <Consent />
              <button type="submit" className="primary block">
                Executar ciclo de monitoramento
              </button>
            </fieldset>
          </form>
          <ActionState state={action}>
            {(data) => (
              <Notice>
                Ciclo concluído. {number(data.samples_retained)} amostras
                retidas.
              </Notice>
            )}
          </ActionState>
          {!config.loading && !config.value?.data && (
            <p className="footnote">
              Salve uma configuração em Verificações e políticas antes do
              primeiro ciclo.
            </p>
          )}
        </Panel>
        <Panel
          title="Disponibilidade observada"
          action={
            <button
              className="small"
              disabled={report.loading}
              onClick={report.reload}
            >
              Atualizar relatório
            </button>
          }
        >
          <Resource state={report}>
            {({ data }) => (
              <>
                <Table
                  caption="Disponibilidade dos destinos e serviços"
                  columns={[
                    [
                      "host",
                      "Destino",
                      (r) => <span className="mono">{r.host}</span>,
                    ],
                    ["method", "Método"],
                    ["port", "Porta"],
                    [
                      "success",
                      "Resposta / sucesso",
                      (r) =>
                        number(
                          r.reply_sample_percent ?? r.success_percent,
                          "%",
                        ),
                    ],
                    [
                      "samples",
                      "Amostras conclusivas",
                      (r) =>
                        r.samples ??
                        (r.successful_samples || 0) + (r.failed_samples || 0),
                    ],
                    ["unknown_samples", "Inconclusivas"],
                  ]}
                  rows={data?.availability || []}
                />
                <p className="footnote">
                  {uncertainty} Sucesso de serviços usa apenas amostras
                  conclusivas, não tempo de disponibilidade.
                </p>
              </>
            )}
          </Resource>
        </Panel>
      </div>
      <Panel
        title="Histórico de latência"
        note="RTT médio ICMP por amostra retida"
      >
        <Resource state={report}>
          {({ data }) => <Trend samples={data?.history || []} />}
        </Resource>
      </Panel>
      <Panel
        title="Verificações e políticas"
        note="Destinos, serviços, interfaces, retenção e limites de alerta"
      >
        <Resource state={config}>
          {({ data }) => (
            <MonitorEditor
              key={JSON.stringify(data)}
              initial={data}
              onSaved={config.reload}
            />
          )}
        </Resource>
      </Panel>
      <Collection
        key={revision}
        path="/metrics"
        title="Histórico de métricas persistidas"
        columns={[
          ["at", "Observação", (r) => date(r.at)],
          [
            "targets",
            "Destinos",
            (r) => (
              <span className="mono">
                {r.targets?.map((t) => t.host).join(", ") || "—"}
              </span>
            ),
          ],
          [
            "interfaces",
            "Interfaces",
            (r) => r.interfaces?.map((i) => i.interface).join(", ") || "—",
          ],
          [
            "sample",
            "Dados",
            (r) => <JsonDetails data={r} title="Consultar amostra" />,
          ],
        ]}
      />
      <Panel title="Limitações do último relatório">
        <Resource state={report}>
          {({ data }) =>
            data ? (
              <ul className="limitations">
                {data.limitations.map((text, i) => (
                  <li key={i}>{text}</li>
                ))}
              </ul>
            ) : (
              <p className="empty">Nenhum ciclo confirmado.</p>
            )
          }
        </Resource>
      </Panel>
    </>
  );
}

export function Settings() {
  const server = useResource("/settings/server");
  const monitor = useResource("/settings/monitor");
  return (
    <>
      <PageHeader
        title="Configurações"
        subtitle="Escopo efetivo e limites definidos pelo operador do servidor."
      />
      <Notice>
        Redes, portas, retenção do banco e acesso remoto são somente leitura na
        interface. Altere variáveis NETATLAS_ no servidor e reinicie. O frontend
        não amplia autorizações.
      </Notice>
      <Panel title="Redes e portas autorizadas">
        <Resource state={server}>
          {({ data }) => (
            <>
              <Table
                caption="Redes autorizadas para sondas ativas"
                columns={[
                  [
                    "network",
                    "Rede CIDR",
                    (r) => <span className="mono">{r.network}</span>,
                  ],
                ]}
                rows={data.allowed_networks.map((network) => ({ network }))}
                empty="Nenhuma rede autorizada. Sondas ativas serão recusadas."
              />
              <p className="footnote">
                Portas autorizadas:{" "}
                <span className="mono">
                  {data.allowed_ports.join(", ") || "nenhuma"}
                </span>
              </p>
              <h3>Limites efetivos da API</h3>
              <Table
                caption="Limites efetivos da API"
                columns={[
                  ["key", "Configuração"],
                  ["value", "Valor"],
                ]}
                rows={[
                  {
                    key: "Acesso remoto",
                    value: (
                      <Status tone={data.allow_remote ? "attention" : "ok"}>
                        {data.allow_remote
                          ? "Habilitado pelo operador"
                          : "Desabilitado"}
                      </Status>
                    ),
                  },
                  {
                    key: "Requisições por minuto (globais)",
                    value: data.requests_per_minute,
                  },
                  { key: "Corpo máximo (bytes)", value: data.max_body_bytes },
                  {
                    key: "Retenção por tabela (linhas)",
                    value: data.retention_rows,
                  },
                  {
                    key: "Captura pela API",
                    value: data.capture_available
                      ? "Disponível"
                      : "Não disponível",
                  },
                ]}
              />
              <h3>Limites máximos do monitor</h3>
              <Table
                caption="Limites máximos do monitor"
                columns={[
                  ["key", "Parâmetro"],
                  ["value", "Limite"],
                ]}
                rows={Object.entries(data.monitor_limits).map(
                  ([key, value]) => ({ key, value }),
                )}
              />
            </>
          )}
        </Resource>
      </Panel>
      <Panel title="Retenção e configuração do monitor">
        <Resource state={monitor}>
          {({ data }) =>
            data ? (
              <>
                <p>
                  Retenção: {data.retention_days} dias · até {data.max_samples}{" "}
                  amostras. Expiração ocorre em novos ciclos.
                </p>
                <JsonDetails
                  data={data}
                  title="Consultar políticas e destinos persistidos"
                />
              </>
            ) : (
              <p className="empty">
                Configure as verificações na tela Monitoramento.
              </p>
            )
          }
        </Resource>
      </Panel>
      <Panel title="Privacidade da sessão">
        <p>
          O token fica apenas na memória desta aba. Sair ou recarregar exige
          nova autenticação. Não há armazenamento local de token, resultados,
          PCAP ou configurações.
        </p>
        <p className="footnote">
          SQLite tem retenção própria; exclusão lógica não apaga fisicamente
          páginas no disco. Proteja o diretório de estado e suas cópias.
        </p>
      </Panel>
    </>
  );
}
