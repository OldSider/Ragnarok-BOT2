# 10 — Binários, hashes e assinaturas

Lista completa de SHA-256: [`hashes.sha256`](../hashes.sha256).

## Tabela de binários

| Arquivo | Tamanho | Arq. | Assinatura | Comparação | Veredito |
|---|---|---|---|---|---|
| `KoreLauncher.exe` v1 | 66,9 MB | x64 | Nenhuma | — | Invasivo |
| `KoreLauncher.exe` v2 | 66,9 MB | x64 | Nenhuma | Substituiu a v1 via auto-update | Invasivo |
| `Ragexe.exe` | 22,0 MB | x86 | **Gravity Co., Ltd. — válida** (digest confere, timestamp 20/11/2026) | — | Oficial |
| `D3DX9_43.dll` | 1,99 MB | x86 | Blob da Microsoft presente, **verificação falha** | Import extra `bridge.dll!DLLInit`; checksum PE inválido | **Adulterado** |
| `bridge.dll` (jogo) | 4,97 MB | x86 | "NVIDIA Corporation", **`MISMATCH` — falha** | VMProtect (`.vmp0-2`) | **Suspeito** |
| `bridge.dll` (plugin) | 113 KB | x86 | Nenhuma | Legível, só importa KERNEL32 | Legível, sem rede |
| `LatamChecksum.dll` | 9 KB | x86 | Nenhuma | Só aritmética | Legível, sem rede |
| `LatamChecksumPerl.dll` | 2,5 KB | x86 | Nenhuma | Wrapper do anterior | Legível, sem rede |
| `XSTools.dll` (raiz) | 4,05 MB | x86 | Nenhuma | **= upstream `435ddcd0c`** (git blob `fd7c1520…`) | Oficial |
| `NetRedirect.dll` | 648 KB | x86 | Nenhuma | **= upstream `435ddcd0c`** (git blob `59209c6f…`) | Oficial |
| `src/auto/XSTools/XSTools.dll` | 438 KB | x86 | Nenhuma | Compilado com o GCC 8.3.0 do Strawberry, link com `perl532.dll`, mesmas importações do oficial, sem URLs | Limpo |
| `Win32/API/API.dll` | 33 KB | x86 | Nenhuma | Módulo CPAN `Win32::API` (2011), 2 exports `boot_Win32__API` | Limpo |
| `strawberry-perl-5.32.1.1-32bit.msi` | 107 MB | — | — | **SHA-256 = publicado** (npackd) | Oficial |
| `script-launcher/*.exe`, plugins legados | — | — | — | **= upstream** | Oficiais |

## Build instalada em 29/11/2026

O launcher substituiu os arquivos da pasta do jogo depois da análise acima (que é da build de 27/11).
As seções e a proteção continuam iguais; mudaram o tamanho e o hash:

| Arquivo | Tamanho | SHA-256 |
|---|---|---|
| `bridge.dll` | 4.966.440 | `9DFC7ADBCE35B40503EF2FD8D491C52E27EE67BD8549A8690C87D3136DC6BF67` |
| `D3DX9_43.dll` | 1.993.216 | `7F62D1A66CE0C9044140387CED8C1FD285498CD0A3370E0A8AFE7ECC78054538` |

O `D3DX9_43.dll` continua sem assinatura válida e com a importação extra `bridge.dll!DLLInit`.
A `bridge.dll` continua com `.vmp0/1/2` (VMProtect) e só o export `DLLInit`.

## Verificação Authenticode

```text
$ osslsigncode verify -in bridge.dll
Message digest algorithm  : SHA256
Current message digest    : E51F486F26048C9B25BFD680C7A387D19E130A77BD45B4121F949C30DC8449F0
Calculated message digest : 5F860E7F19C84AA8CBF8B0674823585C51FBA05F6F994BE38656387F5E2254CB     MISMATCH!!!
Signature verification: failed
  subject=... O = NVIDIA Corporation, OU = 2-J, CN = NVIDIA Corporation

$ osslsigncode verify -in D3DX9_43.dll
Ignoring PE signature not at the end of the file
Warning: invalid PE checksum
No signature found

$ osslsigncode verify -in Ragexe.exe
Current message digest    : D7B571849D4C1761C379A14D57C923F39D02C6B562ACB920A4B831D9BB19F379
Calculated message digest : D7B571849D4C1761C379A14D57C923F39D02C6B562ACB920A4B831D9BB19F379
  Subject: ... O="Gravity Co., Ltd.", CN="Gravity Co., Ltd."
```

Uma assinatura "clonada" mantém o certificado original, então o Windows Explorer pode mostrar o nome "NVIDIA Corporation" na aba de assinaturas. Mas o hash do arquivo não confere com o que foi assinado, e o Windows indica a assinatura como **inválida**.

## Seções do `bridge.dll` (jogo)

| Seção | Entropia | Interpretação |
|---|---|---|
| `.text` | 0,00 | Vazia no disco (preenchida pelo VMProtect em memória) |
| `.rdata` | 0,00 | idem |
| `.data` | 0,00 | idem |
| `.fptable` | 0,00 | idem |
| `.vmp0` | 0,00 | Reservada para o código desempacotado |
| `.vmp1` | 0,32 | Stubs |
| `.vmp2` | **7,94** | Código e dados comprimidos/criptografados (próximo do máximo de 8,0) |
| `.reloc` | 3,48 | Relocações |
