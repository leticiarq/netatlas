# M08 — Frontend & Dashboard (etapa 09)

O dashboard React consome a API FastAPI e usa somente resultados retornados pelo
motor. Não há dados de demonstração, coleta automática, serviço externo,
framework de gráficos ou uma segunda implementação dos cálculos de rede.
Dados sintéticos existem exclusivamente nas fixtures de teste.

## Construir e executar

Requisitos de desenvolvimento: Python 3.12+, extra `api`, Node **22.18 ou
posterior** e npm. Node é necessário para construir os assets, não para servir
o dashboard em produção. O lockfile npm fixa a resolução das dependências.

Na raiz do repositório:

```bash
python -m pip install -e '.[api,dev]'
npm --prefix src/netatlas/web ci --no-audit --no-fund
npm --prefix src/netatlas/web run build
# Configure NETATLAS_TOKEN e o escopo conforme backend-api.md.
netatlas-api
```

Abra `http://127.0.0.1:8000/ui/`. Execute como usuário comum. O servidor monta
`web/dist` somente quando o build existe ao iniciar a aplicação. Sem build,
a API e a CLI continuam funcionando; reinicie a API após o primeiro build.
Para empacotar uma distribuição Python, gere o build web **antes** de construir
o wheel: o package-data inclui `web/dist` e seus assets, sem fontes npm,
node_modules ou fixtures. Não é necessário instalar Node no host de execução
se ele receber o wheel com os assets já construídos.

Para desenvolvimento com recarregamento React:

```bash
# Terminal 1: API configurada, em loopback.
netatlas-api
# Terminal 2:
npm --prefix src/netatlas/web run dev
```

Abra o caminho `/ui/` informado pelo Vite. O proxy local encaminha `/api` para
`127.0.0.1:8000`, conservando a mesma origem vista pelo navegador. Não exponha o
servidor de desenvolvimento. O build de produção é servido pela própria API;
não exige CORS adicional. Para implantação remota, continuam valendo token,
escopo mínimo, TLS no proxy e firewall documentados na M07.

## Sessão e navegação

Informe o token Bearer configurado no servidor. A autenticação é verificada em
`GET /api/v1/settings/server`. O segredo não é salvo em cookies, localStorage,
sessionStorage, URLs, logs ou no bundle; permanece na memória desta aba.
**Sair**, recarregar e respostas 401 limpam a sessão local. Isso não revoga o
token no servidor: sua rotação continua sendo uma operação de configuração.

Links de navegação usam fragmentos (`#dashboard`, `#devices`, etc.); os
fragmentos anteriores continuam válidos. Há link
para pular ao conteúdo, foco no conteúdo ao mudar de tela e indicação da página
atual. O menu móvel admite Enter, Tab e Escape; ao abrir, o foco passa ao link
atual, e Escape retorna ao botão. Formulários têm labels, fieldsets e estados
de progresso. Tabelas têm captions e cabeçalhos semânticos; contêineres largos
podem ser rolados por teclado. Gráficos têm as mesmas observações em tabelas.
O layout é fluido e respeita redução de movimento; não depende de cor sozinha.

## Telas e limites

| Tela (`#fragmento`) | Conteúdo e ações |
| --- | --- |
| Painel (`#dashboard`) | Latência média e perda ICMP do primeiro destino monitorado, jitter do último ping salvo, taxa RX+TX da primeira interface, gráfico de RTT por amostra, alertas abertos, dispositivos recentes, interfaces, disponibilidade e protocolos do último PCAP nos 50 diagnósticos mais recentes. |
| Dispositivos (`#devices`) | Inventário paginado de IP/MAC, interface, fabricante estimado e primeira/última observação, com filtro da página atual. Atualização passiva explícita, sem scan. |
| Sub-redes (`#ip-tools`) | Calculadora de sub-rede (rede, máscara, broadcast, faixa de hosts, totais), classificação IPv4/IPv6, CIDR e VLSM. Usa o motor Python; não envia tráfego. |
| Rotas (`#routes`) | Traceroute UDP limitado em saltos. |
| Conectividade (`#diagnostics`) | Executor geral: ping, traceroute UDP, DNS, TCP, HTTP, HTTPS e TLS. |
| Latência e perda (`#latency`) | Ping ICMP com latência mínima/média/máxima, jitter e perda. |
| Serviços e protocolos (`#services`) | DNS, TCP, HTTP, HTTPS e TLS em portas autorizadas. |
| Análise de pacotes (`#packets`) | Upload de PCAP clássico Ethernet, filtros por protocolo/IP/porta, cabeçalhos paginados e estatísticas por camada. Informa que a captura ao vivo não está disponível pela API. |
| Monitoramento (`#monitoring`) | Configuração inicial de destinos, serviços, políticas, interfaces e retenção; ciclo autorizado sob demanda, disponibilidade, gráfico com tabela, métricas e limitações. |
| Segurança (`#security`) | Verificação TLS sob demanda, hipóteses e limitações do motor. |
| Histórico (`#history`) | Diagnósticos persistidos com destino e resumo, e amostras do monitoramento. |
| Alertas (`#alerts`) | Alertas ativos de políticas e eventos, incluindo novos dispositivos, sem tratá-los como ataque. |
| Configurações (`#settings`) | Consulta do escopo autorizado, limites da API, limites do monitor e retenção efetiva, sem alterar a política do servidor. |
| Aprender, Protocolos, Laboratórios, Glossário e Referências (`#learning`, `#protocols`, `#labs`, `#glossary`, `#references`) | Área educacional: artigos, biblioteca de protocolos, simulações no navegador e experimentos reais que reutilizam os formulários das ferramentas. Ver [educational-area.md](educational-area.md). |
| Central de ajuda (`#help`) | Visão geral da plataforma, guia de cada ferramenta e roteiros de solução de problemas, com links para as telas. |

