# 05 — Ponte KoreLauncherLink.pm

Módulo Perl de ~29 KB embutido no `.exe` (*manifest resource* `perl/KoreLauncherLink.pm`). A cópia gravada em `%LOCALAPPDATA%\KoreLauncher\perl\` é idêntica à embutida.

## Carga

```
perl -I src -I src/deps -I %LOCALAPPDATA%\KoreLauncher\perl -MKoreLauncherLink openkore.pl --profile=<perfil>
```

- `-M` carrega o módulo **antes** do `openkore.pl`. Na fase de carga ele só usa módulos do Perl padrão, porque o `BEGIN` do `openkore.pl` precisa rodar antes do XSTools.
- Tudo que depende do OpenKore fica num bloco `INIT`, que roda depois de o `openkore.pl` compilar e antes de ele executar.
- Não é plugin e não toca na pasta do OpenKore (nada em `plugins/` nem em `loadPlugins_list`).

## Transporte

- `IO::Socket::INET` escutando em `127.0.0.1:$ENV{KORE_LAUNCHER_PORT}` (porta livre escolhida pelo launcher), `Listen => 2`, não bloqueante.
- Uma mensagem JSON por linha, nos dois sentidos.
- **Sem autenticação.** Qualquer processo local que descubra a porta pode mandar comandos ao bot.

## Interceptação

- **Console:** envolve `Interface::loadInterface` e, quando a interface nasce, o método `writeOutput`. Tudo que vai para o console (inclusive perguntas e o "Pressione ENTER") é copiado para o launcher.
- **Loop:** um `pump` não bloqueante aceita conexões, lê comandos e manda o estado.

## Protocolo

| Direção | Mensagem | Conteúdo |
|---|---|---|
| kore → launcher | `hello` | `pid` |
| kore → launcher | `log` | `type`, `domain`, `msg` (com *backlog* de 600 linhas) |
| kore → launcher | `status` (a cada 0,5 s) | HP/SP, mapa, posição, nível, rede, IA etc. |
| kore → launcher | Inventário, carrinho, armazém, skills, loja e compra (a cada 1,5 s, só se mudou) | Listas (`send_inventory`, `send_cart`, `send_storage`, `send_skills`, `send_vend`, `send_buyst`) |
| kore → launcher | `grid` | Mapa (`map, w, h, data`) |
| kore → launcher | `chat` | Chat separado (PM, grupo, clã, público), até 300 mensagens |
| kore → launcher | `rec` | Eventos do gravador de macros |
| kore → launcher | `bye` | O Kore está saindo |
| launcher → kore | `cmd {line}` | Linha de comando do OpenKore |
| launcher → kore | `grid`, `inv` | Pede dados agora |
| launcher → kore | `rec {on}` | Liga ou desliga o gravador |

## Execução de comandos

```perl
if ($t eq 'cmd') {
    # remove \r\n; coloca na fila de entrada do console
    push @{$interface->{input_lines}}, $line;      # ou Commands::run($line)
}
```

Equivale a digitar o comando no console do OpenKore. A partir daí, quem decide os pacotes de rede é o OpenKore ([07](07-xkore-bridge-dll.md)).

## Gravador de macros

Só observa:
- `npc_talk`, `npc_talk_responses` e `npc_talk_done` (o que o servidor mostra);
- `Network::clientSend/observed`: os pacotes que o **cliente real** enviou, que chegam do `bridge.dll` como frame `C`. É assim que um clique seu num NPC vira passo de macro.
