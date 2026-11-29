# 02 — KoreLauncher.exe

## Formato

| Item | Valor |
|---|---|
| Tipo | PE32+ x86-64, GUI, 10 seções |
| Plataforma | .NET 8 **single-file self-contained** (apphost + runtime + assemblies no *bundle*) |
| Bundle | Versão 6.0, 249 arquivos, compressão deflate por entrada |
| Assembly principal | `KoreLauncher.dll`, 917 KB (277 KB comprimido) |
| UI | WPF + **Microsoft.Web.WebView2 1.0.2903.40** |
| Elevação | `requireAdministrator` (manifesto) |
| Assinatura | **Nenhuma** (Security Directory vazio) |
| Versão no recurso | 1.0.0.0, CompanyName/Product "KoreLauncher" |

O apphost tem um marcador de 32 bytes (`8b1202b9…24b36aae`) precedido pelo offset do cabeçalho do bundle. O cabeçalho lista `offset, size, compressedSize, type, path` de cada arquivo. O script [`scripts/dotnet_bundle_extract.py`](../scripts/dotnet_bundle_extract.py) extrai todos sem executar nada.

### Versões observadas

| Origem | SHA-256 do `.exe` | Diferença |
|---|---|---|
| Baixado pelo usuário | `d6aedff8ae1467a3bb80cf06795fbd999263bbaf83ff57aa9e268dc3f0f13d7a` | — |
| Instalado pelo auto-update na VM | `8355ae37c6a366aed0a4c85fe0e75fa36ea9b21a2d55b6ba132928e92cb58bc1` | + módulo `IpCheck` (configurador de rede via netsh), bandeja do sistema (`minimizeToTray`), `--ip-selftest`. **Nenhuma URL nova** |

O executável **se substituiu sozinho** entre o download e o uso. Isso confirma que o auto-update está ativo em produção.

## Tipos (namespace `KoreLauncher`)

| Classe | Responsabilidade | Métodos relevantes |
|---|---|---|
| `Program` | Entrada, instância única, update | `Main`, `RunUpdate`, `get_NoUpdate` |
| `MainForm` | Janela, WebView2, RPC da UI | `InitWebAsync`, `ServeEmbedded`, `OnWebMessage`, `HandleRpc`, `ClientTick`, `AssignByOrder`, `Lic*` |
| `Slot` | Um bot: processo perl + TCP da ponte + janela do cliente | `Start`, `Spawn`, `ConnectLoop`, `ReadLoop`, `SendCommand`, `Stop`, `Kill`, `AssignClient`, `ApplyEco` |
| `ClientWindow` | P/Invoke Win32 para achar e manipular janelas do Ragnarok | `RagnarokWindows`, `PeersOf` (via `GetExtendedTcpTable`), `Hide/Show`, `Eco`, `RegisterThumb` (DWM) |
| `KoreEnv` | Pasta do OpenKore, Perl, perfis | `Localizar`, `AcharPerl`, `InstalarPerl`, `TestarXSTools`, `ListarPerfis`, `LerConfig` |
| `KoreEnvUpdate` | Mapeia perfil → pasta do cliente (`XKore_clientDir`) | `ClientDirs`, `ClientDirFor` |
| `License` | Login, HWID, token, verificação RSA | ver [03](03-licenca-hwid.md) |
| `Updater` | Auto-update do launcher, do OpenKore e do cliente | ver [04](04-auto-update.md) |
| `Prices` | Consulta de preços/zeny | `Query`, `Zeny` → `offsets.openkore.app` |
| `SearchData` | Banco de monstros e itens | `DownloadMobDb` (rAthena no GitHub), `DivinePride` (API com chave embutida) |
| `ControlFiles` | Lê e grava arquivos de `control/` e `profiles/` pela UI | `NomeValido` (`^[A-Za-z0-9._\- ]+$`), `Read`, `Write` |
| `Alarm` | Sons e piscar janela | `FlashWindowEx`, `Sirene` |
| `IpCheck` *(v2)* | Configura IP fixo, DNS e alias via `netsh` | `Netsh` |

## Interface (WebView2)