A navegação agrupa as telas em Ferramentas, Conhecimento e Suporte; os grupos
podem ser recolhidos e o grupo da página atual se abre sozinho. Cada ferramenta
mostra o painel **Aprenda com esta ferramenta**, e os resultados de diagnóstico
trazem uma interpretação determinística (fatos, causas possíveis, pontos
inconclusivos e limitações).

Todas as telas de diagnóstico usam o mesmo layout: formulário à esquerda,
resultado à direita e histórico abaixo; consentimento é obrigatório antes de
uma sonda. Rotas, Latência e perda e Serviços e protocolos são recortes do mesmo
executor e dos mesmos endpoints, não novas funcionalidades.

O ping da API envia um pacote; o jitter do motor (`delay_variation_ms`) requer
duas ou mais respostas, então o indicador mostra `—` e o motivo até que exista
um ping com várias respostas. O Painel não compara com o dia anterior: não há
série diária persistida para essa comparação. "Taxa observada" soma RX e TX de
todo o tráfego local da interface; não é throughput útil de uma aplicação.

Captura não está disponível pela API: a tela informa essa limitação e não
solicita privilégios ou executa o helper da CLI. Uploads têm até 1.125.000 bytes
para respeitar o limite base64 de 1.500.000 caracteres, com até 1000 pacotes
examinados; os filtros são aplicados pelo parser existente a esse prefixo.
O arquivo bruto não é persistido. A tabela mostra até 25 pacotes por página.

Coleções históricas usam páginas de 20 registros. Eventos de novos dispositivos
aparecem junto aos outros eventos, sem tratar uma mudança como ataque. A
configuração do monitor aceita até quatro IPs e quatro serviços no total,
duas interfaces, timeout de serviço de até 2 s e até 100 amostras. A política
persistida não pode ser alterada silenciosamente: o motor requer outro diretório
de estado, conforme a M06/M07. Salvar configurações não inicia coleta.

Redes, portas, acesso remoto e limites de retenção SQLite são somente leitura
na interface. Sua alteração continua nas variáveis de ambiente pelo operador;
não existe endpoint para ampliar autorização. A configuração inicial da
retenção do monitor fica em Monitoring; Settings exibe a configuração salva.

## Leitura das medições

- Ausência de resposta ICMP não prova indisponibilidade. Silêncio UDP e timeouts
  de serviço podem ser inconclusivos; não são convertidos em falha definitiva.
- Disponibilidade vem do denominador definido pelo motor, não de tempo ligado
  ou de um SLA. O dashboard identifica o destino do indicador, sem inventar
  média entre hosts. Medições inconclusivas aparecem separadamente.
- RTT médio ICMP e tempo de verificação de serviço são apresentados com rótulos
  distintos. Gráficos usam ordem das amostras, preservando lacunas desconhecidas.
- Utilização usa a capacidade nominal, pode estar ausente e não comprova
  congestionamento. Protocolos são contados por camada; não somam uma partição
  exclusiva de pacotes e não descrevem o tráfego atual da rede.
- Inventário e monitoramento são origens diferentes e podem observar o mesmo
  dispositivo. Fabricante por OUI é estimativa; ausência de registro não é prova
  de ausência de equipamento.
- TLS valida cadeia, datas e identidade do IP literal. Não relaxa verificação
  para certificados de nomes DNS; a auditoria não substitui uma revisão completa.

Valores desconhecidos são exibidos como `—` e listas vazias explicam como obter
observações. Não há fallback com números inventados. Contagens e endereços
inteiros IPv6 acima da precisão de JavaScript são preservados como texto decimal;
demandas VLSM são enviadas em texto decimal exato ao adaptador Python.

## Segurança e falhas

As requisições usam caminhos fixos da mesma origem, Bearer em Authorization,
sem cookies, referrer, redirecionamento ou cache persistente. O usuário não pode
configurar URLs de backend pelo navegador. React escapa o conteúdo do inventário,
DNS, certificados e cabeçalhos; não há HTML remoto interpretado ou links remotos
extraídos de resultados. A CSP de `/ui/` permite scripts, estilos e conexões da
mesma origem, proíbe objetos, base e framing; os assets não usam CDNs nem fontes
externas. A documentação Swagger da M07 conserva seu mecanismo próprio.

