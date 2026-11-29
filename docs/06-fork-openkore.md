# 06 — Fork do OpenKore

## Comparação com o upstream

Base de comparação: `github.com/OpenKore/openkore`, commit `c344e6d29` (29/11/2026). Considerados todos os `.pl`, `.pm`, `.py`, `.ps1`, `.bat`, `.cmd`, `.vbs` e `.js`.

| Situação | Arquivos |
|---|---|
| Idênticos ao upstream | 1.250 |
| Modificados | 165 |
| Novos (não existem no upstream) | 33 |
| **Total** | **1.448** |

Boa parte dos "modificados" é só defasagem: o fork partiu de uma versão mais antiga, e arquivos como `src/AI/CoreLogic.pm` aparecem com milhares de linhas de diferença por causa disso.

### Varredura de indicadores

Nas **linhas adicionadas** dos 165 arquivos modificados e no conteúdo inteiro dos 33 novos, procuramos por:

- rede: `IO::Socket`, `LWP`, `HTTP::Tiny`, `Net::*`, `curl`, `wget`, `Invoke-WebRequest`, URLs;
- execução: `system`, `exec`, crases, `qx`, `open(... |)`, `Win32::Process`, `ShellExecute`;
- dados sensíveis: `APPDATA`, `USERPROFILE`, `Login Data`, `Cookies`, `discord`, `leveldb`, `wallet`, `Telegram`, `.ssh`, registro, `schtasks`, `Startup`, `Run`;
- ofuscação: `decode_base64`, `eval $string`, `pack('H…')` + `eval`.

Todos os resultados foram lidos à mão. Nenhum é de exfiltração. O que apareceu:

| Arquivo | Achado | Avaliação |
|---|---|---|
| `src/Network/XKore.pm` | `IO::Socket::INET` (servidor XKore), `system(qq{cmd /c $cmdline})` | Normal: abre o `ragexe.exe` com os argumentos do perfil |
| `plugins/LatamChecksum/LatamChecksum.pl` | Socket TCP para `checksum_ip:checksum_port` (padrão `localhost:2349`) | Local. O upstream calcula CRC8 em Perl; o fork pede o checksum a um servidor local |
| `src/Utils/Updater.pm` | `HTTP::Tiny` para a API do GitHub | **Código morto**: `run()` retorna na primeira linha, `REPO` vazio |
| `plugins/antiGM/antiGM.pl` | HTTPS para `api.river.ai` (API compatível com OpenAI) | **Opt-in e desligado.** Manda o chat do jogo, o nome do personagem e o mapa para um LLM, com a chave que o usuário configurar, para responder a GMs |
| `plugins/bridge/BridgeSession.pm` | `Win32::API` carregando `bridge.dll` (exports `Okbr*`) | Modo XKore 0. Desligado |
| `Configurador de IP/script.py` | `ShellExecuteW(... "runas" ...)`, netsh | Ver [08](08-rede-configurador-ip.md) |
| `src/gg_diag.pl` | Log em `E:\OPENKORE\gg_diag.log` | Resto de depuração do autor, inofensivo |
| `src/Settings.pm` | `WEBSITE = discord.gg/...` | Texto do banner |

## Plugins

### Carregados (`control/sys.txt` → `loadPlugins_list`)

`macro, breakTime, raiseStat, raiseSkill, map, reconnect, eventMacro, item_weight_recorder, xconf, OTP, LatamChecksum, AdventureAgency, LATAMTranslate, mapNormalizer, stepMacro, profiles`

| Plugin | Função |
|---|---|
| `LatamChecksum` | Checksum dos pacotes do LATAM, via servidor local (hooks `Network::serverSend/pre` e `Network::clientSend`) |
| `otp` (+ `TOTP.pm`) | Gera o código TOTP a partir de `otpSeed` (baseado em `wizzello/openkore-otp`, MIT). Sem rede |
| `LATAMTranslate` | Nomes de NPCs e monstros a partir de `strings.json` (305 mil nomes) |
| `mapNormalizer`, `stepMacro`, `AdventureAgency` | Novos ou adaptados, utilitários de jogo |
| Demais | Plugins conhecidos do ecossistema OpenKore |

### Presentes mas **não** carregados

`antiGM`, `bridge`, `okpanel`, `pombo`, `GGTap`, `MacroDetectorLog`, `RouteJitter`, `NewAStarAvoid`, `convenio`, `fixKafraTeleport`, `teleSearch`, `teleToDest`, `alertSound`, `customCaption`, `killcountFix`, `vendingLog`.

Os mais interessantes tecnicamente:
- **`GGTap`** e **`MacroDetectorLog`**: só observam. Registram o tráfego do GameGuard (CSAuth) e o captcha "Macro Detector" (pacotes `0A58`–`0A5D`) para estudo.
- **`okpanel`**: prova de conceito do painel desenhado dentro do jogo (frames `X`, ver [07](07-xkore-bridge-dll.md)).
- **`RouteJitter`** e **`convenio`**: humanização (variação de rota, pausas depois de ser puxado pelo líder do grupo).

## Configuração padrão (`control/config.txt`)

```
master Latam - ROla: Freya/Nidhogg/Yggdrasil
XKore 1
XKore_hookIp 172.65.175.75        ← IP do servidor LATAM, "sequestrado" localmente
XKore_port 2349                    ← cada perfil usa 2350, 2351, 2352...
XKore_clientDir C:\Gravity\Ragnarok
XKore_clientArgs 1rag1 -ip {ip} -port {port} [-autologin {user} {pass} {otpseed} {pin} {char}]
XKore_injectDLL 0                  ← o OpenKore NÃO injeta nada
XKore_bypassBotDetection 0
XKore_launchClient 1
poseidonServer 127.0.0.1 / poseidonPort 24390
```

## XKore modificado (`src/Network/XKore.pm`)

- `XKore_injectDLL 0`: **o OpenKore não injeta a DLL**. O jogo carrega o `bridge.dll` pelo `D3DX9_43.dll` adulterado e conecta de volta na porta do perfil.
- `launchClient()` abre o `ragexe.exe` com `system("cmd /c ...")`. O comentário explica que `Win32::Process::Create` e `ShellExecuteW runas` falhavam com "requer elevação", porque o cliente com GameGuard pede admin.
- **Autologin:** se os placeholders estiverem presentes, substitui `{user}`, `{pass}`, `{otpseed}`, `{pin}` e `{char}` pelos valores do `config.txt` e passa tudo **na linha de comando** do `ragexe.exe`. O próprio comentário admite que a senha "ficaria visível para qualquer processo da máquina". Remove `"`, `&` e `^` e mascara esses valores no log (`_redactSecrets`). Um `-` marca campo vazio.
- `{char}` é o **slot** no servidor. A DLL procura na lista de personagens a entrada cujo byte em `+0x42E6` bate.
- Título da janela do console: inclui `(porta N)` para associar console e cliente.
