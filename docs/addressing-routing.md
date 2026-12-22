# M03 — IP Addressing & Routing

## Comandos e formatos

Os cálculos usam apenas `ipaddress` da biblioteca padrão, sem abrir sockets.
Os resultados são JSON, incluindo inteiros exatos para grandes redes IPv6.
Alguns leitores JSON, como JavaScript ao usar `Number`, podem perder precisão
acima de `2**53 - 1`; preserve inteiros grandes ao consumir esses campos.

```bash
netatlas addressing address 192.0.2.130
netatlas addressing address 2001:db8::1
netatlas addressing from-binary 11000000000000000000001010000010
netatlas addressing subnet 192.0.2.130/25
netatlas addressing subnet 2001:db8::/64
netatlas addressing cidr 192.0.2.0/25 192.0.2.128/25
netatlas addressing cidr 192.0.2.0/24 --new-prefix 26
netatlas addressing cidr 192.0.2.0/24 --supernet-prefix 23
netatlas addressing vlsm --network 192.0.2.0/24 --hosts 100 50 10
netatlas routing table
netatlas routing get 192.0.2.10
netatlas routing trace 192.0.2.10 --authorized --max-hops 8
```

Endereços documentais acima ilustram a sintaxe; sondagens exigem um destino
próprio ou explicitamente autorizado. `address` valida IPv4/IPv6 e retorna
representação textual canônica, inteiro decimal, bits e classificações.
`from-binary` aceita exatamente 32 ou 128 bits, sem espaços ou separadores.
Nomes DNS e zonas `%interface` não são aceitos nesses comandos; consultas de
rota e trace exigem IP literal, e `--interface` seleciona a interface.

`subnet` exige prefixo ou máscara IPv4 e normaliza bits de host. Assim,
`192.0.2.130/25` produz rede `192.0.2.128/25`, máscara `255.255.255.128`,
broadcast `192.0.2.255` e 126 hosts convencionais. `ipaddress` também aceita
hostmask IPv4, por exemplo `0.0.0.127` para `/25`. Máscaras não contíguas
são recusadas. Rede, intervalo completo, intervalo de hosts e quantidade são
calculados por aritmética, sem enumerar um `/0` ou `/64`.

O intervalo de hosts segue `ipaddress.hosts()`: IPv4 usual exclui rede e
broadcast; `/31` ponto a ponto inclui os dois endereços e `/32` inclui um.
IPv6 usual exclui o endereço de subnet-router anycast (primeiro endereço);
`/127` inclui ambos e `/128` inclui um. Em IPv6, `broadcast` é sempre `null`;
em IPv4 `/31` e `/32`, também é `null` por não ser aplicável nesta política.
`last_address` em IPv6 significa apenas o maior endereço numérico. Essas
contagens não garantem que todos os endereços possam ser atribuídos em uma
implantação real: protocolos e políticas podem reservar outros endereços.

`cidr` aceita até 256 redes canônicas da mesma família. Agrega intervalos
adjacentes, elimina redes contidas e lista pares sobrepostos, inclusive
duplicatas. Diferente de `subnet`, recusa bits de host para evitar erros de
planejamento. Subdivisão e super-rede exigem uma única rede; a subdivisão tem
limite de 256 saídas. Super-rede pode incluir endereços fora da entrada.

## Planejamento VLSM

VLSM ordena as demandas pelo maior bloco necessário, aloca blocos alinhados
sem sobreposição dentro do pool e preserva `request_index` (índice inicial 0)
para relacionar a saída às entradas. O limite é 256 demandas positivas;
se a soma não couber, toda a operação falha sem plano parcial.

Para IPv4 convencional, somam-se dois endereços à demanda antes de arredondar
para potência de dois; portanto uma demanda de um ou dois hosts usa `/30`.
`--point-to-point` permite `/31` para dois hosts e `/32` para um. A opção deve
ser usada somente se esse modelo fizer sentido para os enlaces planejados.
IPv6 segue a política de hosts descrita acima, com `/127` para dois e `/128`
para um. Planejar pequenos blocos IPv6 por quantidade é um exercício aritmético:
redes com SLAAC geralmente usam `/64`, e o comando não valida um projeto SLAAC.

## Rotas e traceroute

`routing table` consulta `ip -4/-6 -j route show table all` e preserva os campos
do JSON do iproute2: destino, gateway, interface, métrica, protocolo e tabela,
quando informados. `routing get IP [--interface IFACE]` consulta
`ip -4/-6 -j route get IP [oif IFACE]`, aplicando a seleção do kernel para o
contexto atual de origem e regras. Não modela todos os contextos de tráfego
(outra origem, marca, VRF, namespaces ou políticas por transporte). Essas
consultas não enviam sondas. Ferramenta ausente, falta de permissão ou netlink
bloqueado produzem erro claro; não há fallback que finja reproduzir a FIB.

`routing trace` usa o traceroute Linux em UDP, com respostas numéricas e sem
DNS. Não exige elevação de privilégios pelo NetAtlas. A autorização deve cobrir
esse tráfego e o caminho envolvido. O comando aceita até 32 saltos, de uma a
três sondas por salto, timeout de 0,5 a 3 s e intervalo entre sondas de 0,2 a
2 s. Os padrões são 16 saltos, uma sonda, 1 s e 0,2 s. A execução é serializada
com `-N 1`, até 96 sondas por invocação; o timeout total é
`max_hops × queries × (timeout + interval) + 5` segundos. IPv6 link-local exige
`--interface`. Não são feitos testes ativos pelos checks do repositório.

