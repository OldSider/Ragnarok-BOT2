# 01 — Visão geral e fluxo

## Componentes

| Camada | Arquivo(s) | Linguagem | Onde fica |
|---|---|---|---|
| Launcher | `KoreLauncher.exe` | C# / .NET 8 (WPF + WebView2), single-file self-contained | Pasta do launcher |
| Interface | `ui/*.html, *.js, *.css` (36 arquivos) | HTML/JS | Embutida no `.exe` como *manifest resources* |
| Ponte | `KoreLauncherLink.pm` | Perl | Embutida no `.exe`, extraída para `%LOCALAPPDATA%\KoreLauncher\perl\` |
| Bot | Fork do OpenKore (`openkore.pl`, `src/`, `plugins/`, `tables/`, `fields/`) | Perl + XS (C) | Pasta do launcher (atualizada pelo updater) |
| Runtime | Strawberry Perl 5.32.1.1 **32 bits** | — | `C:\Strawberry` (instalado via MSI local) |
| Injeção no jogo | `D3DX9_43.dll` (adulterado) + `bridge.dll` (VMProtect) | C++ | **Pasta do cliente do Ragnarok** |
| Cliente | `Ragexe.exe` (oficial Gravity) | — | Pasta do cliente do Ragnarok |
| Rede | Alias `172.65.175.75/24` na placa, IP fixo, DNS 8.8.8.8 | netsh / PowerShell | Configuração do Windows |

## Ordem de inicialização

1. **O Windows pede elevação.** O manifesto do `.exe` declara `requestedExecutionLevel level="requireAdministrator"`.
2. **`Program.Main`** aplica a instância única (mutex `KoreLauncher_SingleInstance`) e roda o **auto-update** (`Updater.RunAsync`), a menos que `KORELAUNCHER_NOUPDATE=1`. Se o próprio `.exe` mudou, ele se troca (`SwapSelf`) e reabre com `--after-update`.
3. **`MainForm.InitWebAsync`** inicia o WebView2 e mapeia o host virtual `https://korelauncher.local/*` para os recursos embutidos (`ServeEmbedded`).
4. **Licença:** `License.ResumeAsync` lê o token salvo (DPAPI). Sem licença válida, a UI mostra a tela de login (`licGate`) e nenhum bot inicia (`"Launcher sem licenca ativa: faca o login."`).
5. **Ambiente:** `KoreEnv.Localizar` acha a pasta do OpenKore (a que tem `openkore.pl`), `AcharPerl` procura `C:\Strawberry\perl\bin\perl.exe` e `TestarXSTools` roda `perl -I src -I src/deps -e "use XSTools; 1"`. Se faltar o Perl, ele oferece `msiexec /i strawberry-perl-5.32.1.1-32bit.msi /passive /norestart ALLUSERS=1`.
   - *Confirmado em execução (2026-11-29):* ao abrir o launcher pela primeira vez, ele solicitou a instalação do Strawberry Perl 32 bits, declarando ser necessário para o OpenKore. Coerente com a dependência de runtime Perl descrita acima.
6. **Versão nova:** checagem de rede (`IpCheck`). Se o `XKore_hookIp` (172.65.175.75) não estiver na placa, aparece o aviso "Configurar agora".
7. **O usuário inicia um slot.** `Slot.Start` → `Updater.SyncClientAsync` copia `bridge.dll`, `D3DX9_43.dll` e `Ragexe.exe` para o `XKore_clientDir` do perfil → `Slot.Spawn` sobe o Perl.
8. **O OpenKore abre o cliente** (`XKore_launchClient 1`): `ragexe.exe 1rag1 -ip 172.65.175.75 -port <porta> [-autologin user pass otpseed pin char]`.
9. **O jogo carrega o `D3DX9_43.dll`**, que carrega o `bridge.dll`. A DLL lê `-ip/-port` da linha de comando e conecta de volta no OpenKore.
10. **A partir daí o OpenKore controla o personagem** injetando pacotes pela conexão real do cliente (ver [07](07-xkore-bridge-dll.md)).

