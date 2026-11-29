# 16 — Cadeia de execução: como as ações saem de forma automática

Confirmado em execução (2026-11-29) com o bot farmando no servidor LATAM. Responde a uma dúvida
comum: *"quais processos ele gera para agir sozinho?"* — e a resposta é que **ele não gera um
processo por ação**. A automação é uma árvore pequena e fixa de processos; as ações saem de um laço
interno de um único processo Perl.

## 1. Árvore de processos (do SO)

```
explorer / launcher
  └─ KoreLauncher.exe        UI WPF+WebView2, roda como Administrador
       └─ perl.exe           OpenKore: o "cérebro"; laço de IA e pilha de rede
            └─ cmd.exe        efêmero: system("cmd /c ragexe ...") — encerra logo
                 └─ Ragexe.exe   client oficial + D3DX9_43.dll + bridge.dll (dezenas de threads)
```

- Observado: `KoreLauncher.exe` → `perl.exe` (filho direto), e `Ragexe.exe` com o pai apontando para
  um `cmd.exe` já encerrado — coerente com `launchClient()` abrindo o jogo via
  `system("cmd /c ...")` ([06](06-fork-openkore.md)).
- As linhas de comando dos processos elevados não são legíveis por um shell comum; são conhecidas
  pelo log do OpenKore ([01](01-visao-geral.md)).
- **Nenhum processo novo nasce por ação.** Andar, atacar e coletar não criam processos: são pacotes
  emitidos pelo `perl.exe` que já está rodando.

## 2. Pipeline de uma ação automática (dentro do `perl.exe`)

Quando a IA está em modo automático (`AI configurada para o modo automático`), um **laço** roda a
cada tick e decide a próxima ação a partir do estado do mundo. Esse estado foi montado a partir dos
pacotes `R` que a `bridge.dll` repassou ([07](07-xkore-bridge-dll.md), [13 §3](13-bridge-interno.md)).

```
   recv do jogo ─► bridge.dll ─frame R─► OpenKore monta o estado (atores, mapa, HP, itens)
                                             │
                                   ┌─────────▼─────────┐
                                   │  laço de IA        │  (AI/CoreLogic no perl.exe)
                                   │  escolhe a ação    │  ex.: "atacar o mob mais próximo"
                                   └─────────┬─────────┘
                                             │  monta o pacote do protocolo (Network::Send)
                                             │  ex.: ataque 0x0437 / andar 0x035F / coletar 0x0362
                                             ▼
                              frame S ─► bridge.dll ─► assina + kSendPacket ─► socket real ─► servidor
```

Visto no log desta execução, nessa ordem:

1. `Calculando rota aleatória para: Floresta de Payon (8) (pay_fild08): 218, 93` — a IA escolhe um
   destino e a tarefa de rota (`Task::Route`) gera os pacotes de andar.
2. `Você está agora atacando Monstro Esporo (0)` — a IA troca para a tarefa de ataque.
3. `Gathering: Esporo de Cogumelo (1)` — após a morte, a IA vai coletar o drop.

Cada uma dessas decisões vira um ou mais pacotes `0x035F`/`0x0437`/`0x0362` ([14](14-captura-trafego.md)),
enviados pelo mesmo caminho de frame `S` → `bridge.dll` → `kSendPacket`.

## 3. Como "ficar automático" é acionado

- A UI/console manda o comando `ai auto` (ou equivalente) pelo canal JSON launcher→OpenKore
  ([05](05-ponte-perl.md)). No log: `AI configurada para o modo manual.` → `... modo automático.`.
- A partir daí o laço age sem novos comandos; a parada é o mesmo canal mandando `ai manual`/`ai off`.
- Plugins carregados moldam o comportamento do laço (`macro`, `AdventureAgency`, `raiseSkill`,
  `reconnect`, etc., [06](06-fork-openkore.md)), mas todos atuam **dentro** do `perl.exe`.

## 4. Resumo

| Pergunta | Resposta |
|---|---|
| Quantos processos a automação usa? | Três que importam: launcher, `perl.exe`, `ragexe.exe` |
| Onde fica a lógica das ações? | No laço de IA do `perl.exe` (OpenKore) |
| Uma ação cria um processo? | Não — vira pacote, enviado pela ponte |
| Como o jogo recebe a ação? | Frame `S` → `bridge.dll` → `kSendPacket` no socket real |
| Como o bot "sabe" o que fazer? | Estado montado dos pacotes `R` repassados pela DLL |
