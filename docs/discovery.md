# Network Discovery (M02)

## Uso e escopo

Linux é a plataforma desta etapa. `devices` lê `ip -j neigh show`, sem enviar
sondas; se `ip` falhar, lê `/proc/net/arp` para IPv4 com estado `UNKNOWN`.
Não há fallback IPv6 passivo nesse caso. `--cached` lê apenas o inventário salvo.
Uma entrada `REACHABLE` com MAC
unicast atualiza `last_seen`; entradas `STALE`, `INCOMPLETE` e outras são exibidas
como cache, mas não contam como observação atual. Entradas `UNKNOWN` do fallback
também não atualizam `last_seen`. A ausência de uma entrada não
prova que o dispositivo não existe.

```bash
netatlas discovery devices
netatlas discovery devices --cached
netatlas discovery scan 192.0.2.8/30 --interface eth0 --authorized
netatlas discovery scan 2001:db8::/126 --interface eth0 --authorized
```

Os endereços acima são exemplos documentais, não alvos a sondar. O operador deve
substituí-los por um trecho próprio ou explicitamente autorizado. `scan` exige
rede CIDR exata, interface local ativa com endereço da mesma família e prefixo
que contenha toda a rede solicitada. O limite é 32 endereços IPv4 ou 16 IPv6,
com um único alvo por endereço da rede (exceto o próprio endereço local).
Há no máximo uma varredura por interface e por arquivo de estado a cada 60
segundos, mesmo que a rede solicitada mude. `--interval` varia de 0,2 a 5 s e
`--timeout` de 1 a 3 s.
O padrão é 0,2 s e 1 s. Os limites são aplicados antes de enviar tráfego;
o tempo total também é limitado pelo timeout de cada processo.

Em IPv4, `arping` envia um ARP Request por destino e aguarda a resposta. Ele
precisa da capacidade `CAP_NET_RAW`; o NetAtlas não eleva privilégios. Em IPv6,
`ndisc6` envia um Neighbor Solicitation por endereço e espera um Neighbor
Advertisement. Consulte os manuais de [arping](https://man.archlinux.org/man/core/iputils/arping.8.en)
e [ndisc6](https://man.archlinux.org/man/ndisc6.8.en) para opções e permissões.
Ambos são ferramentas externas opcionais: uma ausência ou falha
é relatada claramente. A varredura IPv6 exige uma faixa pequena de endereços
conhecidos; não percorre um `/64`. Não há descoberta entre sub-redes, nem
varredura de portas, DNS, SNMP ou classificação de risco.

## Inventário e exportação

O JSON impresso pela CLI inclui observações com IP/MAC, dispositivos novos e
alterações de associação IP/MAC. Para exportar, redirecione a saída para um
arquivo sob seu controle: `netatlas discovery devices > inventario.json`.
O inventário persistente fica em `$XDG_STATE_HOME/netatlas/devices.json` ou
`~/.local/state/netatlas/devices.json`; `--state-file` permite escolher outro
caminho. O diretório é criado com modo 0700 e o arquivo com 0600. O inventário
guarda interface, MAC, IPs associados, primeira e última observação em UTC,
fabricante estimado e indicação de MAC administrado localmente. O registro de
varredura fica no mesmo arquivo. Reassociação de IP a outro MAC e novo IP
associado a MAC conhecido aparecem em `changed_associations`; nenhuma mudança
é classificada automaticamente como maliciosa. Um MAC local pode ser aleatório,
de VM ou administrado manualmente. Os dados locais são sensíveis e devem ser
retidos e compartilhados segundo a política do operador.

`--oui-file` aceita um CSV local com colunas `Assignment,Organization Name`
(formato MA-L de 24 bits) ou `oui,vendor`. A consulta usa apenas os três
primeiros octetos de MAC global. Se não houver correspondência, ou se o MAC for
administrado localmente, `manufacturer` é `null`. O nome é uma estimativa do
registrante do prefixo, não prova o fabricante nem a identidade do equipamento.
O NetAtlas não baixa a base OUI nem a inclui no pacote. Arquivos maiores que
10 MB são recusados.

## Fundamentos

**Ethernet** transmite quadros com MAC de origem e destino, tipo de protocolo,
dados e uma sequência de verificação (**FCS**, calculada por **CRC**). O CRC
detecta muitos erros de transmissão; não autentica o remetente. Endereços MAC
são identificadores da interface no enlace e podem ser alterados ou aleatórios.
Um **switch** aprende MAC de origem por porta em sua tabela MAC e encaminha
unicast conhecido à porta correspondente. Destino desconhecido e broadcast são
replicados às demais portas da mesma VLAN. O **domínio de broadcast** é a área
onde esses quadros podem chegar; switches e VLANs o delimitam, roteadores o
separam.

No IPv4, **ARP Request** pergunta qual MAC possui um IP local e geralmente usa
broadcast Ethernet; **ARP Reply** informa a associação. **DHCP** atribui ou
renova configuração IP, frequentemente com difusão na fase inicial, e pode
explicar mudanças legítimas de IP. No IPv6, **NDP** usa ICMPv6 Neighbor
Solicitation/Advertisement e multicast de nó solicitado para resolução de
vizinhos; IPv6 não usa broadcast. A tabela de vizinhança do sistema contém
associações aprendidas e estados de alcance, não um inventário completo.

## Conferência em rede autorizada

Compare a saída passiva com `ip -j neigh show`. Em um laboratório próprio,
capture durante uma varredura curta com `tcpdump -i INTERFACE -n -e 'arp or icmp6'`
ou use os filtros de exibição `arp` e `icmpv6` no Wireshark. Procure um Request
e um Reply por alvo IPv4, ou Neighbor Solicitation e Neighbor Advertisement
por alvo IPv6. Captura pode exigir permissões adicionais; use os privilégios
mínimos necessários. Não salve PCAPs reais no repositório. A captura pode mostrar
tráfego de outros processos, respostas ausentes ou proxy ARP/NDP; os resultados
não representam todos os dispositivos da rede.

O laboratório offline [switch_crc.py](../labs/switch_crc.py) demonstra
aprendizado de MAC, flood de destino desconhecido e CRC sem enviar quadros.
