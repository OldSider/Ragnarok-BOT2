# Análise técnica do KoreLauncher (OpenKore BR / LATAM)

Engenharia reversa **estática** do *KoreLauncher*, o launcher de OpenKore distribuído pela comunidade "OpenKore BR" para o Ragnarok Online LATAM, e de todo o ecossistema que ele instala: o fork do OpenKore, os plugins, as DLLs que vão para a pasta do jogo e as mudanças de rede.

O objetivo foi responder a duas perguntas:

1. **Como o launcher faz o personagem agir no jogo?**
2. **Ele rouba informação do computador de quem usa?**

> Nada foi executado no computador do autor da análise. Todos os binários foram examinados em um ambiente Linux isolado, sem execução, com leitura de cabeçalhos PE, metadados .NET, strings, tabelas de importação/exportação, assinaturas Authenticode e diffs contra o OpenKore oficial.

---

## Resumo executivo

| Componente | Veredito | Por quê |
|---|---|---|
| `KoreLauncher.exe` (.NET 8, WPF + WebView2) | ⚠️ Invasivo, sem sinal de roubo | Roda **como Administrador**, se **auto-atualiza** a partir de um manifesto **sem assinatura**, coleta HWID e o login do fórum, altera a configuração de rede |
| Fork do OpenKore (Perl) | ✅ Limpo | 1.448 scripts comparados com o upstream: nada lê dados fora da pasta, nada exfiltra, nada ofuscado. O auto-update interno está desativado |
| `XSTools.dll`, `NetRedirect.dll` (raiz) | ✅ Oficiais | Idênticos byte a byte ao commit oficial `435ddcd0c` (28/12/2024) |
| `src/auto/XSTools/XSTools.dll` | ✅ Limpo | Compilado do fonte oficial com o GCC do Strawberry, sem URLs embutidas |
| `strawberry-perl-5.32.1.1-32bit.msi` | ✅ Oficial | SHA-256 confere com o publicado |
| `Ragexe.exe` (pasta do jogo) | ✅ Oficial | Assinatura válida da Gravity Co., Ltd. |
| `D3DX9_43.dll` (pasta do jogo) | ❌ **Adulterado** | DLL da Microsoft com uma importação de `bridge.dll` adicionada. A assinatura quebrou e o checksum PE é inválido |
| `bridge.dll` (pasta do jogo, 4,9 MB) | ❌ **Caixa-preta suspeita** | Protegido com **VMProtect**, com **assinatura da NVIDIA clonada** (a verificação falha). Importa WinHTTP, Winsock, DPAPI e BCrypt. Recebe usuário, senha, seed do OTP e PIN |

**Conclusão:** não foi encontrado código de roubo de dados em nenhum componente legível. O único componente capaz de fazer isso sem deixar rastro estático é o `bridge.dll` da pasta do jogo: é ofuscado de propósito, tem acesso à internet e roda no mesmo processo que as credenciais da conta. A segurança dele **não pode ser comprovada estaticamente**. Veja [docs/09-riscos-e-recomendacoes.md](docs/09-riscos-e-recomendacoes.md).

---

## Arquitetura em uma imagem

```
┌──────────────────────────── KoreLauncher.exe (admin) ────────────────────────────┐
│ UI WebView2 (https://korelauncher.local)  ⇄  C# (MainForm.HandleRpc)              │
│  ├─ License  ──HTTPS──► openkore.app/api/license/{login,check}  (HWID + fórum)    │
│  ├─ Updater  ──HTTPS──► bucket.openkore.com.br/update.json  (sem assinatura)      │
│  │     └─ grava em: pasta do launcher, OpenKore, plugins/ e PASTA DO JOGO         │
│  ├─ IpCheck  ──netsh──► IP fixo + DNS 8.8.8.8 + alias 172.65.175.75 na placa      │
│  └─ Slot[n]  ──spawn──► perl -MKoreLauncherLink openkore.pl --profile=X           │
└───────────────────────────────────┬───────────────────────────────────────────────┘
                                    │ TCP 127.0.0.1:<porta>  (JSON por linha, sem auth)
                     ┌──────────────▼──────────────┐
                     │ KoreLauncherLink.pm (Perl)  │ Commands::run, status, inventário
                     │ OpenKore (fork LATAM)       │ monta os pacotes RO
                     └──────────────┬──────────────┘
                                    │ TCP 172.65.175.75:2350  (frames R/S/C/X/K)
                ┌───────────────────▼───────────────────┐
                │ ragexe.exe (oficial, GameGuard ativo) │
                │  └─ D3DX9_43.dll (adulterado)         │
                │       └─ bridge.dll (VMProtect)       │──► checksum LATAM, envio real
                └───────────────────┬───────────────────┘
                                    ▼
                          Servidor Ragnarok LATAM
```

