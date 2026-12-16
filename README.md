# SpotDeck FFmpeg

Distribuição independente do executável FFmpeg para o SpotDeck Player e Studio. Repositório público: `KD-Sistemas/spotdeck-ffmpeg`.

**Versão candidata inicial:** `v6.1.7-sd.1`. Este pacote contém a receita de compilação e verificação, não binários já compilados ou homologados. Nenhuma alteração no repositório do Player é necessária para a primeira execução.

## Instalação no GitHub

1. Crie o repositório `spotdeck-ffmpeg` na organização `KD-Sistemas`, com branch `main`, sem README inicial caso vá enviar o projeto via Git.
2. Extraia este ZIP e abra a pasta `spotdeck-ffmpeg`. Inclua os arquivos ocultos `.github` e `.gitignore`.
3. Envie o conteúdo para `main` com seu procedimento habitual. Alternativamente, para uma pasta recém-extraída e um repositório remoto vazio:

```bash
git init -b main && git add . && git commit -m "Distribuição própria do FFmpeg" && git remote add origin git@github.com:KD-Sistemas/spotdeck-ffmpeg.git && git push -u origin main
```

4. Em **Actions**, selecione **Compilar FFmpeg SpotDeck**, escolha **Run workflow**, branch `main`. Em `alvo`, escolha apenas a variante necessária (padrão `win32-x64`). Deixe `criar_rascunho` desmarcado. O job de fontes autentica os insumos, e apenas o alvo escolhido compila; Windows também executa a verificação nativa correspondente.
5. Baixe os artefatos `release-<alvo>` aprovados e um `release-sources` do mesmo commit. `windows-input-*` são intermediários; `diagnostics-*` contém relatórios de falha, não executáveis distribuíveis. Não execute `todos` para corrigir uma plataforma isolada.
6. Guarde as cinco variantes do mesmo commit e um pacote de fontes em uma pasta única, com os respectivos arquivos `.sha256` (sem subpastas). Na raiz do repositório daquele commit, execute `python3 scripts/check-release.py /caminho/para/pasta`. O verificador exige exatamente as cinco variantes, fontes, hashes e identidade de commit correspondentes. Não misture artefatos de commits distintos. Não é necessário recompilar para reunir os artefatos. A criação manual de um rascunho a partir desse conjunto validado e sua publicação dependem de autorização separada. O modo `todos` com `criar_rascunho` marcado permanece disponível e compila todas as plataformas antes de criar um rascunho.

### Primeira execução após a correção

A execução inicial foi cancelada depois de falhas no Vorbis (macOS) e na descoberta do Opus (Windows). A receita retira a opção antiga `-force_cpusubtype_ALL` do configure do Vorbis em Darwin, seleciona explicitamente o `pkg-config` do host com busca limitada ao prefixo da variante e verifica a ligação das funções Opus antes de compilar as dependências mais demoradas. Se a configuração do FFmpeg falhar, a CI conserva os relatórios. Nenhum binário da tentativa cancelada deve ser considerado aprovado.

## Revalidar Windows sem recompilar

Quando o build Windows concluir e apenas a verificação nativa falhar, use **Actions → Revalidar FFmpeg Windows existente → Run workflow**, na branch `main`. Informe `run_id` (número da URL `/actions/runs/<ID>`, não o número `#` da interface) e `alvo`. A execução original precisa estar concluída, pertencer a este repositório e à main, ter a receita de compilação inalterada e conservar o artefato `windows-input-<alvo>` (7 dias). O workflow usa apenas o runner Windows, sem baixar novamente as fontes ou compilar.

Todas as verificações existentes continuam obrigatórias. Em caso de sucesso, `revalidated-<alvo>` contém o pacote técnico candidato. Em caso de falha, `diagnostics-revalidation-<alvo>` preserva os relatórios, incluindo `windows-dlls.txt` com a lista completa. `reports/revalidation.txt` distingue o commit do build, o commit da verificação e a execução original. Não altera o `buildCommit` do manifesto. Guarde também `release-sources` da execução original. O verificador padrão continua exigindo um único commit. A consolidação abaixo permite exclusivamente a combinação de commits com receitas e insumos idênticos, revalidação comprovada e fontes correspondentes separadas. Nunca publique automaticamente.

## Consolidar a primeira release sem recompilar

