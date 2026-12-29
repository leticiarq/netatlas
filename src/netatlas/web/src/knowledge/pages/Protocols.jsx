import { useMemo, useState } from "react";
import { PageHeader } from "../../components.jsx";
import { categoryById } from "../content/categories.js";
import { protocols, protocolById } from "../content/index.js";
import { HeaderDiagram } from "../diagrams/HeaderDiagram.jsx";
import { SequenceDiagram } from "../diagrams/SequenceDiagram.jsx";
import { Markdown } from "../components/Markdown.jsx";
import {
  NotFound,
  Pager,
  Reading,
  RefList,
  closing,
  Related,
  SearchField,
  useTitle,
} from "../components/common.jsx";
import { searchProtocols } from "../lib/indexes.js";

const facts = [
  ["kindLabel", "Classificação"],
  ["layer", "Camada"],
  ["transport", "Transporte utilizado"],
  ["ports", "Portas convencionais"],
];

function Library() {
  const [query, setQuery] = useState("");
  useTitle("Protocolos");
  const results = useMemo(
    () => (query.trim() ? searchProtocols(query) : protocols),
    [query],
  );
  const shown = query.trim()
    ? results.map((r) => protocolById.get(r.id))
    : protocols;
  return (
    <>
      <PageHeader
        title="Protocolos"
        subtitle="Biblioteca com finalidade, camada, transporte, portas convencionais, mensagens, segurança e referências oficiais."
      />
      <section className="card">
        <SearchField
          id="protocol-search"
          label="Pesquisar protocolos"
          placeholder="Sigla, nome, camada ou palavra-chave"
          value={query}
          onChange={setQuery}
          count={shown.length}
        />
        <p className="footnote">
          Portas são valores convencionais registrados na IANA, não restrições:
          um serviço pode operar em outra porta. Protocolos que não usam portas
          (como ARP, ICMP e OSPF) aparecem com essa indicação.
        </p>
      </section>
      {shown.length > 0 && (
        <div className="table-scroll card">
          <table className="compact">
            <caption>Protocolos disponíveis</caption>
            <thead>
              <tr>
                <th scope="col">Sigla</th>
                <th scope="col">Nome</th>
                <th scope="col">Camada</th>
                <th scope="col">Transporte</th>
                <th scope="col">Portas convencionais</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((p) => (
                <tr key={p.id}>
                  <td>
                    <a href={p.href}>{p.acronym}</a>
                  </td>
                  <td>{p.name}</td>
                  <td>{p.layer}</td>
                  <td>{p.transport}</td>
                  <td>{p.ports}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

function Protocol({ protocol }) {
  const index = protocols.indexOf(protocol);
  const headings = [
    ...protocol.headings,
    ...(protocol.header
      ? [{ id: "header-title", text: "Estrutura do cabeçalho" }]
      : []),
    ...(protocol.sequence
      ? [{ id: "sequence-title", text: "Sequência de mensagens" }]
      : []),
    ...closing(protocol, "Referências oficiais"),
  ];
  return (
    <Reading
      crumbs={[["Protocolos", "#protocols"], [protocol.acronym]]}
      eyebrow={`Protocolo · ${categoryById.get(protocol.category).title}`}
      title={`${protocol.acronym} — ${protocol.name}`}
      summary={protocol.purpose}
      headings={headings}
      route={protocol.href}
    >
      <dl className="definition-grid protocol-facts">
        {facts.map(([key, label]) => (
          <div key={key}>
            <dt>{label}</dt>
            <dd>{protocol[key]}</dd>
          </div>
        ))}
      </dl>
      <Markdown blocks={protocol.blocks} />
      {protocol.header && (
        <section aria-labelledby="header-title">
          <h2 id="header-title" tabIndex="-1">
            Estrutura do cabeçalho
          </h2>
          <HeaderDiagram id={protocol.header} />
        </section>
      )}
      {protocol.sequence && (
        <section aria-labelledby="sequence-title">
          <h2 id="sequence-title" tabIndex="-1">
            Sequência de mensagens
          </h2>
          <SequenceDiagram id={protocol.sequence} />
        </section>
      )}
      <Related
        labs={protocol.labs}
        tools={protocol.tools}
        protocols={protocol.related}
        articles={protocol.articles}
      />
      <RefList ids={protocol.refs} title="Referências oficiais" />
      <Pager
        label="Protocolos em ordem alfabética"
        previous={protocols[index - 1]}
        next={protocols[index + 1]}
      />
    </Reading>
  );
}

export function Protocols({ params: [id] = [] }) {
  if (!id) return <Library />;
  const protocol = protocolById.get(id);
  if (!protocol)
    return (
      <NotFound
        what="Protocolo"
        back="#protocols"
        backLabel="Voltar para Protocolos"
      />
    );
  return <Protocol key={protocol.id} protocol={protocol} />;
}
