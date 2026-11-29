# 11 — Metodologia e reprodução

## Princípios

- **Nada foi executado.** Os binários foram copiados para um ambiente Linux isolado, extraídos com permissões sem execução e lidos como dados.
- Arquivos não confiáveis em diretórios próprios, scripts de análise em outro diretório, e todos os scripts Python rodados com `-I` (modo isolado), para que nenhum arquivo do pacote seja importado por acidente.
- Os zips foram extraídos com um script próprio que normaliza caminhos do Windows e bloqueia *zip slip* (`scripts/safe_unzip.py`).

## Ferramentas

| Ferramenta | Uso |
|---|---|
| `file`, `sha256sum`, `strings`, `objdump` | Identificação, hashes, strings, disassembly |
| `pefile` (Python) | Cabeçalhos PE, seções, entropia, imports/exports, versão |
| `dnfile` (Python) | Metadados .NET: tipos, métodos, MemberRefs, heap `#US` (strings), recursos |
| Parser próprio de bundle .NET | Extrair os 249 arquivos do single-file |
| Scanner IL próprio | Mapear quais APIs cada método chama (opcodes `call`/`callvirt`/`newobj`) |
| `osslsigncode` | Verificação Authenticode |
| `git` | Clone do OpenKore oficial e busca de blobs idênticos no histórico |
| `diff`, `grep` | Comparação do fork e varredura de indicadores |

O ILSpy (descompilador para C#) não pôde ser instalado (NuGet bloqueado no ambiente). Por isso a análise do .NET foi feita por metadados + strings + mapa de chamadas IL. Para ler o C# completo, rode `ilspycmd -p -o out KoreLauncher.dll` sobre o assembly extraído.

## Scripts (`scripts/`)

| Script | Função | Uso |
|---|---|---|
| `dotnet_bundle_extract.py` | Extrai o bundle .NET single-file | `python3 -I dotnet_bundle_extract.py KoreLauncher.exe out/` |
| `pe_info.py` | Seções, imports, versão, overlay de um PE | `python3 -I pe_info.py arquivo.exe` |
| `pe_scan.py` | Imports/exports, assinatura e strings suspeitas | `python3 -I pe_scan.py a.dll b.dll` |
| `dotnet_types.py` | Tipos, métodos e APIs externas referenciadas | `python3 -I dotnet_types.py KoreLauncher.dll` |
| `dotnet_strings.py` | Dump do heap `#US` (strings literais do C#) | `python3 -I dotnet_strings.py KoreLauncher.dll` |
| `dotnet_resources.py` | Extrai os *manifest resources* (UI, ponte Perl) | `python3 -I dotnet_resources.py KoreLauncher.dll out/` |
| `dotnet_calls.py` | Mapa método → APIs chamadas (scanner IL) | `python3 -I dotnet_calls.py KoreLauncher.dll Updater License` |
| `pe_signer.py` | Lista os certificados do bloco Authenticode | `python3 -I pe_signer.py bridge.dll` |
| `safe_unzip.py` | Extração segura de zip com caminhos do Windows | `python3 -I safe_unzip.py pacote.zip destino/` |

## Comparação do fork com o upstream

```bash
git clone --filter=blob:none https://github.com/OpenKore/openkore.git upstream
cd fork
find . -type f \( -name '*.pl' -o -name '*.pm' -o -name '*.py' -o -name '*.ps1' -o -name '*.bat' \) | sort > lista.txt
while read f; do
  u=../upstream/${f#./}
  if   [ ! -f "$u" ];      then echo "NOVO $f"
  elif ! cmp -s "$f" "$u"; then echo "DIF  $f"; fi
done < lista.txt
# depois: diff upstream fork | grep '^>' | grep -E '<indicadores>'
```

## Procurar um binário no histórico oficial

```bash
want=$(git hash-object ../fork/XSTools.dll)
git log --all --format=%h -- XSTools.dll | while read c; do
  [ "$(git rev-parse $c:XSTools.dll)" = "$want" ] && echo "bate com $c"
done
```

## Verificar assinatura

```bash
osslsigncode verify -in bridge.dll
```

No Windows: `Get-AuthenticodeSignature .\bridge.dll | Format-List` deve mostrar `Status: HashMismatch`.
