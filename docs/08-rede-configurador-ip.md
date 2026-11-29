# 08 — Rede e "Configurador de IP"

## Problema que eles resolvem

O cliente oficial só aceita conectar no IP do servidor, `172.65.175.75` (faixa da Cloudflare). Para o cliente falar com o OpenKore local sem patch no executável, **esse IP passa a existir na placa de rede do próprio PC**. Quando o cliente conecta em `172.65.175.75:2350`, quem atende é o OpenKore (via `bridge.dll`).

> **Confirmado em execução (2026-11-29):** o launcher exibiu a mensagem *"O IP 172.65.175.75 não está configurado neste PC. Sem ele o bot não conecta ao jogo"* e ofereceu configurar. É o módulo `IpCheck` (item **c** abaixo) detectando a ausência do alias `XKore_hookIp` na placa. Antes de aceitar, veja [Efeitos colaterais](#efeitos-colaterais) e [Como desfazer](#como-desfazer): a mudança é persistente e global na rede do PC.

## Três implementações no pacote

### a) `Configurador de IP/script.py` + `ConfigurarIP.bat`

Autoria declarada: "FEITO POR CELTOS — forum openkore.com.br". Leia-me: "Use ele apenas 1 vez".

1. Pede elevação (`ShellExecuteW ... "runas"`).
2. Acha a placa ativa com gateway (`Get-NetIPConfiguration`).
3. **Se estiver em DHCP, converte para IP estático** com o IP, a máscara e o gateway atuais (`netsh interface ip set address ... static`).
4. **Troca o DNS** para `8.8.8.8` e `8.8.4.4`.
5. Remove outros endereços `172.65.175.*` e **adiciona `172.65.175.75/255.255.255.0`** na placa.

### b) `tools/fix-rede-poseidon.ps1`

Versão melhorada: adiciona **`/32` com `SkipAsSource`**, ou seja, só o IP do servidor é sequestrado e o Windows não usa esse IP como origem. Funciona com DHCP. Também reseta regras de `portproxy` usadas pelo XKore 3.

### c) Módulo `IpCheck` no `KoreLauncher.exe` (versão 2)

O mesmo procedimento do (a), embutido no launcher, que já roda como admin, via `netsh.exe interface ipv4 ...`. Strings da UI: "O que vai mudar: DNS passa a ser o do Google (8.8.8.8 e 8.8.4.4); a placa está em automático (DHCP)…", "A internet pode piscar por um instante", "Se você levar o PC para outra rede… volte a placa para automático". Registra em `ip.log`. Tem um modo de diagnóstico `--ip-selftest`.

## Efeitos colaterais

| Efeito | Impacto |
|---|---|
| DHCP → estático | Em outra rede (outro Wi-Fi, 4G, notebook), o PC fica **sem internet** até voltar a placa para automático |
| DNS forçado para o Google | Ignora o DNS do provedor ou da empresa (VPN corporativa, filtros, DNS interno) |
| `/24` de `172.65.175.0` | Todos os outros IPs dessa faixa da Cloudflare deixam de ser alcançáveis pela internet a partir desse PC (a variante `/32` evita) |
| Conflito de IP | O Windows pode detectar "outro aparelho usa o mesmo endereço" (mensagem tratada pelo launcher) |

Nada disso é malicioso, mas é uma mudança **persistente e global** na rede do computador, feita para o funcionamento do bot.

## Como desfazer

```powershell
# como admin; troque "Wi-Fi" pelo nome da placa
netsh interface ipv4 delete address "Wi-Fi" 172.65.175.75
netsh interface ipv4 set address "Wi-Fi" source=dhcp
netsh interface ipv4 set dnsservers "Wi-Fi" source=dhcp
```