Cada salto traz uma lista de sondas, endereço, RTT em ms e anotação ICMP quando
presente (`!H`, por exemplo). Um `*` gera endereço e RTT `null`. Todos os saltos
podem ficar sem resposta mesmo havendo encaminhamento: filtros, limitação ICMP,
rotas assimétricas e perda podem ocultar respostas. `destination_responded`
indica apenas se um endereço de resposta coincide com o destino. A rota real
pode mudar entre sondas. Traceroute ausente, formato incompatível, erro do
processo ou timeout geram erro; implementações diferentes do traceroute Linux
podem não ser compatíveis. O JSON não transforma silêncio em diagnóstico de falha.

## Fundamentos

**IPv4** usa 32 bits e normalmente é escrito em quatro octetos decimais;
**IPv6** usa 128 bits em grupos hexadecimais, com compressão de zeros. O prefixo
CIDR `/n` indica quantos bits identificam a rede. A máscara tem esses bits em 1
e os restantes em 0. Aplicar AND entre IP e máscara remove os bits de host.
**CIDR** permite agregar rotas por prefixo sem as antigas classes A/B/C;
**VLSM** usa comprimentos de prefixo diferentes segundo a necessidade.

IPv4 privado RFC 1918 cobre `10/8`, `172.16/12` e `192.168/16`; IPv6 ULA usa
`fc00::/7`. Loopback (`127/8`, `::1`) se refere ao próprio host. Link-local
se limita ao enlace. Broadcast IPv4 pode alcançar todos no domínio local;
IPv6 usa multicast e não possui broadcast. Uma classificação não determina
alcançabilidade. Os flags de `ipaddress` são independentes: `is_private` cobre
mais que RFC 1918/ULA, e `is_global` não significa necessariamente unicast
público utilizável. `100.64/10` compartilhado é um exemplo de faixa que não é
nem privada nem global segundo esses flags. Os registros de endereços especiais
e os flags podem variar conforme a versão de Python; o relatório expõe seus
valores sem reduzir tudo a público/privado.

O **gateway** é o próximo salto para destinos fora do enlace. O kernel escolhe
um caminho conforme regras, tabelas, prefixo mais específico e atributos como
métrica. **Encaminhamento** envia o pacote à interface e ao próximo salto
selecionados. A tabela pode conter rotas conectadas, locais, estáticas ou
aprendidas dinamicamente. Roteamento estático é configurado pelo operador;
dinâmico troca informações e recalcula caminhos conforme protocolos e políticas.

**TTL** no IPv4 e **Hop Limit** no IPv6 são reduzidos a cada roteador e impedem
circulação indefinida. Quando chegam a zero, um roteador pode responder com
**ICMP Time Exceeded**. O traceroute explora esse comportamento usando valores
crescentes. Na técnica UDP convencional, o destino pode responder com ICMP
Port Unreachable. O RTT é ida e volta da sonda e da resposta, não o atraso
isolado entre dois roteadores consecutivos.

## Laboratórios e protocolos dinâmicos

Execute `python labs/routing_algorithms.py` para comparar Dijkstra e
Bellman-Ford num grafo sintético. Ambos calculam distância A→C igual a 3 via B;
o nó isolado fica com distância infinita. Dijkstra relaxa arestas a partir do
menor custo conhecido e exige pesos não negativos. OSPF usa uma base de estado
de enlace e cálculo SPF baseado em Dijkstra. Bellman-Ford relaxa as arestas
repetidamente; a ideia de vetor de distância se relaciona ao RIP, que usa
contagem de saltos e 16 como infinito. A simulação é centralizada e não reproduz
anúncios, temporizadores, convergência, áreas OSPF ou prevenção de loops do RIP.

BGP é um protocolo entre sistemas autônomos, baseado em caminho e políticas.
AS_PATH permite detectar loops entre AS; atributos e preferências determinam
a escolha. Ele não calcula simplesmente o caminho de menor peso do laboratório.
Nenhum desses protocolos é implementado ou configurado no produto.

O mesmo laboratório demonstra AND, shifts e máscara IPv4 manualmente. Essas
operações ficam no material didático; o produto usa `ipaddress` como referência.

## Conferência e limites da validação

Compare os cálculos com `ipaddress.ip_network()` e `hosts()` em redes pequenas;
para `/0` e `/64`, compare limites e contagens sem listar todos os endereços.
Compare consultas locais com `ip -4/-6 -j route show table all` e
`ip -4/-6 -j route get IP`. Em rede própria autorizada, compare os saltos com
`traceroute -4 -n -N 1 -m 16 -q 1 -w 1 -z 0.2 IP` (ou `-6`). A consulta
local pode funcionar mesmo sem respostas do trace, pois mede algo diferente.
Fixtures documentais cobrem essas saídas sem tráfego nos checks; as evidências
e os checks executados estão em [development.md](development.md).

Referências: [ipaddress](https://docs.python.org/3.12/library/ipaddress.html),
[ip-route](https://man7.org/linux/man-pages/man8/ip-route.8.html) e
[traceroute Linux](https://man7.org/linux/man-pages/man8/traceroute.8.html).
