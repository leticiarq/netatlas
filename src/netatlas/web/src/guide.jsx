import { date } from "./api.js";
import {
  Collection,
  JsonDetails,
  Labeled,
  PageHeader,
  alertLabels,
  eventLabels,
} from "./components.jsx";
import { historyColumns } from "./pages.jsx";

const mono = (value) => <span className="mono">{value ?? "—"}</span>;

export function History() {
  return (
    <>
      <PageHeader
        title="Histórico"
        subtitle="Diagnósticos, cálculos, análises e ciclos persistidos no SQLite do servidor."
      />
      <Collection
        path="/diagnostics/history"
        title="Histórico de diagnósticos"
        columns={historyColumns}
      />
      <Collection
        path="/metrics"
        title="Amostras do monitoramento"
        note="Uma linha por ciclo retido, conforme a retenção configurada"
        columns={[
          ["at", "Observação", (r) => date(r.at)],
          [
            "targets",
            "Destinos",
            (r) => mono(r.targets?.map((t) => t.host).join(", ") || "—"),
          ],
          [
            "interfaces",
            "Interfaces",
            (r) =>
              mono(r.interfaces?.map((i) => i.interface).join(", ") || "—"),
          ],
          [
            "sample",
            "Dados",
            (r) => <JsonDetails data={r} title="Consultar amostra" />,
          ],
        ]}
      />
    </>
  );
}

export function Alerts() {
  return (
    <>
      <PageHeader
        title="Alertas"
        subtitle="Condições abertas pelas políticas do monitor e eventos observados."
      >
        <a className="button" href="#monitoring">
          Configurar políticas
        </a>
      </PageHeader>
      <Collection
        path="/alerts"
        title="Alertas ativos de políticas"
        columns={[
          [
            "kind",
            "Condição",
            (r) => <Labeled labels={alertLabels} code={r.kind} />,
          ],
          ["subject", "Recurso", (r) => mono(r.subject)],
          ["last_seen", "Última observação", (r) => date(r.last_seen)],
        ]}
      />
      <Collection
        path="/events"
        title="Eventos e novos dispositivos"
        note="Um dispositivo novo ou uma mudança de associação não confirma ataque"
        columns={[
          [
            "kind",
            "Evento",
            (r) => <Labeled labels={eventLabels} code={r.kind} />,
          ],
          ["subject", "Recurso", (r) => mono(r.subject)],
          ["at", "Observação", (r) => date(r.at)],
          [
            "condition",
            "Condição",
            (r) =>
              r.condition ? (
                <Labeled labels={alertLabels} code={r.condition} />
              ) : (
                "—"
              ),
          ],
          [
            "evidence",
            "Evidência",
            (r) => <JsonDetails data={r} title="Consultar evento" />,
          ],
        ]}
      />
    </>
  );
}

/* Steps describe the controls that exist on each screen. */
const guides = [
  [
    "Descobrir dispositivos",
    "devices",
    [
      "Abra Dispositivos no menu.",
      "Clique em Atualizar inventário passivo. O servidor consulta o próprio cache de vizinhos; não há varredura.",
      "Leia IP, MAC, fabricante estimado e as datas de observação.",
      "Dispositivos novos aparecem como eventos em Alertas, não como ameaça.",
    ],
  ],
  [
    "Calcular sub-redes",
    "ip-tools",
    [
      "Abra Sub-redes.",
      "Escolha a operação: sub-rede, classificação, CIDR ou VLSM.",
      "Digite a rede com prefixo, por exemplo /24.",
      "Clique em Calcular e veja rede, máscara, broadcast, faixa de hosts e total de endereços.",
    ],
  ],
  [
    "Medir latência e perda",
    "latency",
    [
      "Abra Latência e perda.",
      "Digite um IP dentro do escopo autorizado.",
      "Ajuste o timeout, se necessário, e confirme a autorização.",
      "Clique em Executar diagnóstico e leia latência, jitter e perda.",
    ],
  ],
  [
    "Analisar uma rota",
    "routes",
    [
      "Abra Rotas.",
      "Digite o destino e o máximo de saltos.",
      "Confirme a autorização e clique em Executar diagnóstico.",
      "Cada linha mostra um salto, com endereço e tempo de resposta.",
    ],
  ],
  [
    "Testar serviços e protocolos",
    "services",
    [
      "Abra Serviços e protocolos.",
      "Escolha DNS, TCP, HTTP, HTTPS ou TLS.",
      "Digite o IP e a porta autorizados; para DNS, também o domínio.",
      "Execute e veja se o resultado foi sucesso, falha ou inconclusivo.",
    ],
  ],
  [
    "Analisar pacotes",
    "packets",
    [
      "Abra Análise de pacotes.",
      "Escolha um arquivo PCAP clássico de até 1.125.000 bytes.",
      "Se quiser, filtre por protocolo, IP ou porta.",
      "Clique em Analisar arquivo para ver cabeçalhos e estatísticas.",
    ],
  ],
  [
    "Verificar certificados",
    "security",
    [
      "Abra Segurança.",
      "Digite um IP e uma porta TLS que você tem autorização para testar.",
      "Confirme a autorização e clique em Verificar TLS.",
      "Veja estado, versão, validade e verificação da cadeia.",
    ],
  ],
  [
    "Configurar alertas",
    "monitoring",
    [
      "Abra Monitoramento.",
      "Cadastre destinos, serviços e os limites em Políticas de alerta.",
      "Salve a configuração e execute um ciclo em Nova verificação.",
      "Alertas abertos aparecem no Painel e em Alertas.",
    ],
  ],
];

export function Help() {
  return (
    <>
      <PageHeader
        title="Ajuda"
        subtitle="Use somente em redes próprias ou com autorização de quem administra."
      />
      <div className="help-grid">
        {guides.map(([title, page, steps]) => (
          <section className="card" key={title}>
            <h2>{title}</h2>
            <ol>
              {steps.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ol>
            <p className="footnote">
              <a href={`#${page}`}>
                Abrir ferramenta<span className="sr-only">: {title}</span>
              </a>
            </p>
          </section>
        ))}
      </div>
    </>
  );
}
