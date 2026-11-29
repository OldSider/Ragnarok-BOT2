# 07 — XKore, bridge.dll e checksum LATAM

É assim que as ações do bot chegam ao servidor.

## Visão geral

```
OpenKore ──(frames R/S/C/X/K por TCP)──► bridge.dll ──(socket real do cliente)──► servidor LATAM
                                             ▲
                         carregada por D3DX9_43.dll (adulterado) dentro do ragexe.exe
```

O OpenKore **não simula cliques nem teclas**. Ele fabrica os pacotes do protocolo do Ragnarok, e uma DLL dentro do cliente oficial os injeta na conexão verdadeira. O cliente continua aberto, com o GameGuard rodando, e o servidor vê o tráfego saindo do processo legítimo.

## 1. Carregamento: `D3DX9_43.dll` adulterado

| Propriedade | Valor |
|---|---|
| Base | `d3dx9_43.dll` da Microsoft (DirectX 9, timestamp 2010-05-22), 329 exports D3DX intactos |
| Modificação | **Uma importação nova: `bridge.dll!DLLInit`** |
| Assinatura | O blob da Microsoft continua no arquivo, mas `osslsigncode` responde "PE signature not at the end of the file… No signature found". **Verificação falha** |
| Checksum PE | Inválido (atual `001EA7D2`, calculado `001E9B07`) |

Como o `ragexe.exe` importa `d3dx9_43.dll` e o Windows procura primeiro na pasta do executável, a versão adulterada é carregada no lugar da original. O carregador do Windows resolve a nova importação e carrega o `bridge.dll`, chamando o `DllMain` dele. A técnica é conhecida como *DLL proxy* ou *import table patching*: não precisa de injetor, nem de `CreateRemoteThread`, nem de privilégio extra.

O próprio fork confirma (`src/Network/XKore.pm`): "Neste projeto a bridge.dll é carregada pelo PRÓPRIO jogo (via o proxy D3DX9_43.dll) e conecta DE VOLTA no OpenKore pela porta. O OpenKore não injeta nem patcha nada."

## 2. `bridge.dll` (pasta do jogo)

| Propriedade | Valor |
|---|---|
| Tamanho / SHA-256 | 4.966.952 bytes / `7fb81000d077a02dc5b90983d40238068f8700d360ca9c0d026bd998b184dd51` |
| Arquitetura | x86 (32 bits), timestamp 2026-11-27 |
| Seções | `.text`, `.rdata`, `.data`, `.fptable` com **entropia 0** (vazias no disco) + **`.vmp0`, `.vmp1`, `.vmp2`** (entropia 7,94) |
| Proteção | **VMProtect**: código virtualizado e empacotado, tabela de importação reduzida a uma função por DLL (o resto é resolvido em tempo de execução) |
| Export | `DLLInit` |
| Importações visíveis | `WS2_32!recv`, `WINHTTP!WinHttpOpen`, `CRYPT32!CryptProtectData`, `bcrypt!BCryptFinishHash`, `ADVAPI32!RegQueryValueExA`, `SHELL32!CommandLineToArgvW`, `USER32`, `GDI32`, `KERNEL32` (`LoadLibraryA`, `GetProcAddress`, `ExitProcess`…) |
| Assinatura | Certificado **"NVIDIA Corporation"** (DigiCert G4). `osslsigncode verify`: **`MISMATCH!!!` / `Signature verification: failed`**. O bloco de assinatura foi copiado de um binário da NVIDIA; o arquivo não foi assinado pela NVIDIA |

Cada importação visível representa uma DLL que o pacote vai usar por inteiro depois de desempacotado. As capacidades indicadas:

| DLL | Capacidade |
|---|---|
| `WS2_32` | Sockets. Interceptar ou usar o `send`/`recv` do cliente e conectar ao OpenKore |
| `WINHTTP` | **Cliente HTTP/HTTPS para a internet** |
| `CRYPT32` (DPAPI) | Cifrar dados amarrados ao usuário do Windows |
| `bcrypt` | Hashes / criptografia (checksum, assinatura de pacotes) |
| `SHELL32!CommandLineToArgvW` | Ler `-ip`, `-port` e `-autologin user pass otpseed pin char` |
| `GDI32` / `USER32` | Desenhar o painel dentro do jogo (*OverlayPanel*) |

### O que se sabe pelos comentários do fork

