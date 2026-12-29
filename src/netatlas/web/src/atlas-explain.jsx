import { useState } from "react";
import { Notice, useAction } from "./components.jsx";
import { handOffToAtlas } from "./atlas-handoff.js";

/** "Explicar resultado com Atlas": preview exactly what is shared, then ask
 *  for confirmation before handing the result to the Atlas. The full result
 *  goes along only in this tab's memory, for the rule-based reading. */
export function ExplainWithAtlas({ data }) {
  const preview = useAction();
  const [open, setOpen] = useState(false);
  const kind = String(data?.kind || "diagnostico")
    .toLowerCase()
    .replace(/[^a-z0-9_-]/g, "")
    .slice(0, 40);
  async function show() {
    setOpen(true);
    await preview.run("/atlas/diagnostic/preview", { kind, data });
  }
  function confirm() {
    handOffToAtlas({ diagnostic: preview.value.data, result: data });
    window.location.hash = "#atlas";
  }
  const shared = preview.value?.data;
  return (
    <section className="atlas-explain" aria-label="Explicar com o Atlas">
      {!open ? (
        <button type="button" className="button small" onClick={show}>
          Explicar resultado com Atlas
        </button>
      ) : (
        <div
          className="atlas-confirm"
          role="group"
          aria-label="Compartilhar com o Atlas"
        >
          <p>
            O Atlas receberá somente os campos abaixo, selecionados pelo
            servidor, para localizar conteúdos relacionados. Nada é enviado a
            serviços externos.
          </p>
          {preview.busy && (
            <span className="loading">Selecionando campos…</span>
          )}
          {preview.error && <Notice error>{preview.error}</Notice>}
          {shared && (
            <pre className="mono">{JSON.stringify(shared, null, 2)}</pre>
          )}
          <button
            type="button"
            className="primary"
            onClick={confirm}
            disabled={!shared}
          >
            Compartilhar e explicar
          </button>
          <button
            type="button"
            className="button"
            onClick={() => setOpen(false)}
          >
            Cancelar
          </button>
        </div>
      )}
    </section>
  );
}