Em **Actions → Consolidar FFmpeg existente → Run workflow**, na main, os valores padrão identificam os builds #4 (Windows x64 original), #5 (ia32), #6 (Linux), #7 (ARM64), #8 (Intel) e a revalidação Windows #1. São números dos workflows, não IDs da URL. Não é necessário baixar arquivos manualmente. O workflow recupera somente os artefatos selecionados, verifica a procedência, os hashes e as fontes, e cria um rascunho. Não dispara builds, não sobrescreve releases e não publica. Os artefatos precisam continuar disponíveis (retenção de 14 dias para os pacotes).

O arquivo `-sources.tar.gz` corresponde ao commit comum das quatro variantes atuais; `-sources-<commit>.tar.gz` preserva as fontes e receita originais do Windows x64 revalidado. O manifesto de cada variante identifica o commit correspondente. A combinação exige diferenças limitadas ao verificador e à documentação já conhecidos, insumos idênticos e prova da revalidação. O rascunho não é uma release pública utilizável pelo Player sem autenticação; publique somente após homologação e revisão de conformidade autorizadas.

## Variantes

| Alvo | Build | Verificação de execução |
|---|---|---|
| darwin-arm64 | macos-latest (ARM64 exigido) | macOS ARM64 |
| darwin-x64 | macos-15-intel | macOS Intel |
| linux-x64 | ubuntu-22.04 x64 | Linux x64 |
| win32-x64 | MinGW-w64 x86_64 em Ubuntu 22.04 | Windows x64 |
| win32-ia32 | MinGW-w64 i686 em Ubuntu 22.04 | Windows x64 via WOW64 |

A verificação ia32 sob WOW64 não substitui homologação em Windows de 32 bits. O alvo Linux x64 corresponde à expectativa do workflow atual (runner x64 e empacotamento sem `--arch` explícito); validar na release real. A escolha de Ubuntu 22.04 procura limitar a exigência de glibc a uma base anterior à dos runners mais recentes, mas a compatibilidade deve ser confirmada pelos símbolos e pelo sistema mínimo suportado. macOS usa alvo de implantação 11.0, sem prometer que todas as dependências e o Electron suportem essa versão; verificar em sistema mínimo efetivo.

## Artefatos

Cada `spotdeck-ffmpeg-v6.1.7-sd.1-<alvo>.zip` contém `ffmpeg` ou `ffmpeg.exe`, `VERSION`, `manifest.json`, `licenses/` e `reports/`. Há um arquivo `.zip.sha256` ao lado. O pacote `spotdeck-ffmpeg-v6.1.7-sd.1-sources.tar.gz` contém fontes oficiais, assinaturas, hashes verificados e receita do mesmo commit, além do `.sha256` correspondente. Conservar também os cinco pacotes de plataforma: incluem configurações geradas e versões das ferramentas, inclusive os arquivos GNU config usados para LAME.

## Compilação local independente (opcional)

Requer Python 3.11+, Bash, curl, GnuPG, make, automake, compilador C/C++, NASM, Perl e pkg-config. Para macOS, Xcode Command Line Tools; para Windows, compilação cruzada a partir de Linux com MinGW-w64. Use uma cópia limpa do repositório, em caminho sem espaços (as ferramentas autotools/pkg-config nem sempre lidam com espaços no prefixo de build).

```bash
python3 scripts/sources.py fetch sources
```

```bash
bash scripts/build.sh darwin-x64
```

```bash
python3 scripts/package.py darwin-x64
```

Substitua `darwin-x64` pelo alvo compatível com a máquina. Para Windows, copie a pasta `dist/<alvo>` a uma máquina Windows, execute `python scripts/verify.py <alvo> dist/<alvo>` antes de empacotar. A receita também pode ser executada a partir do pacote de fontes extraído, que contém o identificador do commit em `build-commit.txt`. Para reproduzir os arquivos GNU config, defina `SPOTDECK_GNU_CONFIG_DIR` para o diretório `reports/gnu-config` do pacote original. As ferramentas e SDKs dos runners não são fixados por digest: insumos versionados e configuração registrada não equivalem a reprodução byte a byte.

## Documentação

- [Diagnóstico e integração futura](docs/DIAGNOSTICO-E-INTEGRACAO.md)
- [Homologação](docs/HOMOLOGACAO.md)
- [Licenciamento e fontes](docs/LICENCIAMENTO.md)
- [Manutenção e versões](docs/MANUTENCAO.md)
