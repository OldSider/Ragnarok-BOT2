# 09 — Riscos e recomendações

## Matriz de risco

| # | Risco | Componente | Probabilidade | Impacto | Evidência |
|---|---|---|---|---|---|
| 1 | Código remoto executado como admin | Auto-update | Depende da honestidade e da segurança do servidor | **Crítico** | Manifesto sem assinatura + `requireAdministrator` ([04](04-auto-update.md)) |
| 2 | Comprometimento da conta do jogo (senha + OTP) | `bridge.dll` (VMProtect) | **Desconhecida** | **Alto** | Caixa-preta com WinHTTP, recebe credenciais e seed ([07](07-xkore-bridge-dll.md)) |
| 3 | Assinatura falsa para enganar antivírus e anti-cheat | `bridge.dll` | Confirmado | Médio | Certificado NVIDIA clonado, verificação falha |
| 4 | DLL de sistema adulterada na pasta do jogo | `D3DX9_43.dll` | Confirmado | Médio | Importação extra, assinatura quebrada |
| 5 | Rede do PC alterada de forma persistente | IpCheck / Configurador | Confirmado | Médio | DHCP→estático, DNS, alias ([08](08-rede-configurador-ip.md)) |
| 6 | Credenciais visíveis na linha de comando | Autologin | Confirmado (se usado) | Médio | `-autologin user pass otpseed pin` no `ragexe.exe` |
| 7 | Fingerprint de hardware enviado a terceiros | License | Confirmado | Baixo/médio | MachineGuid, SMBIOS, serial do disco ([03](03-licenca-hwid.md)) |
| 8 | Controle do bot por qualquer processo local | KoreLauncherLink | Confirmado | Baixo | TCP local sem autenticação ([05](05-ponte-perl.md)) |
| 9 | Banimento da conta | Uso de bot | Alta | Alto | Termos de serviço do servidor |

## O que **não** foi encontrado

- Leitura de dados de navegadores, Discord, Steam, Telegram, carteiras de criptomoedas ou chaves SSH em qualquer componente legível.
- Keylogger, captura de tela para fora, persistência (Run, tarefa agendada, serviço) ou mineração.
- Código ofuscado no lado Perl.
- URLs fora das listadas em [02](02-korelauncher-exe.md).

## Recomendações

**Para quem já usou:**
1. Se uma conta real foi usada com o `bridge.dll` carregado (mesmo com login digitado à mão), **troque a senha e gere um novo OTP**. A *seed* do OTP é a chave permanente do 2FA.
2. Desfaça a configuração de rede, se ela foi aplicada ([08](08-rede-configurador-ip.md#como-desfazer)).
3. Remova `bridge.dll` e `D3DX9_43.dll` da pasta do jogo, e verifique o cliente pelo launcher oficial da Gravity.
4. Apague `%LOCALAPPDATA%\openkorebr\` (token e credenciais do fórum).

**Para quem quer usar:**
1. Só em **máquina virtual** e com **conta descartável**.
2. `KORELAUNCHER_NOUPDATE=1` e congelar os arquivos depois de analisados.
3. Nunca preencher `password`, `otpSeed` ou `loginPinCode` de uma conta que importa.
4. Preferir o modo **XKore 0 + Poseidon** com a DLL legível, sem nada dentro do processo do jogo ([07 §5](07-xkore-bridge-dll.md#5-modo-alternativo-xkore-0--poseidon)).
5. Fazer a análise dinâmica do `bridge.dll` antes de qualquer confiança ([12](12-analise-dinamica.md)).