## Fluxo de um comando (ex.: clicar "andar até X,Y" na UI)

```
[UI JS]  chrome.webview.postMessage({t:"cmd", slot:1, line:"move 150 180"})
   ↓
[C#] MainForm.OnWebMessage → HandleRpc → Slot.SendCommand
   ↓ TCP 127.0.0.1:KORE_LAUNCHER_PORT   {"t":"cmd","line":"move 150 180"}\n
[Perl] KoreLauncherLink::handle_msg → push @{$interface->{input_lines}}  (ou Commands::run)
   ↓
[OpenKore] Task::Route calcula a rota → Network::Send monta o pacote "character_move"
   ↓ Network::XKore::serverSend:  "S" . pack("v", len) . pacote
[bridge.dll dentro do ragexe] aplica o checksum LATAM → send() na conexão real
   ↓
[Servidor LATAM] move o personagem → responde → bridge.dll repassa "R" ao Kore e ao cliente
```

## Log real de inicialização (trecho comentado)

```
[launcher] Iniciando OpenKore (perfil Perfil-1, PID 7372, porta 47810)...   ← Slot.Spawn, porta da ponte
*** OpenKore v1.0 ( ver. ctime:2026_11_29 ) ***                              ← fork, não é a versão upstream
Carregando plugin plugins/LatamChecksum/LatamChecksum.pl...                  ← checksum via servidor local
Carregando plugin plugins/otp/otp.pl...                                      ← TOTP a partir do otpSeed
Carregando tables\ROla\recvpackets.txt...                                    ← tabelas do servertype ROla (LATAM)
[LATAMTranslate] Loaded 305167 actor names from strings.json
Modo X-Kore inicializado.
Esperando cliente Ragnarok Online em 172.65.175.75:2350                      ← escuta no IP "sequestrado"
Ragnarok Online client started (C:\Gravity\Ragnarok\ragexe.exe 1rag1 -ip 172.65.175.75 -port 2350 -autologin "-" "-" "-" "-" 0)
Waiting for the Ragnarok Online client to connect to X-Kore... (porta 2350)
```

O `-autologin "-" "-" "-" "-" 0` mostra o autologin **sem credenciais**: o perfil não tinha usuário, senha, seed nem PIN configurados.

### Confirmado em execução (2026-11-29)

A sequência reproduziu o fluxo documentado. Pontos observados (IDs de conta, sessão e personagem
**omitidos** por serem sensíveis):

- Carga dos 16 plugins do fork e das tabelas do servertype `ROla` ([06](06-fork-openkore.md)); o
  `eventMacro` auto-desabilita sem `control/eventMacros.txt`.
- `Modo X-Kore inicializado` escutando em `172.65.175.75:2350`, e o client subindo com
  `-autologin "-" "-" "-" "-" 0` — **login manual, credenciais não passaram pela linha de comando**
  nesta execução.
- Login → lista de servidores do mundo (Freya/Nidhogg em `lt-world-*.gnjoyamericas.com:4500`) →
  `Esperando pelo pedido do código PIN` → `Código PIN correto` → lista de personagens.
- Ao escolher o personagem: handoff para o **servidor de mapa** em `lt-world-1.gnjoyamericas.com:22034`
  — a porta **22034** é a mesma da captura de [14](14-captura-trafego.md), confirmando que aquele
  tráfego era o do servidor de mapa.
- `Packet Parser: Unknown switch: 0C05` — o OpenKore não conhece o `0x0C05`, o mesmo opcode que a
  `bridge.dll` usa para detectar o replay de personagem ([13 §3](13-bridge-interno.md)).
- Já no mapa, a IA do OpenKore passou a **decidir ações sozinha**: calcular rota aleatória, atacar
  (`Monstro Esporo`) e coletar drops — confirmando que a inteligência está no OpenKore, não na DLL
  ([13 §6](13-bridge-interno.md)).
