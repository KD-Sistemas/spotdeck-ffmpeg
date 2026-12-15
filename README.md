# SpotDeck FFmpeg

Distribuição independente do executável FFmpeg para o SpotDeck Player e Studio. Repositório previsto: `KD-Sistemas/spotdeck-ffmpeg` (privado).

**Versão candidata inicial:** `v6.1.7-sd.1`. Este pacote contém a receita de compilação e verificação, não binários já compilados ou homologados. Nenhuma alteração no repositório do Player é necessária para a primeira execução.

## Instalação no GitHub

1. Crie o repositório privado `spotdeck-ffmpeg` na organização `KD-Sistemas`, com branch `main`, sem README inicial caso vá enviar o projeto via Git.
2. Extraia este ZIP e abra a pasta `spotdeck-ffmpeg`. Inclua os arquivos ocultos `.github` e `.gitignore`.
3. Envie o conteúdo para `main` com seu procedimento habitual. Alternativamente, para uma pasta recém-extraída e um repositório remoto vazio:

```bash
git init -b main && git add . && git commit -m "Distribuição própria do FFmpeg" && git remote add origin git@github.com:KD-Sistemas/spotdeck-ffmpeg.git && git push -u origin main
```

4. Em **Actions**, selecione **Compilar FFmpeg SpotDeck**, escolha **Run workflow**, branch `main`. Deixe `criar_rascunho` desmarcado na primeira execução. A organização precisa permitir GitHub Actions e as ações oficiais utilizadas. Não são necessários tokens adicionais para a compilação.
5. Quando terminar, confira os sete jobs de compilação/verificação (cinco builds, duas verificações Windows), além do job de fontes. Baixe os artefatos `release-*` ou consulte os logs. `windows-input-*` são intermediários, não distribuíveis. Não publique no Player.
6. Depois de verificar o primeiro resultado, caso queira criar uma release privada em rascunho, execute novamente com `criar_rascunho` marcado. O job final exige o sucesso das cinco variantes, confere os seis arquivos principais e seus hashes e cria somente um rascunho. Uma nova execução recompila; não reutiliza silenciosamente artefatos antigos. A publicação efetiva e a integração ao Player são decisões separadas.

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
