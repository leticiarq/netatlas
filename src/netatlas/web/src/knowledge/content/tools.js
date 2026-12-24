/**
 * Operational tools that already exist in the NetAtlas workspace (menu ids).
 * Educational content links to them; it never reimplements them.
 */
export const tools = [
  { id: "dashboard", title: "Painel" },
  { id: "devices", title: "Dispositivos" },
  { id: "ip-tools", title: "Sub-redes" },
  { id: "routes", title: "Rotas" },
  { id: "diagnostics", title: "Conectividade" },
  { id: "latency", title: "Latência e perda" },
  { id: "services", title: "Serviços e protocolos" },
  { id: "packets", title: "Análise de pacotes" },
  { id: "monitoring", title: "Monitoramento" },
  { id: "security", title: "Segurança" },
  { id: "history", title: "Histórico" },
  { id: "alerts", title: "Alertas" },
  { id: "settings", title: "Configurações" },
];

export const toolById = new Map(tools.map((t) => [t.id, t]));
