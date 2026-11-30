# 17 - Checksum LATAM: ABI, vetores e estado do modelo

Fecha a lacuna do [07 §4](07-xkore-bridge-dll.md), do [13 §5](13-bridge-interno.md) e do
[14](14-captura-trafego.md): o byte de verificação que o servidor exige em cada pacote.

O que já estava documentado era o **comportamento** (todo envio tem um byte a mais, o valor
depende de seed e contador). O que faltava era o **contrato exato** da DLL legível e uma
verificação numérica do modelo que o `rbridge` mantém. É o que este documento registra.

> Nada aqui foi obtido executando o `Ragexe.exe` nem a `bridge.dll` protegida. A DLL usada é a
> `plugins/bridge/LatamChecksum.dll` (9 KB, sem imports), chamada por P/Invoke em um processo
> de 32 bits. É a mesma peça que o fork usa no modo XKore 0.

## 1. ABI confirmada

A `LatamChecksumPerl.dll` (2,5 KB) é uma camada de thunk de 87 bytes. O desmonte dela mostra a
ordem dos argumentos e o tipo de retorno:

```c
uint64_t GetSeed(const void *data, int len);

uint8_t CalculateChecksum(const void *data, int len, uint32_t counter,
                          uint32_t seedLow, uint32_t seedHigh);
```

- `GetSeed` devolve 64 bits em `EDX:EAX`.
- `CalculateChecksum` devolve o byte em `AL` (o thunk faz `movzx eax, al`).
- Chamada `__cdecl`; a `LatamChecksum.dll` não importa nenhuma função — é aritmética pura.

O `bridge.dll` de 113 KB (build de plugin, não a de 4,9 MB) expõe os mesmos cálculos como
`OkbrAdopt`, `OkbrSign`, `OkbrReset`, `OkbrReady`, `OkbrCounter` e `OkbrSelfTest`. O
`BridgeSession.pm` confirma o ciclo: adota o `0B1C` de 3 bytes como semente, assina cada pacote
acrescentando 1 byte e incrementa o contador.

## 2. Vetores reais

Chamando a DLL nativamente (host 32 bits), com o mesmo payload e a mesma seed:

| Entrada | `GetSeed` |
|---|---|
| vazio | `CF1D300C60A1CAFB` |
| `00 00 00` | `BB1A15F5F7C7DCD7` |
| `1C 0B 00` (o `0B1C`) | `A7140CF06E4D8813` |
| `01 02 03` | `567322440AFD79DF` |
| `61 62 63` | `0CF0A8A88AC1579D` |

O `GetSeed` **não é** XXH64, XXH3 nem MurmurHash64A — os três foram comparados e divergem.
É um hash de 64 bits com constantes próprias.

Para `CalculateChecksum`, com a seed `A7140CF06E4D8813`:

| Payload | Contador | Byte |
|---|---|---|
| `1C 0B 00` | 0 | `8B` |
| `1C 0B 00` | 1 | `5B` |
| `1C 0B 00` | 2 | `BF` |
| `00 00 00` | 0 | `1A` |
| `72 00 00 00` | 0 | `EE` |
| `5F 03 16 93 00` | 0 | `55` |
| `5F 03 16 93 00` | 1 | `7C` |

## 3. Duas rotas, escolhidas pela seed

O desmonte de `0x10002D98` mostra um teste antes de qualquer cálculo:

```
0x10002DB1  test bl, 0x0F          ; bl = seedLow
0x10002DB4  je   0x10002E43        ; seed alinhada -> caminho curto
             (seed não alinhada -> caminho longo, 0x10002DBA)
```

Como a seed real vem do `0B1C`, o caminho usado depende do ping da sessão. Na amostra
capturada (`A7140CF06E4D8813`), `seedLow & 0xF == 3`, então o caminho longo foi o usado —
e é o que precisa ser modelado para cobrir a maioria dos casos.

| Rota | Endereço | Primitivas |
|---|---|---|
| Curta | `0x10002E43` | `XXH64(data, seed)` + mixer de 64 bits |
| Longa | `0x10002DBA` | hash custom de `0x1000107F` sobre o contador + `XXH32(data, seedLow)` + mixer |

### O que já está identificado na rota longa

- `0x10002452` é **XXH32**. Prova: chamado com `("", 0, 0)` devolve `0x02CC5D05`, o valor
  canônico do XXH32 para string vazia.
- `0x10002452` recebe `(data, len, seedLow)` — argumentos lidos na entrada da função durante a
  emulação do caminho longo.
- `0x1000107F` recebe `(&counter, 4, seedLow, seedHigh)` e devolve 64 bits. É um hash custom:
  com `counter=0` e `seedLow=0x6E4D8813` devolve `0x833AC43A2A6BABF8`, que não bate com
  XXH64, XXH3 nem Murmur64A. As constantes (`0x8BB84B93`, `0x4B33A62E`, `0xD433D4A3`,
  `0x962EACC9`…) também não são de um hash conhecido. **É o que falta portar.**
  Confirmado que ele lê os 4 bytes do contador: variando `0..2` a saída muda
  (`833AC43A…`, `F0CBA2B4…`, `5CC41E2B…`), então é hash de `(4 bytes, seed64)`, não um
  keystream só da seed.
