# 12 — Próximos passos: análise dinâmica do `bridge.dll`

A análise estática não consegue ver dentro do `bridge.dll` (VMProtect). A pergunta que importa ("ele manda dados da conta para fora?") se responde **observando o comportamento**, sem precisar desempacotar.

## Ambiente

- **Máquina virtual** descartável (snapshot antes de começar).
- **Conta de jogo descartável**, sem relação com a principal (outro e-mail, outro OTP).
- Nenhuma senha real em navegadores ou apps da VM.

## O que observar

| Ferramenta | Filtro | O que procurar |
|---|---|---|
| **Wireshark** | `ip.src == <IP da VM> && !(ip.dst == 172.65.175.75)` e consultas DNS | Conexões do `ragexe.exe` para qualquer destino que não seja a Gravity. Nomes DNS resolvidos durante o login |
| **TCPView** (Sysinternals) | Processo `ragexe.exe` | Lista ao vivo de conexões. Destinos HTTPS (porta 443) fora da Gravity/Cloudflare |
| **API Monitor** (rohitab) | `ragexe.exe`, APIs `WinHttp*`, `connect`, `send`, `CryptProtectData` | URLs e corpo das requisições **mesmo com VMProtect**, porque o monitor intercepta na fronteira da API do Windows |
| **Process Monitor** | Processo `ragexe.exe`, operações `ReadFile`/`RegQueryValue` | Leitura fora da pasta do jogo (`AppData\...\Chrome`, `Discord`, `Telegram`, `.ssh`, carteiras) |
| **Process Explorer** | DLLs do `ragexe.exe` | Confirmar que o `bridge.dll` está carregado e se ele carrega outras DLLs (ex.: `winhttp.dll`) |

## Roteiro

1. Snapshot da VM.
2. Abrir Wireshark, TCPView, API Monitor (anexado ao `ragexe.exe` assim que ele abrir) e Process Monitor.
3. Iniciar o bot pelo launcher com a conta descartável e o **autologin ligado** (o pior caso: a DLL recebe tudo).
4. Ficar logado ~10 minutos, mudar de mapa uma vez e deslogar.
5. Exportar: `.pcapng` do Wireshark, log do API Monitor (XML/CSV) e log do ProcMon (`.PML` ou CSV filtrado).
6. Restaurar o snapshot.

## Interpretação

| Observação | Leitura |
|---|---|
| Só conexões com `172.65.175.75` (que é o próprio PC, no modo sequestrado) e com a Gravity | Compatível com o papel declarado |
| HTTPS para `openkore.app`/`openkore.com.br` a partir do `ragexe.exe` | Licença ou telemetria da DLL. Ver o tamanho e o momento: logo depois do login? |
| HTTPS para domínios desconhecidos | **Alerta.** Ver o corpo no API Monitor |
| `CryptProtectData` com dados próximos do login | Pode ser cache local de token. Verificar se o resultado sai pela rede |
| `ReadFile` em perfis de navegador ou Discord | **Malicioso** |
