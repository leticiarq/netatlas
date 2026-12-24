import { useState } from "react";
import { PageHeader } from "../../components.jsx";
import { EmbeddedDiagnostic } from "../../pages.jsx";
import { experimentById, experiments } from "../content/experiments.js";
import { labById, labs } from "../content/labs.js";
import { toolById } from "../content/tools.js";
import { articleById } from "../content/index.js";
import { labComponents } from "../labs/index.js";
import {
  Crumbs,
  NotFound,
  Pager,
  Related,
  useTitle,
} from "../components/common.jsx";

const code = (lab) => `LAB-${String(lab.number).padStart(2, "0")}`;

function Index() {
  useTitle("Laboratórios");
  return (
    <>
      <PageHeader
        title="Laboratórios"
        subtitle="Simulações didáticas que rodam no navegador e experimentos reais com as ferramentas do NetAtlas."
      />
      <section aria-labelledby="sim-title">
        <h2 id="sim-title" className="section-title">
          Laboratórios simulados
        </h2>
        <p className="section-note">
          Nenhum laboratório simulado envia tráfego ou altera configurações: os
          resultados são calculados localmente a partir de modelos
          simplificados.
        </p>
        <ul className="category-grid">
          {labs.map((lab) => (
            <li key={lab.id} className="card category-card">
              <small>{code(lab)} · simulação</small>
              <h3>
                <a href={`#labs/${lab.id}`}>{lab.title}</a>
              </h3>
              <p>{lab.summary}</p>
            </li>
          ))}
        </ul>
      </section>
      <section aria-labelledby="real-title">
        <h2 id="real-title" className="section-title">
          Experimentos em redes reais
        </h2>
        <p className="section-note">
          Usam o backend do NetAtlas, com os mesmos limites, escopo autorizado e
          confirmação explícita das ferramentas. Só execute contra redes
          próprias ou autorizadas.
        </p>
        <ul className="category-grid">
          {experiments.map((e) => (
            <li key={e.id} className="card category-card">
              <small>Experimento real · {toolById.get(e.tool).title}</small>
              <h3>
                <a href={`#labs/real/${e.id}`}>{e.title}</a>
              </h3>
              <p>{e.summary}</p>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}

function Lab({ lab }) {
  const [run, setRun] = useState(0);
  const Component = labComponents[lab.id];
  const index = labs.indexOf(lab);
  useTitle(`${code(lab)} · ${lab.title}`);
  return (
    <article className="lab-page">
      <Crumbs items={[["Laboratórios", "#labs"], [lab.title]]} />
      <header className="reading-header">
        <p className="eyebrow">{code(lab)} · Laboratório simulado</p>
        <h1>{lab.title}</h1>
        <p className="reading-summary">{lab.summary}</p>
      </header>
      <p className="simulation-notice" role="note">
        <strong>Simulação.</strong> Os valores são gerados localmente por um
        modelo didático simplificado. Nenhum pacote é enviado e nenhuma
        configuração real é alterada.
      </p>
      <div className="lab-intro">
        <section className="card">
          <h2>Objetivo</h2>
          <p>{lab.objective}</p>
          <h3>Conceitos envolvidos</h3>
          <ul className="chip-list">
            {lab.concepts.map((c) => (
              <li key={c} className="tag">
                {c}
              </li>
            ))}
          </ul>
        </section>
        <section className="card">
          <h2>Instruções</h2>
          <ol>
            {lab.instructions.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </section>
      </div>
      <section className="card lab-workspace" aria-labelledby="lab-run-title">
        <div className="card-heading">
          <h2 id="lab-run-title">Simulação</h2>
          <button
            type="button"
            className="small"
            onClick={() => setRun((n) => n + 1)}
          >
            Reiniciar laboratório
          </button>
        </div>
        <Component key={run} />
      </section>
      <Related
        tools={lab.tools}
        protocols={lab.protocols}
        articles={lab.articles}
      />
      <Pager
        label="Laboratórios"
        previous={
          labs[index - 1] && {
            href: `#labs/${labs[index - 1].id}`,
            title: labs[index - 1].title,
          }
        }
        next={
          labs[index + 1] && {
            href: `#labs/${labs[index + 1].id}`,
            title: labs[index + 1].title,
          }
        }
      />
    </article>
  );
}

function Experiment({ experiment }) {
  const tool = toolById.get(experiment.tool);
  const article = articleById.get(experiment.article);
  const lab = labById.get(experiment.lab);
  useTitle(`Experimento · ${experiment.title}`);
  return (
    <article className="lab-page">
      <Crumbs items={[["Laboratórios", "#labs"], [experiment.title]]} />
      <header className="reading-header">
        <p className="eyebrow">Experimento real · {tool.title}</p>
        <h1>{experiment.title}</h1>
        <p className="reading-summary">{experiment.summary}</p>
      </header>
      <p className="real-notice" role="note">
        <strong>Resultado real.</strong> Este experimento usa o backend do
        NetAtlas e só é executado quando você clicar no botão, para destinos
        dentro do escopo autorizado no servidor.
      </p>
      <div className="lab-intro">
        <section className="card">
          <h2>Antes de começar</h2>
          <p>
            Revise a teoria em <a href={article.href}>{article.title}</a> e, se
            quiser, a simulação <a href={`#labs/${lab.id}`}>{lab.title}</a>.
          </p>
          <h3>Passo a passo</h3>
          <ol>
            {experiment.steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </section>
        <section className="card">
          <h2>Como ler o resultado</h2>
          {experiment.fields.length > 0 ? (
            <dl className="definition-grid">
              {experiment.fields.map(([name, meaning]) => (
                <div key={name}>
                  <dt>{name}</dt>
                  <dd>{meaning}</dd>
                </div>
              ))}
            </dl>
          ) : (
            <p>Não há resultado a exibir nesta versão; veja as limitações.</p>
          )}
          <h3>Limitações</h3>
          <ul>
            {experiment.limits.map((l) => (
              <li key={l}>{l}</li>
            ))}
          </ul>
        </section>
      </div>
      {experiment.runner ? (
        <EmbeddedDiagnostic kind={experiment.runner} />
      ) : (
        <section className="card">
          <h2>Executar na ferramenta</h2>
          <p>
            Este experimento usa a tela {tool.title}, com todos os seus
            controles e limites.
          </p>
          <a className="button primary" href={`#${tool.id}`}>
            Abrir {tool.title}
          </a>
        </section>
      )}
    </article>
  );
}

export function Labs({ params: [id, sub] = [] }) {
  if (!id) return <Index />;
  if (id === "real") {
    const experiment = experimentById.get(sub);
    if (!experiment)
      return (
        <NotFound
          what="Experimento"
          back="#labs"
          backLabel="Voltar para Laboratórios"
        />
      );
    return <Experiment key={experiment.id} experiment={experiment} />;
  }
  const lab = labById.get(id);
  if (!lab || sub)
    return (
      <NotFound
        what="Laboratório"
        back="#labs"
        backLabel="Voltar para Laboratórios"
      />
    );
  return <Lab key={lab.id} lab={lab} />;
}
