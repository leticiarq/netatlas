import {
  Fragment,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/dm-sans";
import { createApi, formValues } from "./api.js";
import {
  ApiContext,
  Field,
  Notice,
  ScopeContext,
  scopeText,
  useResource,
  useScope,
} from "./components.jsx";
import {
  Connectivity,
  Dashboard,
  Devices,
  IPTools,
  Latency,
  Routes,
  Services,
} from "./pages.jsx";
import { Monitoring, Settings } from "./monitoring.jsx";
import { PacketAnalysis, Security } from "./packets-security.jsx";
import { Alerts, Help, History } from "./guide.jsx";
import logo from "./assets/brand/netatlas-logo-horizontal.png";
import stackedLogo from "./assets/brand/netatlas-logo.webp";
import "./styles.css";

/* [hash, menu label, page component, separator before]. Labels match h1s. */
const pages = [
  ["dashboard", "Painel", Dashboard],
  ["devices", "Dispositivos", Devices],
  ["ip-tools", "Sub-redes", IPTools],
  ["routes", "Rotas", Routes],
  ["diagnostics", "Conectividade", Connectivity],
  ["latency", "Latência e perda", Latency],
  ["services", "Serviços e protocolos", Services],
  ["packets", "Análise de pacotes", PacketAnalysis],
  ["monitoring", "Monitoramento", Monitoring],
  ["security", "Segurança", Security],
  ["history", "Histórico", History],
  ["alerts", "Alertas", Alerts],
  ["settings", "Configurações", Settings, true],
  ["help", "Ajuda", Help],
];
function currentPage() {
  const hash = location.hash.slice(1);
  return pages.some(([id]) => id === hash) ? hash : "dashboard";
}

function Login({ onLogin, reason }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(reason);
  async function connect(event) {
    event.preventDefault();
    const f = formValues(event);
    setBusy(true);
    setError("");
    const input = event.currentTarget.elements.token;
    try {
      await createApi(f.token)("/settings/server");
      input.value = "";
      onLogin(f.token);
    } catch (e) {
      input.value = "";
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="login">
      <div className="login-card">
        <img className="logo" src={stackedLogo} alt="NetAtlas" />
        <h1>Conecte ao workspace</h1>
        <p>Informe o token configurado no servidor da API.</p>
        <form onSubmit={connect}>
          <fieldset disabled={busy}>
            <legend className="sr-only">Acesso à API local</legend>
            <Field
              label="Token de acesso da API"
              type="password"
              name="token"
              autoComplete="off"
              required
              minLength="32"
              maxLength="4096"
            />
            <button className="primary block" type="submit">
              {busy ? "Verificando acesso…" : "Conectar ao NetAtlas"}
            </button>
          </fieldset>
        </form>
        {error && <Notice error>{error}</Notice>}
        <p className="footnote">
          O token fica apenas na memória desta aba. Recarregar ou sair encerra a
          sessão local.
        </p>
      </div>
    </main>
  );
}

function SidebarFooter({ logout }) {
  const scope = useScope();
  const text = scopeText(scope);
  const hasNetworks = scope.value?.data?.allowed_networks?.length > 0;
  return (
    <div className="sidebar-footer">
      {text && (
        <>
          Escopo autorizado
          <span className={`scope ${hasNetworks ? "mono" : ""}`}>{text}</span>
        </>
      )}
      <button className="ghost small" onClick={() => logout("")}>
        Sair
      </button>
    </div>
  );
}
function ScopeProvider({ children }) {
  const scope = useResource("/settings/server");
  return (
    <ScopeContext.Provider value={scope}>{children}</ScopeContext.Provider>
  );
}

function Workspace({ token, logout }) {
  const [page, setPage] = useState(currentPage);
  const [menu, setMenu] = useState(false);
  const main = useRef(null);
  const menuButton = useRef(null);
  const unauthorized = useCallback(
    () => logout("Sessão expirada ou token inválido. Conecte novamente."),
    [logout],
  );
  const api = useMemo(
    () => createApi(token, unauthorized),
    [token, unauthorized],
  );
  useEffect(() => {
    function navigate() {
      setPage(currentPage());
      setMenu(false);
    }
    addEventListener("hashchange", navigate);
    return () => removeEventListener("hashchange", navigate);
  }, []);
  const [, label, Page] = pages.find(([id]) => id === page);
  useEffect(() => {
    document.title = `NetAtlas · ${label}`;
    // Start each screen at the top; on mobile the sticky bar would otherwise
    // cover the heading when focus scrolls <main> into view.
    scrollTo(0, 0);
    main.current?.focus({ preventScroll: true });
  }, [label]);
  useEffect(() => {
    if (!menu) return;
    document.querySelector('nav a[aria-current="page"]')?.focus();
    const close = (event) => {
      if (event.key === "Escape") {
        setMenu(false);
        menuButton.current?.focus();
      }
    };
    addEventListener("keydown", close);
    return () => removeEventListener("keydown", close);
  }, [menu]);
  return (
    <ApiContext.Provider value={api}>
      <ScopeProvider>
        <a
          className="skip-link"
          href="#content"
          onClick={(e) => {
            e.preventDefault();
            main.current?.focus();
          }}
        >
          Pular para o conteúdo
        </a>
        <div className="app">
          <header className="mobilebar">
            <a className="brand" href="#dashboard">
              <img src={logo} alt="NetAtlas — Painel" />
            </a>
            <button
              className="small"
              ref={menuButton}
              aria-expanded={menu}
              aria-controls="main-navigation"
              onClick={() => setMenu((v) => !v)}
            >
              Menu
            </button>
          </header>
          <div
            className={`backdrop ${menu ? "is-open" : ""}`}
            aria-hidden="true"
            onClick={() => setMenu(false)}
          />
          <div className="sidebar-column">
            <aside className={`sidebar ${menu ? "is-open" : ""}`}>
              <a className="brand" href="#dashboard">
                <img src={logo} alt="NetAtlas — Painel" />
              </a>
              <nav
                id="main-navigation"
                className="nav"
                aria-label="Navegação principal"
              >
                {pages.map(([id, text, , separated]) => (
                  <Fragment key={id}>
                    {separated && (
                      <div className="nav-separator" aria-hidden="true" />
                    )}
                    <a
                      href={`#${id}`}
                      aria-current={page === id ? "page" : undefined}
                      onClick={() => {
                        setMenu(false);
                        requestAnimationFrame(() =>
                          main.current?.focus({ preventScroll: true }),
                        );
                      }}
                    >
                      {text}
                    </a>
                  </Fragment>
                ))}
              </nav>
              <SidebarFooter logout={logout} />
            </aside>
          </div>
          <div className="main">
            <main id="content" ref={main} tabIndex="-1">
              <Page key={page} />
            </main>
          </div>
        </div>
      </ScopeProvider>
    </ApiContext.Provider>
  );
}
function App() {
  const [session, setSession] = useState({ token: "", reason: "" });
  const logout = useCallback((reason) => setSession({ token: "", reason }), []);
  return session.token ? (
    <Workspace token={session.token} logout={logout} />
  ) : (
    <Login
      reason={session.reason}
      onLogin={(token) => setSession({ token, reason: "" })}
    />
  );
}
createRoot(document.getElementById("root")).render(<App />);
