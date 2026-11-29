# 04 — Auto-update

**É o maior risco estrutural do launcher.** Ele roda como administrador e baixa código de um servidor de terceiros toda vez que abre.

## Fluxo (`Updater.RunAsync` → `Core`)

1. `GET https://bucket.openkore.com.br/update.json` (User-Agent `KoreLauncher-update/1.0`).
2. `ParseManifest` lê `files[]`, cada um com `name`, `sha256`, `size` e `url`.
3. Para cada arquivo, compara com o estado local (`update.state.json`, `HasSame`) e baixa os que mudaram ou estão faltando (`Download`, `.parcial` em `%TEMP%`).
4. Confere tamanho e SHA-256 do download contra **o próprio manifesto**.
5. Aplica: `CopyAtomic` (escreve `.upd`, renomeia), `Extract` para pacotes `.zip` e `SwapSelf` para o próprio `.exe` (`.old`/`.upd`, reabre com `--after-update`).
6. `SyncClientAsync` / `SyncClientFiles`: **copia arquivos para a pasta do cliente do Ragnarok** (`XKore_clientDir` de cada perfil).

## Proteções existentes

O updater foi escrito com cuidado contra arquivos malformados:

| Verificação | String de erro |
|---|---|
| Nome do arquivo | `^[A-Za-z0-9._\- ]+$` → "ignorei (nome invalido)" |
| Hash | `^[0-9a-fA-F]{64}$` → "sha256 invalido" |
| Tamanho | "tamanho absurdo" |
| URL | `^https?://` |
| Limite de arquivos | "manifesto com mais de N arquivos; o resto foi ignorado" |
| Zip slip | "zip tentou escrever fora da pasta" / "caminho suspeito" |
| Symlink no zip | "zip com link simbolico" |
| Zip bomb | "zip grande demais" / "zip com entradas demais" |
| Integridade | "sha256 nao confere", "tamanho X != Y" |

## O que falta

**O manifesto não tem assinatura digital.** O SHA-256 de cada arquivo vem do mesmo servidor que entrega o arquivo. A verificação só protege contra download corrompido, não contra o dono do servidor (ou quem invadir o servidor) publicar um arquivo novo.

Não existe referência a RSA, ECDSA ou outro algoritmo de assinatura no `Updater`. O mapeamento de chamadas IL de cada método mostra que o RSA só é usado na classe `License`.

## O que pode ser sobrescrito

Pelo `update.state.json` da instalação analisada (4.760 arquivos rastreados):

- `KoreLauncher.exe` (o próprio launcher, que roda como admin)
- `openkore.pl`, `start.pl`, `src/**/*.pm` (todo o código do bot)
- `plugins/**` (o diretório `plugins/` e uma lista forçada em `update-force.txt`)
- `XSTools.dll`, `NetRedirect.dll`
- `strawberry-perl-5.32.1.1-32bit.msi` (que o launcher oferece instalar com `ALLUSERS=1`)
- `Configurador de IP/*` (scripts que pedem elevação)
- **Pasta do jogo:** `bridge.dll`, `D3DX9_43.dll`, `Ragexe.exe`

Os comentários do fork confirmam o último item (`src/Network/XKore.pm`): "Arquivos do cliente (bridge.dll, D3DX9_43.dll, Ragexe.exe): quem atualiza é o KoreLauncher, antes de iniciar este bot (manifesto do bucket → XKore_clientDir do perfil)."

## Consequência prática

A análise vale para **os arquivos de hoje**. Na próxima abertura, qualquer um deles pode ser trocado, com privilégio de administrador e sem aviso. O executável analisado já tinha sido substituído na VM.

## Como desligar

- Variável de ambiente `KORELAUNCHER_NOUPDATE=1`: o launcher registra "Atualização: desligada".
- O auto-update **interno** do OpenKore (`Utils::Updater`, chamado no `BEGIN` do `openkore.pl`) já está desativado no fork: `run()` retorna sem fazer nada e as constantes `REPO`/`ASSET` estão vazias.
