# 03 — Licença e HWID

A classe `License` controla se o launcher pode iniciar bots. Sem licença ativa, `Slot.Start` recusa: "Launcher sem licenca ativa: faca o login."

## Fingerprint do computador (`License.Hwid`)

O HWID é derivado de várias fontes de hardware e software:

| Fonte | API / caminho |
|---|---|
| ID da máquina | `HKLM\SOFTWARE\Microsoft\Cryptography\MachineGuid` |
| UUID da placa-mãe | `GetSystemFirmwareTable` (tabela SMBIOS, `BoardUuid`) |
| Serial do disco físico | `CreateFileA("\\.\PhysicalDrive0")` + `DeviceIoControl` (`DiskSerial`) |
| Serial do volume do Windows | `GetWindowsDirectoryA` + `GetVolumeInformationA` |
| Nome do computador | `GetComputerNameA` |

Os valores são combinados num identificador com o prefixo `okbr2|` e separador `|` (há formatação hexadecimal, `X8`). A UI mostra uma versão curta (`ShortHwid`) e a completa (`FullHwid`).

Ler o serial do disco por `\\.\PhysicalDrive0` normalmente exige privilégio de administrador. Esse é um dos motivos prováveis do `requireAdministrator`.

## Login (`DoLoginAsync`)

```http
POST https://openkore.app/api/license/login
User-Agent: openkorebr/1.0
Content-Type: application/json

{"login":"<usuário do fórum>","password":"<senha do fórum>","hwid":"<hwid>","device_name":"<nome do PC>","nonce":"<aleatório>"}
```

Respostas tratadas (strings da UI):

- `pending_token` → "HWID cadastrado. Ative o dispositivo no site e clique em verificar de novo." Cada PC precisa ser aprovado no site.
- Erro → "Usuário ou senha inválidos, ou conta não confirmada." / "Confirme o e-mail da sua conta no fórum."
- `access_token` → licença ativa.

## Verificação periódica (`DoCheckAsync`, `RecheckAsync`)

```http
(requisição HTTP) https://openkore.app/api/license/check
Authorization: Bearer <access_token>
X-OpenKore-HWID: <hwid>
X-OpenKore-Nonce: <nonce aleatório>
```

## Resposta assinada (`VerifyRsa`, `VerifyActive`)

A resposta do servidor só é aceita se tiver uma assinatura RSA válida:

- A chave pública RSA (módulo em hexadecimal) está embutida no assembly.
- Mensagem assinada: `OKBRLIC1|1|...` com os campos `active`, `valid_until`, `sig_nonce` e `sig_exp`.
- O algoritmo é `RSA.VerifyData(..., SHA256, Pkcs1)`.
- Sem assinatura válida: "Resposta de licença sem assinatura válida."

Isso impede que alguém aceite licença com um servidor falso. Para o usuário, também significa que **só o servidor deles** consegue emitir licenças.

## Armazenamento local

| Arquivo | Conteúdo | Proteção |
|---|---|---|
| `%LOCALAPPDATA%\openkorebr\license.bin` | Token de acesso | DPAPI (`CryptProtectData`, escopo do usuário) |
| `%LOCALAPPDATA%\openkorebr\creds.bin` | Usuário e senha do fórum, se "lembrar" estiver marcado | DPAPI, entropia `openkorebr-creds` |

O DPAPI amarra os dados ao usuário do Windows. Outro usuário não consegue ler, mas **qualquer programa rodando como você consegue**.

## Autoteste escondido

`KoreLauncher.exe --lic-selftest` imprime `hwid=`, `state=`, `msg=`, `user=` e `until=`. Serve para diagnóstico.
