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