HTML/JS/CSS da interface são públicos para clientes admitidos pela política de
acesso local, mas nenhuma informação operacional é embutida neles. A API
continua autenticando todas as consultas privadas e autorizando cada destino.
Os limites globais também contam requisições de assets; não há polling ou retry
automático. POSTs não se repetem após falha; duplo envio da mesma ação é impedido
no componente e a exclusão global de operações continua no backend.

Consultas têm espera de 15 s, traceroute até 65 s e monitoramento até 150 s.
Abortar a espera no navegador não cancela uma sonda no servidor: ao expirar a
espera, a tela orienta consultar o histórico antes de repetir. Erros 403, 409,
429, 503, 504, autenticação e transporte têm mensagens visíveis, com tentativas
manuais de atualização para leituras. Nenhuma medição é iniciada por navegar.

## Identidade visual

O design segue as referências oficiais (logo e layout fornecidos pela autora).
Os tokens ficam no topo de `src/styles.css`; os componentes usam apenas as
variáveis. Valores extraídos das imagens originais:

| Token | Valor | Uso |
| --- | --- | --- |
| `--bg` | `#EEF2EC` | Fundo principal, inputs |
| `--sidebar` | `#DCE5D9` | Menu lateral, avisos |
| `--surface` | `#FFFFFF` | Cards, tabelas, botão secundário |
| `--text` | `#26352F` | Texto principal (letreiro da logo) |
| `--text-muted` | `#5E6862` | Texto secundário |
| `--accent` | `#BE6D7F` | Ponto da logo, linha do gráfico, indicadores |
| `--accent-strong` / `--accent-hover` | `#AD5C73` / `#974C62` | Botão primário e hover |
| `--accent-text` | `#9A4D64` | Links e estados de atenção em texto |
| `--positive` / `--positive-text` | `#548B76` / `#3F7462` | Indicador e texto de sucesso |
| `--divider` | `#DBE0DA` | Divisores de tabela e listas |

Texto secundário, rosa e verde de texto foram escurecidos só o necessário para
contraste WCAG AA (por exemplo, texto branco sobre o rosa original da
referência teria 3,7:1). A tipografia é DM Sans variável (licença OFL), empacotada
pelo build a partir de `@fontsource-variable/dm-sans`, sem CDN; endereços, MAC,
portas e códigos do motor usam a fonte monoespaçada do sistema. Estados sempre
combinam indicador e texto: sucesso (verde), falha (rosa) e inconclusivo
(círculo vazado). Códigos do motor (`latency`, `new_device`, etc.) aparecem
abaixo do rótulo em português.

Os arquivos da marca derivam de `Logo NetAtlas.png`: o fundo plano foi
convertido em transparência por desmistura de cor (preservando o antialiasing),
sem redesenhar o símbolo. Em `src/assets/brand/` ficam a logo empilhada
(`netatlas-logo.webp`, login), a versão horizontal com símbolo e letreiro
originais (`netatlas-logo-horizontal.png`, sidebar) e o símbolo isolado
(`netatlas-symbol.png`). Em `public/` ficam `favicon.ico` (16/32/48),
`favicon-16x16.png`, `favicon-32x32.png` e `apple-touch-icon.png` (180, fundo
`#EEF1EB`). O Vite publica esses arquivos em `/ui/`. Screenshots de referência
do redesign, com dados sintéticos de teste, estão em
[screenshots/frontend-redesign](screenshots/frontend-redesign/).

## Testes e integração sem rede

```bash
pytest
ruff check .
ruff format --check .
npm --prefix src/netatlas/web run lint
npm --prefix src/netatlas/web run format:check
npm --prefix src/netatlas/web run build
npm --prefix src/netatlas/web test
npm --prefix src/netatlas/web run test:e2e
```

Prepare Chromium previamente com `npx --no-install playwright install chromium`
no diretório web. A instalação de pacotes/navegador é preparação; os checks não
acessam a rede. Para usar um Chromium previamente instalado, defina
`PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH`. O transporte de testes usa o Python do
`.venv`; `NETATLAS_TEST_PYTHON` permite selecionar outro interpretador.

Playwright intercepta todas as requisições do navegador e as entrega por stdio
para um TestClient FastAPI em processo, incluindo os assets de produção e a
CSP real. Os corpos trafegam em base64, então fontes, imagens e ícones chegam
byte a byte. O Chromium não permite rotear a URL especial `favicon.ico`; o teste
confere esse arquivo pela mesma ponte e o decodifica no navegador. Nenhum servidor HTTP é aberto. Sockets INET e resolução DNS do backend
são proibidos; somente socketpair AF_UNIX do event loop é permitido. Chromium
tem resolução desabilitada e tráfego em segundo plano restringido. Recursos de
outra origem são abortados. Fixtures de observação substituem apenas medições
do motor; o SQLite, a autenticação, os adaptadores e as transições de alerta
são reais. Casos específicos de erro/XSS têm respostas controladas no teste.

Axe verifica regras WCAG A/AA/2.1 AA nas telas, inclusive contraste, junto a
fluxos de teclado e largura móvel. Isso não certifica conformidade integral:
leitor de tela real, outros navegadores e interoperabilidade de equipamentos
continuam sendo validações manuais. Evidências e autorrevisão em
[development.md](development.md).
