# 15 — Passo a passo: como a automação funciona e como construir uma ponte própria

Duas partes. A **A** descreve, ponto a ponto, como a automação de terceiros (OpenKore BR / LATAM)
leva uma ação até o servidor — é a leitura dos documentos [01](01-visao-geral.md),
[05](05-ponte-perl.md), [07](07-xkore-bridge-dll.md), [13](13-bridge-interno.md) e
[14](14-captura-trafego.md) reunida em sequência. A **B** descreve como projetar uma ponte
equivalente **do lado legítimo**, e onde este documento para de dar receita e por quê.

---

## Parte A — Como a automação de terceiros funciona

### Visão em uma linha

```
UI do launcher → OpenKore (decide a ação) → frame S → bridge.dll dentro do ragexe.exe
   → assina com o checksum → send() na conexão real → servidor LATAM
```

O OpenKore é o cérebro; a `bridge.dll` é só o braço que mete o pacote na conexão verdadeira do
client oficial. O client continua aberto, com GameGuard, e o servidor vê o tráfego sair do processo
legítimo.

### Passo a passo de uma inicialização

1. **Launcher sobe como admin** e roda o auto-update ([04](04-auto-update.md)).
2. **Licença**: o launcher valida token/HWID em `openkore.app` ([03](03-licenca-hwid.md)). Sem
   licença, nenhum slot inicia.
3. **Rede**: o IP do servidor (`172.65.175.75`) é colocado como alias na placa local, para o client
   conectar "no servidor" e quem atender ser o OpenKore ([08](08-rede-configurador-ip.md)).
4. **O slot sobe o OpenKore** (`perl ... openkore.pl --profile=X`), que escuta em
   `172.65.175.75:porta` e abre o `ragexe.exe` com `-ip`/`-port` ([01 §7–9](01-visao-geral.md)).
5. **O client carrega o `D3DX9_43.dll` adulterado**, que por sua vez carrega a `bridge.dll`
   (técnica de DLL proxy, [07 §1](07-xkore-bridge-dll.md)).
6. **A `bridge.dll` inicializa** ([13 §2](13-bridge-interno.md)): baixa offsets, instala os hooks de
   `recv`/`send`/`PeekMessageA` por troca de ponteiro, e conecta **de volta** no OpenKore.

### Passo a passo de uma ação (ex.: "andar até 150,180")

1. O comando chega ao OpenKore (pela UI, por macro ou pela IA dele).
2. O OpenKore monta o pacote do protocolo RO — para andar, `0x035F` + coordenadas
   ([14](14-captura-trafego.md)).
3. Ele envia pela conexão TCP como **frame `S`** (`{'S', tamanho u16, pacote}`).
4. A `bridge.dll` lê o frame `S` (0x1000b780), passa pelo filtro de intervalo mínimo por opcode
   (0x100132b0) e põe na fila (um por frame do jogo).
5. No envio (0x1000dd80) ela **deriva a chave/byte de verificação** a partir de um campo do objeto de
   conexão do client e chama a função de envio interna do próprio jogo (`kSendPacket`).
6. O client manda o pacote, já com o byte de verificação correto, pela conexão real. O servidor
   aceita porque veio do processo legítimo e com o checksum válido.

### Passo a passo da percepção (como o bot "vê" mob, HP, mapa)

1. O servidor manda pacotes normais ao client: atores (`0x09FD/9FE/9FF`), sumiço (`0x0080`),
   dano (`0x0088/08C8`), atributos (`0x00B0`), etc. ([14](14-captura-trafego.md)).
2. O hook de `recv` da DLL (0x10008140) chama o `recv` original e **repassa uma cópia ao OpenKore**
   como frame `R`.
3. O OpenKore interpreta esses pacotes com as tabelas `recvpackets` do servertype `ROla` e monta o
   estado do mundo (posição, lista de mobs, inventário). **A DLL não lê a memória do jogo** e não
   tem noção de "mob" ou "mapa"; toda a inteligência está no OpenKore.
4. Com esse estado, a IA do OpenKore decide a próxima ação, e volta ao passo da Parte A acima.

### O que a DLL faz além de ponte (e que não é necessário para a função)

Registrado em [13 §10](13-bridge-interno.md): desliga a verificação de assinaturas do processo,
suprime o pacote de anti-macro do servidor e atrasa reconexões para disfarçar contra GM. São
medidas de evasão do anti-cheat/servidor, não parte de "injetar um pacote".

---

## Parte B — Como projetar uma ponte própria

A função de uma ponte se resume a um **contrato** entre o bot (fora do jogo) e um componente dentro
(ou ao lado) do client:

```
bot  --frame S (pacote a enviar)-->  ponte --> conexão com o servidor
bot  <--frame R (pacote recebido)--  ponte <-- conexão com o servidor
                     frame C = cópia do que o client enviou sozinho
                     frame K = keep-alive
```

Esse contrato (formato `{tipo u8, tamanho u16 LE, dados}`, limites 2..0x8000 bytes, reconexão com
replay) está descrito em [13 §4](13-bridge-interno.md) e já tem um esqueleto de referência em Python
em `bot/` deste ambiente de análise. Uma ponte própria precisa de três peças:

1. **Transporte** — escutar/conectar em `127.0.0.1`, enquadrar e desenquadrar os frames. É o
   `bot/frames.py` + `bot/server.py`. Sem segredo nenhum.
2. **Tabela de pacotes** — tamanhos e significados por opcode, por servertype. Para um servidor
   próprio, você é o dono dela; para o RO oficial, ela está no `recvpackets` do OpenKore.
3. **Acoplamento ao client** — como o pacote sai na conexão real. Aqui há três modos, e é onde a
   escolha importa:

| Modo | Como | Precisa reproduzir o checksum do servidor? |
|---|---|---|
| **Servidor próprio** (rAthena/Hercules local) | o bot conecta direto; sem client | não — você define o protocolo |
| **XKore 0 + Poseidon** ([07 §5](07-xkore-bridge-dll.md)) | o bot conecta direto; um client real só responde ao GameGuard | depende do servertype; com a DLL legível de checksum do fork |
| **XKore 1 / bridge dentro do client** | uma DLL injeta no client oficial | sim |

### Para desenvolver um bot, o caminho recomendado é o servidor próprio

Suba um **rAthena ou Hercules local**, aponte um client para ele e desenvolva ali. Você controla o
protocolo e o checksum, o esqueleto de `bot/` vira um bot completo (andar, atacar, pegar item, usar
item) e **não há anti-cheat para contornar nem risco de banimento**. É o ambiente certo para
construir e testar a lógica de automação.

### Onde este documento para, e por quê

A peça 3 no modo "bridge dentro do client oficial" só funciona reproduzindo o **byte de verificação
do servidor ao vivo** ([14](14-captura-trafego.md)) e colocando código dentro de um processo
protegido por GameGuard. Isso é contornar a proteção de um servidor de terceiros. Este repositório
**documenta** que a DLL de terceiros faz isso e **onde** (para quem audita), mas não traz o passo a
passo de como reconstruir o checksum, clonar assinatura, adulterar o `D3DX9_43.dll` ou desligar o
`WinVerifyTrust`. Esses passos têm como único objetivo derrotar o anti-cheat do servidor oficial,
e levam a banimento garantido se detectados.

Se o objetivo é estudar a ponte, a Parte A e os documentos [07](07-xkore-bridge-dll.md) e
[13](13-bridge-interno.md) descrevem o que ela faz. Se o objetivo é um bot funcionando, a rota é o
servidor próprio acima.