- O host virtual `https://korelauncher.local/` serve os recursos embutidos `ui/*`. A variável de ambiente `KORELAUNCHER_UI` permite apontar para uma pasta externa (desenvolvimento).
- A UI fala com o C# por `chrome.webview.postMessage`, com mensagens JSON `{t, op, ...}`.
- Operações aceitas pelo `HandleRpc` (strings do assembly): `init, lic, stop, kill, grid, cmd, inv, rec, rpc, start, alarm, restart, console, refresh, preview, setProfile, openFolder, pickFolder, clientHide, clientFocus, setHideClients, notify, devtools`, e as sub-operações RPC `read, list, write, zeny, search, spawns, prices, names, mobDb, localMob, droppers, priceCfg, dpConfig, dpStatus, learnMobs`.
- Módulos de UI: `app.js`, `macros*.js` (editor e gravador de macros do eventMacro), `zeny.js`, `prices.js`, `shops.js`, `search.js`, `equip.js`, `skills.js`, `chat.js`, `license.js`, mais 16 temas CSS.

## Processos que o launcher inicia

| Quem chama | Processo | Para quê |
|---|---|---|
| `Slot.Spawn` | `perl.exe -MKoreLauncherLink openkore.pl --profile=X` | O bot, com `KORE_LAUNCHER_PORT` e `PERL_UNICODE=S` nas variáveis de ambiente |
| `KoreEnv.TestarXSTools` | `perl.exe -I src -I src/deps -e "use XSTools; 1"` | Testa o runtime |
| `KoreEnv.InstalarPerl` | `msiexec.exe /i <msi local> /passive /norestart ALLUSERS=1` | Instala o Perl (o MSI é o oficial, ver [10](10-binarios-hashes.md)) |
| `MainForm` (openFolder) | `explorer.exe` | Abre pasta |
| `Program.RunUpdate` | O próprio `KoreLauncher.exe` | Reabre após update |
| `IpCheck.Netsh` *(v2)* | `netsh.exe interface ipv4 ...` | Rede (ver [08](08-rede-configurador-ip.md)) |

## Manipulação das janelas do jogo (`ClientWindow`)

- Acha as janelas do Ragnarok por classe e título. Associa cada janela a um bot cruzando as **conexões TCP** do processo (`GetExtendedTcpTable`) com a porta XKore do perfil (`PeersOf`), ou pela ordem de abertura (`AssignByOrder`).
- **Esconder cliente:** `SetWindowLongPtr` + `SetLayeredWindowAttributes` (transparente), remove da barra de tarefas via `ITaskbarList`.
- **Modo eco:** `SetPriorityClass`, `SetProcessWorkingSetSize` e `SetProcessInformation` (*power throttling*).
- **Prévia:** miniatura ao vivo com `DwmRegisterThumbnail`.
- **Não há** `WriteProcessMemory`, `CreateRemoteThread` nem simulação de teclado ou mouse no launcher. A injeção no jogo é feita pelo `D3DX9_43.dll` adulterado ([07](07-xkore-bridge-dll.md)).

## Rede (todas as URLs do assembly)

| URL | Método | Dados |
|---|---|---|
| `https://openkore.app/api/license/login` | POST JSON | `login`, `password` (do fórum), `hwid`, `device_name`, `nonce` |
| `https://openkore.app/api/license/check` | GET/POST | `Authorization: Bearer <token>`, `X-OpenKore-HWID`, `X-OpenKore-Nonce` |
| `https://bucket.openkore.com.br/update.json` | GET | Manifesto do update |
| `https://bucket.openkore.com.br/update/…` | GET | Arquivos do update |
| `https://offsets.openkore.app/prices`, `/zeny` | POST | Consultas de preço (`access_token`, `hwid`, `server`, `ids` ou `days`) |
| `https://www.divine-pride.net/api/database/…?apiKey=` | GET | Banco de dados (chave **embutida** em `dp.key`, não reproduzida aqui) |
| `https://raw.githubusercontent.com/rathena/rathena/master/db/re/mob_db.yml` | GET | Banco de monstros |

User-Agents: `openkorebr/1.0` (licença), `KoreLauncher-update/1.0` (update), `KoreLauncher/1.0` (dados).

**Observação:** as consultas de preço também enviam o `access_token` da licença e o `hwid`. O servidor consegue relacionar o uso das ferramentas à identidade do PC.