- Conecta em `XKore_hookIp:porta`, recebidos por `-ip`/`-port`. Sem isso "a DLL fica tentando conectar e o cliente trava no login".
- **Autologin:** "preenche o login sozinha chamando os métodos internos do cliente (`CLoginMode::SendMsg`)".
- **Seleção de personagem:** usa `kMsgSelectChar` e lê o slot em `+0x42E6` na estrutura de personagens.
- **Checksum:** "Seed e contador do checksum ficam dentro da DLL e não são devolvidos… Sem a DLL não há como reproduzir a sequência — é isso que permite ao bot injetar sem derrubar a sessão."
- **OverlayPanel:** um painel desenhado no jogo que manda frames `X` (ex.: ligar ou desligar a IA).
- Mostra o nome do perfil no título da janela do jogo.

### Por que WinHTTP + DPAPI é relevante

Para o papel declarado (ponte local + checksum + overlay), **não seria necessário acesso HTTP à internet**. Hipóteses compatíveis com as evidências, **nenhuma confirmada**:

1. Verificação de licença dentro da DLL. O `BridgeSession.pm` menciona exports `OkbrLicensed`/`OkbrLogin` numa versão anterior.
2. Telemetria ou atualização de offsets.
3. Envio de dados da conta.

Só uma análise dinâmica distingue essas hipóteses ([12](12-analise-dinamica.md)).

## 3. Protocolo OpenKore ⇄ DLL

Mesmo enquadramento do XKore oficial (`NetRedirect.dll`), com dois tipos novos. Cada frame tem 1 byte de tipo, 2 bytes de tamanho (`uint16` little-endian) e o conteúdo:

```
+------+------------+-----------------+
| tipo | len (u16le)| payload (len B) |
+------+------------+-----------------+
```

| Tipo | Sentido | Significado | Código |
|---|---|---|---|
| `S` | Kore → DLL | Pacote que o **bot** quer mandar ao servidor. A DLL aplica o checksum e envia pelo socket do cliente | `XKore::serverSend` |
| `R` | Kore → DLL | Pacote injetado no **cliente** como se viesse do servidor (a tela acompanha o bot) | `XKore::clientSend` |
| `S` | DLL → Kore | Pacote que o cliente ia mandar. Repassado ao Kore, que decide (`onClientData`) | `XKore::recv` |
| `R` | DLL → Kore | Pacote vindo do servidor | `XKore::recv` |
| `C` | DLL → Kore | **Novo.** Cópia do que o cliente real já enviou por conta própria. Só telemetria, nunca é reenviado. Alimenta o hook `Network::clientSend/observed` (gravador de macros) | `XKore::recv` |
| `X` | DLL ⇄ Kore | **Novo.** Frames de extensão (OverlayPanel ⇄ plugin `okpanel`) | `bridgeExtensionSend`, hook `Network::bridgeExtension` |
| `K` | Kore → DLL | Keep-alive | `XKore::sync` |

Também há tratamento de troca de chave de criptografia de pacotes nos pacotes `0071`/`0092` (troca de mapa ou servidor), herdado do upstream.

## 4. Checksum dos pacotes do LATAM

No servertype `ROla`, cada pacote enviado pelo cliente carrega um **byte de verificação** que depende de uma *seed* e de um **contador** que avança a cada pacote. Se um pacote chegar com valor errado, a sessão cai. Por isso o bot não pode simplesmente abrir a própria conexão (XKore 0) sem reproduzir a sequência.

| Implementação | Onde | Observação |
|---|---|---|
| Upstream | `plugins/LatamChecksum` | Calcula CRC8 em Perl (tabela de 256 bytes) |
| Fork (Perl) | `plugins/LatamChecksum` | Manda `dados + contador (u32 BE)` a um servidor TCP local (`localhost:2349`) e recebe 17 bytes (`1 + 8 + 4 + 4`) |
| Fork (DLL legível) | `plugins/bridge/LatamChecksum.dll` (9 KB) | Exports `CalculateChecksum`, `GetSeed`. Só aritmética (XOR, deslocamentos, sem rede). Usada pelo `LatamChecksumPerl.dll` (2,5 KB) |
| Fork (DLL legível) | `plugins/bridge/bridge.dll` (113 KB) | Exports `OkbrReset/Adopt/Sign/Ready/Counter/SelfTest`. Só importa `KERNEL32`. Carrega `LatamChecksum*.dll` por nome. **Não é** a mesma DLL que vai para a pasta do jogo |
| Jogo | `bridge.dll` (4,9 MB, VMProtect) | Mantém seed e contador internamente |

## 5. Modo alternativo: XKore 0 + Poseidon

O plugin `bridge` (desligado) documenta outro modo: o OpenKore conecta **sozinho** ao servidor, sem cliente. O **Poseidon** (`src/Poseidon`, porta 24390) usa um cliente real só para responder às consultas do GameGuard. O checksum é assinado pela DLL legível de 113 KB via `Win32::API`. Nesse modo nada é colocado dentro do processo do jogo.