---

## Documentação

| # | Documento | Conteúdo |
|---|---|---|
| 01 | [Visão geral e fluxo](docs/01-visao-geral.md) | Componentes, ordem de inicialização, fluxo de um comando |
| 02 | [KoreLauncher.exe](docs/02-korelauncher-exe.md) | Formato, módulos .NET, UI, RPC, processos, rede |
| 03 | [Licença e HWID](docs/03-licenca-hwid.md) | Login no fórum, fingerprint do PC, resposta assinada com RSA, armazenamento DPAPI |
| 04 | [Auto-update](docs/04-auto-update.md) | Manifesto, verificações, o que é sobrescrito e por que é o maior risco |
| 05 | [Ponte KoreLauncherLink.pm](docs/05-ponte-perl.md) | Como o launcher fala com o OpenKore |
| 06 | [Fork do OpenKore](docs/06-fork-openkore.md) | Diff contra o upstream, plugins, XKore modificado, autologin |
| 07 | [XKore, bridge.dll e checksum LATAM](docs/07-xkore-bridge-dll.md) | Como as ações chegam ao servidor, o protocolo de frames, D3DX9 adulterado |
| 08 | [Rede e "Configurador de IP"](docs/08-rede-configurador-ip.md) | O sequestro local de 172.65.175.75 e os efeitos colaterais |
| 09 | [Riscos e recomendações](docs/09-riscos-e-recomendacoes.md) | O que é seguro, o que não é, o que fazer |
| 10 | [Binários, hashes e assinaturas](docs/10-binarios-hashes.md) | Tabela completa, verificação Authenticode |
| 11 | [Metodologia e reprodução](docs/11-metodologia.md) | Ferramentas, comandos, scripts em [`scripts/`](scripts/) |
| 12 | [Próximos passos: análise dinâmica](docs/12-analise-dinamica.md) | Como observar o `bridge.dll` em uma VM |
| 13 | [Interior do bridge.dll](docs/13-bridge-interno.md) | Análise estática do VMProtect: hooks, protocolo, envio de pacotes, offsets |
| 14 | [Captura do tráfego](docs/14-captura-trafego.md) | Opcodes reais do client puro (andar, atacar, skill, item) e o byte de verificação |
| 15 | [Passo a passo](docs/15-passo-a-passo.md) | Como a automação de terceiros funciona, ponto a ponto, e como projetar uma ponte própria |
| 16 | [Cadeia de execução](docs/16-cadeia-de-execucao.md) | Árvore de processos e como as ações saem de forma automática (laço de IA → frame S → DLL) |
| 17 | [Checksum LATAM](docs/17-checksum-latam.md) | ABI da DLL legível, vetores capturados, as duas rotas e o que falta para o modelo |

---

## Escopo e limites

- **Analisado:** `KoreLauncher.exe` em duas versões (a baixada e a que o auto-update instalou), os arquivos que ele gera na instalação (OpenKore, plugins, `%LOCALAPPDATA%\KoreLauncher`) e os três arquivos que ele coloca na pasta do Ragnarok.
- **Não analisado:** o conteúdo atual do servidor de update (bloqueado no ambiente de análise) e o código interno do `bridge.dll` protegido por VMProtect.
- **Não incluído neste repositório:** binários e código-fonte de terceiros, chaves de API embutidas e qualquer dado pessoal. Só documentação, hashes e os scripts de análise escritos para este trabalho.

## Aviso

Material para fins de **análise de segurança e interoperabilidade**. O uso de bots viola os termos de serviço da maioria dos servidores de Ragnarok Online e pode resultar em banimento. O autor não é advogado. As afirmações sobre terceiros são baseadas apenas em evidências técnicas reproduzíveis, listadas em [docs/10](docs/10-binarios-hashes.md) e [docs/11](docs/11-metodologia.md).
