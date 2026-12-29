import {
  Suspense,
  lazy,
  useCallback,
  useEffect,
  useLayoutEffect,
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
  Loading,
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
import { Alerts, History } from "./guide.jsx";
import { parseHash } from "./router.js";
import { LearnLinks } from "./learn-links.jsx";
import logo from "./assets/brand/netatlas-logo-horizontal.png";
import stackedLogo from "./assets/brand/netatlas-logo.webp";
import "./styles.css";

/* The educational area is a separate chunk, loaded on first visit. */
const knowledge = (name) =>
  lazy(() =>
    import("./knowledge/index.jsx").then((m) => ({ default: m[name] })),
  );
const Learn = knowledge("Learn");
const Protocols = knowledge("Protocols");
const Labs = knowledge("Labs");
const Glossary = knowledge("Glossary");
const References = knowledge("References");
const HelpCenter = knowledge("HelpCenter");
/* The Atlas is a separate chunk too. */
const Atlas = lazy(() =>
  import("./atlas/index.jsx").then((m) => ({ default: m.Atlas })),
);

/* [group label, [[hash, menu label, page component], …]]. Labels match h1s,
   except Aprender, whose h1 is the subject: Redes de Computadores. */
const groups = [
  [null, [["dashboard", "Painel", Dashboard]]],
  [
    "Ferramentas",
    [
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
    ],
  ],
  [
    "Conhecimento",
    [
      ["atlas", "Atlas", Atlas],
      ["learning", "Aprender", Learn],
      ["protocols", "Protocolos", Protocols],
      ["labs", "Laboratórios", Labs],
      ["glossary", "Glossário", Glossary],
      ["references", "Referências", References],
    ],
  ],
  ["Suporte", [["help", "Central de ajuda", HelpCenter]]],
  ["", [["settings", "Configurações", Settings]]],
];
const pages = groups.flatMap(([, items]) => items);
const known = new Set(pages.map(([id]) => id));
const currentRoute = () => parseHash(location.hash, known);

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
/* A titled group can be collapsed; it reopens when one of its pages is
   reached from a link, so the current page is never hidden. */
function NavGroup({ label, items, page, onNavigate }) {
  const active = items.some(([id]) => id === page);
  const [open, setOpen] = useState(true);
  const [seen, setSeen] = useState(page);
  if (seen !== page) {
    setSeen(page);
    if (active && !open) setOpen(true);
  }
  const id = label ? `nav-${label.toLowerCase()}` : undefined;
  const links = items.map(([href, text]) => (
    <a
      key={href}
      href={`#${href}`}
      aria-current={page === href ? "page" : undefined}
      onClick={onNavigate}
    >
      {text}
    </a>
  ));
  if (label === null) return links;
  if (!label)
    return (
      <>
        <div className="nav-separator" aria-hidden="true" />
        {links}
      </>
    );
  return (
    <div className="nav-group">
      <button
        type="button"
        className="nav-group-toggle"
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen((v) => !v)}
      >
        {label}
      </button>
      <div id={id} className="nav-group-items" hidden={!open}>
        {links}
      </div>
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
  const [route, setRoute] = useState(currentRoute);
  const { page, params } = route;
  const path = [page, ...params].join("/");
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
      setRoute(currentRoute());
      setMenu(false);
    }
    addEventListener("hashchange", navigate);
    return () => removeEventListener("hashchange", navigate);
  }, []);
  const [, label, Page] = pages.find(([id]) => id === page);
  // Layout effect: runs before the page's own effects, so an article can
  // refine the title ("NetAtlas · TCP") after this default is set.
  useLayoutEffect(() => {
    document.title = `NetAtlas · ${label}`;
  }, [label]);
  useEffect(() => {
    // Start each screen at the top; on mobile the sticky bar would otherwise
    // cover the heading when focus scrolls <main> into view.
    scrollTo(0, 0);
    main.current?.focus({ preventScroll: true });
  }, [path]);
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
                {groups.map(([group, items]) => (
                  <NavGroup
                    key={group ?? "home"}
                    label={group}
                    items={items}
                    page={page}
                    onNavigate={() => {
                      setMenu(false);
                      requestAnimationFrame(() =>
                        main.current?.focus({ preventScroll: true }),
                      );
                    }}
                  />
                ))}
              </nav>
              <SidebarFooter logout={logout} />
            </aside>
          </div>
          <div className="main">
            <main id="content" ref={main} tabIndex="-1">
              <Suspense
                fallback={<Loading>Carregando conteúdo educacional…</Loading>}
              >
                <Page key={page} params={params} />
              </Suspense>
              <LearnLinks page={page} />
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