- O mixer final (`0x10002DE3`–`0x10002E42`) usa o par `0xAAAAAAAA`/`0xAAAAAAAB` (recíproco de 3
  em 32 bits) e um dobramento `h - (h >> 16) - (h >> 8)` para chegar ao byte.

## 4. Verificação do modelo que existe

O `rbridge` mantém um modelo em Python (`src/latam_checksum.py`) derivado do desmonte. Ele foi
comparado com **234 vetores** capturados da DLL: 9 de `GetSeed` e 225 de `CalculateChecksum`
(nove payloads × contadores `0/1/2/255/4095` × cinco seeds, alinhadas e não alinhadas).

```
python tools/verify_checksum_model.py
ok      : 135
BAD     : 0
PENDENTE: 99   (90 do caminho longo + 9 de GetSeed)
```

- **135/135** dos vetores do caminho curto batem byte a byte.
- **0 divergências** no que o modelo cobre.
- **99 pendentes**: o caminho longo (o caso comum) e o `GetSeed` ainda não estão modelados.

O processo também revelou um bug no próprio modelo: a tabela de primos do `xxh32` estava com
P3/P4/P5 trocados. O caminho curto usa XXH64, então os 135 acertos não eram afetados; a correção
foi validada contra a biblioteca `xxhash` (0 divergências em 160 combinações de tamanho e seed).

## 5. O que isso muda na leitura dos outros documentos

- [07 §4](07-xkore-bridge-dll.md) descreve o checksum como "CRC8 no upstream" e "DLL de 9 KB".
  Confirmado: a DLL de 9 KB não é CRC8, é hash de 64 bits com seed e contador.
- [13 §5](13-bridge-interno.md) descreve a chave derivada de `conexão+0x88` e a chamada a
  `kSendPacket`. Isso é o caminho da **bridge de 4,9 MB**: ela não calcula o byte, ela chama a
  função de envio do próprio cliente. O cálculo do byte é interno ao cliente.
- [14](14-captura-trafego.md) observou "1 byte a mais" em todo envio. É exatamente o byte que a
  `CalculateChecksum` devolve.

## 6. Observações do log da bridge (build de 29/11)

O `bridge.log` da pasta do jogo, em uma execução real, mostra o ciclo do agente:

```
[ARG] cmdline: Ragexe.exe 1rag1 -ip 127.0.0.1 -port 6900
auth: licenca OK (usuario )
offsets: aplicados (build 3A73F7A386CE8015146118901DACFFBC)
[ SEND] Packet gap: 0 ms - limite: 1 pacote por frame do jogo
[FILTER] sessao: 0 enviados | barrados: 0 rajada, 0 cadencia | por opcode
Replaying 15892 bytes of the current session
```

Confirma o que o [13](13-bridge-interno.md) diz: offsets por build, um pacote por frame, filtro
de cadência e replay no reconnect. O checksum não aparece no log porque quem assina é o cliente.

No fork, o handler do `0BC7` foi renomeado para `latam_detector_result` — é o veredito do
servidor sobre a sessão, não o resultado do checksum.

## 7. Build nova da `bridge.dll`

A build analisada nos documentos [07](07-xkore-bridge-dll.md) e [13](13-bridge-interno.md) é a de
2026-11-27 (`7fb81000…`, 4.966.952 bytes). Em 2026-11-29 18:23 o launcher instalou outra:

| Arquivo | Tamanho | SHA-256 |
|---|---|---|
| `bridge.dll` (29/11) | 4.966.440 | `9DFC7ADBCE35B40503EF2FD8D491C52E27EE67BD8549A8690C87D3136DC6BF67` |
| `D3DX9_43.dll` (29/11) | 1.993.216 | `7F62D1A66CE0C9044140387CED8C1FD285498CD0A3370E0A8AFE7ECC78054538` |

As seções e a proteção são as mesmas (`.vmp0/1/2`, VMProtect). O `D3DX9_43.dll` continua com a
importação extra `bridge.dll!DLLInit` e sem assinatura válida.

## 8. Próximo passo

1. Portar `0x1000107F` (hash de 64 bits do contador) para o modelo — é a única peça que falta
   para o caminho longo.
2. Regerar os vetores com `tools/dump_checksum_vectors.ps1` (PowerShell 32 bits) e rodar
   `tools/verify_checksum_model.py` até `PENDENTE: 0`.
3. Só então vale escrever a versão em C para o `rbridge`; antes disso, a DLL de 9 KB continua
   sendo a referência executável.

Os vetores e o verificador estão em [`rbridge/test`](../../rbridge/test) e
[`rbridge/tools`](../../rbridge/tools); a análise completa, em
[`rbridge/docs/checksum.md`](../../rbridge/docs/checksum.md).
