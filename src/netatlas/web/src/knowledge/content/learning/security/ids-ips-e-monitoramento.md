---
title: IDS, IPS e monitoramento de eventos
summary: Como detectar e responder a incidentes na rede — IDS e IPS, detecção por assinatura e por anomalia, falsos positivos, registros, linha de base e o papel de inventário e alertas.
order: 7
level: Intermediário
keywords:
  [
    ids,
    ips,
    intrusion detection,
    intrusion prevention,
    detecção de intrusão,
    prevenção,
    assinatura,
    signature,
    anomalia,
    anomaly,
    falso positivo,
    false positive,
    siem,
    log,
    registro,
    monitoramento,
    monitoring,
    linha de base,
    baseline,
    alerta,
    alert,
    netflow,
    inventário,
  ]
protocols: [tcp, udp, dns, arp]
labs: [firewall]
tools: [monitoring, alerts, history, devices, packets]
refs: [nist-800-94, nist-800-41, cartilha-certbr, wireshark-ug]
---

## Por que monitorar

Prevenção falha em algum momento: uma senha vaza, uma atualização atrasa, um usuário clica num anexo. **Detectar** rapidamente e **responder** é o que limita o dano. Monitoramento também serve para operação: perceber quedas e lentidão antes dos usuários.

## IDS e IPS

|                         | IDS (detecção)                                      | IPS (prevenção)                                    |
| ----------------------- | --------------------------------------------------- | -------------------------------------------------- |
| Posição                 | Recebe uma cópia do tráfego (porta espelho, sensor) | No caminho do tráfego (em linha)                   |
| Ação                    | Gera alertas                                        | Bloqueia o tráfego suspeito em tempo real          |
| Risco de falso positivo | Alerta indevido                                     | Bloqueia tráfego legítimo                          |
| Impacto em falha        | Nenhum no tráfego                                   | Pode interromper a rede se não houver contingência |

Também há sistemas no **host** (HIDS), que observam registros, arquivos e processos de cada máquina.

## Como detectam

| Método     | Ideia                                            | Forças                          | Fraquezas                                               |
| ---------- | ------------------------------------------------ | ------------------------------- | ------------------------------------------------------- |
| Assinatura | Compara com padrões de ataques conhecidos        | Preciso para ameaças conhecidas | Não detecta o desconhecido; precisa de atualização      |
| Anomalia   | Compara com o comportamento normal aprendido     | Pode detectar o inédito         | Mais falsos positivos; exige linha de base de qualidade |
| Política   | Alerta quando regras da organização são violadas | Simples e claro                 | Depende de políticas bem definidas                      |

Tráfego cifrado limita a inspeção de conteúdo; os sensores passam a depender de metadados (endereços, portas, volumes, tempos, nomes consultados no DNS).

## Falsos positivos e falsos negativos

- **Falso positivo:** alerta para algo legítimo. Em excesso, causa fadiga e alertas reais são ignorados.
- **Falso negativo:** ataque que não gera alerta. Mais perigoso, porque é invisível.

Ajustar regras ao ambiente é trabalho contínuo. Um alerta é uma **hipótese a investigar**, não uma conclusão: "dispositivo novo na rede" pode ser o notebook de um visitante autorizado.

## Fontes de dados

| Fonte                            | O que revela                                         |
| -------------------------------- | ---------------------------------------------------- |
| Registros de firewall            | Conexões permitidas e negadas                        |
| Registros de DNS                 | Nomes consultados; domínios suspeitos                |
| Concessões de DHCP e tabelas ARP | Que dispositivos estiveram na rede e quando          |
| Fluxos (NetFlow, IPFIX)          | Quem falou com quem, quanto e quando                 |
| Capturas de pacotes              | O conteúdo detalhado, quando necessário e autorizado |
| Registros de autenticação        | Logins bem-sucedidos e falhos                        |

Ferramentas de correlação (SIEM) reúnem essas fontes, e relógios sincronizados (NTP) são indispensáveis para correlacionar eventos.

## Linha de base

Detectar o anormal exige conhecer o normal: volumes típicos por horário, serviços acessados, dispositivos presentes, latências habituais. Monitoramento contínuo e histórico permitem construir essa linha de base.

## Privacidade e autorização

Capturar e analisar tráfego envolve dados pessoais. Deve ser feito apenas em redes próprias ou autorizadas, com finalidade definida, guardando o mínimo necessário e protegendo as capturas. Arquivos de captura não devem ser compartilhados sem cuidado.

## Aplicação no NetAtlas

O NetAtlas não é um IDS, mas oferece peças de monitoramento:

- **Monitoramento** executa ciclos sob demanda de disponibilidade, latência e interfaces, e guarda amostras.
- **Alertas** lista condições abertas pelas políticas do monitor e eventos como dispositivos novos — que são eventos, não ameaças confirmadas.
- **Histórico** mantém diagnósticos e análises anteriores para comparação.
- **Dispositivos** mostra o inventário passivo observado.
- **Análise de pacotes** resume um arquivo PCAP fornecido pelo operador.

## Perguntas de revisão

Q: Qual a principal diferença entre IDS e IPS?
A: O IDS observa uma cópia do tráfego e alerta; o IPS fica no caminho e pode bloquear.

Q: Por que a detecção por anomalia precisa de linha de base?
A: Porque só identifica desvios em relação ao comportamento considerado normal.

Q: Um alerta de dispositivo novo prova uma intrusão?
A: Não. É um evento a investigar; pode ser um dispositivo legítimo.
