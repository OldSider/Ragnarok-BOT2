# 13 — Interior do `bridge.dll` (análise estática)

Aprofunda o [07](07-xkore-bridge-dll.md), que descreveu o `bridge.dll` por fora e pelos comentários
do fork. Aqui o conteúdo vem de **ler o código desempacotado**.

- Binário: `bridge.dll`, x86, 4.966.952 bytes, SHA-256 `7fb81000d077a02dc5b90983d40238068f8700d360ca9c0d026bd998b184dd51` (o mesmo de [`hashes.sha256`](../hashes.sha256)).
- Base 0x10000000. Endereços são VA no dump desempacotado.
- Método: desempacotamento estático do VMProtect, mais emulação com Unicorn (só CPU) dos stubs de
  import para reconstruir a IAT. **A DLL não foi executada.** Nada aqui foi provado em runtime.
- Marcação: sem aviso = lido no código. **(hipótese)** = não verificado.

## 1. Proteção: o que abriu

VMProtect 3.x. A lógica de negócio é x86 compilado (MSVC, C++) e ficou legível depois do
desempacotamento. Os imports passam por stubs em `.vmp0`; a IAT foi reconstruída (206 entradas,
9 DLLs, tabela do loader em RVA 0x40b725). Continuam protegidos: `DLLInit` (0x100059c0), 0x10006310,
0x10006380, parte de 0x10010ae0 (assinatura da licença) e os stubs 0x1001a440.

## 2. Inicialização

`DLLInit` não participa da lógica legível (é um `call` para código protegido). `DllMain`
(0x100059e0) cria a thread 0x100023e0, que: guarda de execução única → altera `WinVerifyTrust`
(§10) → logger → linha de comando (0x10002ea0) → licença (0x1000e750) → offsets (0x10011680) →
`KoreBridge` conecta → hooks → watchdog.

## 3. Hooks

Não há patch de código do jogo: a DLL troca **ponteiros** em slots de dados (0x10007770), com
`VirtualProtect`. Os endereços dos slots vêm do servidor de offsets.

| Slot | Detour | O que faz |
|---|---|---|
| `kRecvSlot` | 0x10008140 | chama o `recv` original, inspeciona o buffer, repassa como frame `R` |
| `kSendSlot` | 0x100084c0 | chama o `send` original, repassa uma cópia dos bytes |
| `kPeekMessageSlot` | 0x100080f0 | tick por frame: esvazia a fila de envio e roda o autologin |

## 4. Protocolo DLL ⇄ OpenKore (correções ao [07](07-xkore-bridge-dll.md))

O documento 07 se baseia nos comentários do fork. No binário:

| Documento 07 | Lido no binário (0x1000b780) |
|---|---|
| `R` Kore → DLL injeta pacote no client | de `S/C/K/R/X` recebidos, **só `S` é processado**; `R` e `X` são ignorados |
| `X` nos dois sentidos (OverlayPanel) | `X` recebido é ignorado; não identifiquei emissão de `X` |
| `S` DLL → Kore, Kore decide se envia | o `send` original é chamado **antes**; o Kore recebe só a cópia `C` |
| a DLL tem seed e contador do checksum | a DLL deriva uma chave de um campo do objeto de conexão e chama a função de envio do próprio client (§5); não achei contador próprio nesse caminho |

Reconexão a cada 5 s, reenviando o buffer da sessão. Watchdog de socket (0x1000c170): `K` após
9999 ms sem leitura, reconecta em 30000 ms. Sem autenticação nem cifra própria.

## 5. Envio de pacotes

Caminho: frame `S` → filtro (0x100132b0, intervalo mínimo por opcode) → fila → envio (0x1000dd80).

**Verificação de assinatura** (0x10005c40, no primeiro envio): procura em `kSendPacket` os bytes
`and eax,3`, divisor `0xFFFFFFFB`, `lea eax,[ecx+0x9E3779B9]`, `mov ecx,0x10A860C1` e um `call` para
`kKeyModuloHelper`. Se não bater, registra `[SIG]` e **descarta todo envio**. É a proteção contra
offsets velhos.

**Chave e chamada** (disasm 0x1000ddcc–0x1000df0b):

```
seed   = u32 em conexao+0x88
r1     = (((seed + 0x9E3779B9) mod 2^32) * 0x10A860C1) mod 0xFFFFFFFB
r(i+1) = (r(i) * 0x10A860C1) mod 0xFFFFFFFB        i = 1..7
k[i-1] = (r(i) >> 16) & 0xFF                       8 bytes
kXorBlock(k, copia, len, copia)
kSendPacket(this=conexao, k[0], copia,len, copia,len, copia,len, copia,len)   # 9 args + this
```

A fórmula foi lida do disassembly, não executada. Confira contra uma captura antes de confiar.

## 6. Ações e percepção

A DLL **não tem rotina de "andar" ou "atacar"** e não lê atores da memória. Ações são pacotes
prontos vindos em `S`; mapa, mobs e itens são deduzidos pelo OpenKore a partir de `R`. Os opcodes
reais estão confirmados em [14](14-captura-trafego.md).

## 7. Offsets

`POST https://offsets.openkore.app/offsets`, resposta assinada com RSA-2048/SHA-256 (0x10005f40).
A lista de nomes aplicada por 0x10010ff0 é o que uma implementação própria precisaria localizar no
`Ragexe.exe`: slots de hook (`kRecvSlot`, `kSendSlot`, `kPeekMessageSlot`), envio (`kSendPacket`,
`kKeyModuloHelper`, `kXorBlock`), conexão (`kCragConnectionGetter`, `kCragConnectionObject`,
`kRecvQueuePush`), login/UI e conta. **Os valores não estão no binário** e nenhum pedido foi feito.

## 8. Autologin

`-autologin usuario senha otpSeed pin` (0x100138b0), máquina de estados 0x100158a0, via mensagens
internas do modo de login. OTP: TOTP padrão (0x10018110). PIN: pacote `0x08B8` (0x10016862).
Personagem: `0x0066` (0x10016fb0). O pacote de login em si é montado pelo client.

## 9. Licença e log

`openkore.app` (`/api/license/check`, `/api/license/login`, 0x1000f420); token em
`%LOCALAPPDATA%\openkorebr\` (DPAPI); revalida a cada 300000 ms. Log em `bridge.log` na pasta do
módulo: **contém PIN em claro e código OTP**.

## 10. Comportamentos que não devem ser reaproveitados

Registrados para auditoria; este documento não os detalha como receita.

| Comportamento | Endereço |
|---|---|
| Desliga a verificação de assinaturas do processo (`WinVerifyTrust`) | 0x10002464 |
| Suprime o pacote de anti-macro do servidor (`0x0BC7` → `0x018B`) | 0x1000821c |
| Atraso aleatório na reconexão, rotulado "anti-DC de GM" | 0x100156c0 |

## 11. O que falta para uma implementação própria

| Item | Situação |
|---|---|
| Valores dos offsets para o `Ragexe.exe` atual | **desconhecidos**; `Ragexe.exe` (Themida) não analisado |
| Confirmação da fórmula da chave e do byte de verificação | só estática (ver [14](14-captura-trafego.md)) |
| Comportamento em runtime | não observado ([12](12-analise-dinamica.md)) |
