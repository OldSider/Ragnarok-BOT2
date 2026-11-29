# 14 — Captura passiva do client puro (LATAM)

Põe à prova os opcodes de [13 §6](13-bridge-interno.md): o que o client oficial realmente envia,
**sem a `bridge.dll`**. É a análise dinâmica de [12](12-analise-dinamica.md) reduzida ao mínimo —
só observar os pacotes, sem tocar no processo do jogo.

## Método

- Client oficial, `Ragexe.exe` e `D3DX9_43.dll` com assinatura válida, `bridge.dll` ausente. Sem
  launcher, sem OpenKore, sem alias de rede.
- Captura com `pktmon` (nativo do Windows, exige admin), filtrada pelo IP do servidor. Começa com o
  personagem já no mapa, para não gravar o login.
- Servidor LATAM observado: `172.65.225.187:22034`. Cerca de 43 s: andar, atacar um mob, poção e
  asa de mosca.
- O `.pcapng` **não vai para o repositório**: tem dados da conta e de outros jogadores.

Reproduzir (num clone do ambiente de análise):

```powershell
# admin; captura
powershell -ExecutionPolicy Bypass -File tools\capture_ro.ps1 -Ip <IP_DO_SERVIDOR>
# ler a linha do tempo e conferir tamanhos
python -m bot.pcap <arquivo>.pcapng <IP>
python -m bot.analise_captura <arquivo>.pcapng <IP>
```

## Envios do client confirmados

| Opcode | Campos após o opcode | Significado | Como foi confirmado |
|---|---|---|---|
| `0x035F` | coordenadas (3 bytes), 1 byte final | andar | destino bate com o `0x0087` do servidor em 13 de 14 cliques |
| `0x0437` | alvo u32, tipo u8, final | ação (tipo 7 = atacar) | resposta de dano com o mesmo alvo |
| `0x0438` | nível u16, skill u16, alvo u32, final | usar skill | nível 1, id 26 (Teleport), em si; disparado pela asa de mosca |
| `0x00A7` | índice u16, alvo u32, final | usar item | coincide com poção (índice 6) e asa de mosca (índice 7) |
| `0x0368` | id u32, final | pedir dados de ator | resposta `0x0ADF`/`0x0A30` com o mesmo id |
| `0x0360` | 4 bytes, final | sincronia **(inferido)** | resposta `0x007F` |
| `0x0B21` | atalho | barra de atalhos **(inferido)** | apareceu ao usar itens |
| `0x007D` | final | mapa carregado **(inferido)** | logo após `0x0091` |
| `0x0447` | final | **(não identificado)** | |

## Achado importante: o byte de verificação

Todo envio termina em **um byte a mais** que o formato conhecido do OpenKore, e esse byte varia
entre pacotes do mesmo tipo. É compatível com o "checksum LATAM" de [07 §4](07-xkore-bridge-dll.md)
e com a chave derivada em [13 §5](13-bridge-interno.md) **(hipótese)** — o algoritmo não foi
reproduzido. É por causa dele que o bot não consegue abrir a própria conexão (XKore 0) sem a DLL ou
sem o servidor de checksum: um pacote com o byte errado derruba a sessão.

Toda a captura se divide sem sobra com a tabela acima, o que dá confiança nos tamanhos.

## Recebidos observados

`0x09FD`/`0x09FE`/`0x09FF` (atores), `0x0080` (ator some), `0x0087` (próprio movimento), `0x0088`
e `0x08C8` (ação/dano), `0x00B0` (atributos), `0x0091` (troca de posição/mapa). A separação completa
depende da tabela `recvpackets` do servertype `ROla`, no fork.

## Não observado

Pegar item (`0x0362`), sentar/levantar, virar (`0x0361`).

## Conclusão para uma implementação própria

Ler e interpretar o tráfego é direto. **Enviar** depende de reproduzir o byte de verificação, que a
DLL protegida guarda — por isso os três modos práticos continuam sendo: usar a DLL (com todos os
riscos de [09](09-riscos-e-recomendacoes.md)), o servidor de checksum local do fork, ou o modo
XKore 0 + Poseidon com a DLL legível de 113 KB ([07 §5](07-xkore-bridge-dll.md)). Para desenvolver
um bot sem risco de banimento, o caminho é um servidor próprio (rAthena/Hercules local), onde as
regras do checksum são suas.
