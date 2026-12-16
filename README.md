# SpotDeck FFmpeg

Distribuição independente do [FFmpeg](https://ffmpeg.org/) mantida pela KD Sistemas para processamento de áudio no SpotDeck Player e SpotDeck Studio. O componente é executado como processo separado; este repositório contém a receita de compilação, verificação e distribuição, não o código proprietário do SpotDeck.

**Versão da distribuição:** `v6.1.7-sd.1` — FFmpeg `6.1.7-spotdeck-1`.

[Versões e downloads](https://github.com/KD-Sistemas/spotdeck-ffmpeg/releases) · [Fontes e licenciamento](docs/LICENCIAMENTO.md) · [Manutenção](docs/MANUTENCAO.md)

## Plataformas

| Sistema | Arquitetura | Pacote |
|---|---|---|
| Windows | 64 bits | `spotdeck-ffmpeg-v6.1.7-sd.1-win32-x64.zip` |
| Windows | 32 bits | `spotdeck-ffmpeg-v6.1.7-sd.1-win32-ia32.zip` |
| Linux | x86_64 | `spotdeck-ffmpeg-v6.1.7-sd.1-linux-x64.zip` |
| macOS | Apple Silicon (ARM64) | `spotdeck-ffmpeg-v6.1.7-sd.1-darwin-arm64.zip` |
| macOS | Intel (x86_64) | `spotdeck-ffmpeg-v6.1.7-sd.1-darwin-x64.zip` |

As cinco variantes passaram pela verificação técnica de CI. A execução nativa no Mac Intel também foi confirmada. A homologação funcional no Player e a revisão final de distribuição são etapas distintas. Enquanto a versão estiver em rascunho, seus arquivos não estarão disponíveis para download público.

## Recursos e dependências

A distribuição é voltada à codificação, decodificação, conversão, mixagem, normalização e transmissão de áudio. Inclui suporte a MP3, AAC, Opus, Vorbis, WAV e FLAC, além de protocolos de rede e filtros de áudio. Consulte os relatórios de cada pacote para a lista efetiva de recursos. Não inclui `ffplay` nem `ffprobe`.

| Componente | Versão | Licença de referência |
|---|---|---|
| FFmpeg | 6.1.7 | LGPL-3.0-or-later nesta configuração |
| LAME | 3.100 | LGPL-2.0-or-later |
| Ogg | 1.3.6 | BSD-3-Clause |
| Vorbis | 1.3.7 | BSD-3-Clause |
| Opus | 1.6.1 | BSD-3-Clause |
| OpenSSL | 3.5.10 | Apache-2.0 |
| zlib | 1.3.2 | Zlib |

A configuração utiliza `--disable-gpl`, `--disable-nonfree` e `--enable-version3`. A licença declarada pelo executável é LGPL 3.0 ou posterior. Os demais componentes, incluindo os runtimes GCC/MinGW das variantes Windows, conservam seus próprios avisos e condições.

## Downloads e integridade

Os arquivos distribuídos ficam em [Releases](https://github.com/KD-Sistemas/spotdeck-ffmpeg/releases), separados por versão e arquitetura. Cada ZIP contém o executável, `VERSION`, `manifest.json`, `licenses/` e `reports/`. O arquivo `.sha256` correspondente permite conferir a integridade do ZIP. O manifesto registra o hash do executável, o commit de compilação e os insumos.

No macOS, por exemplo, na pasta dos dois arquivos baixados:

```bash
shasum -a 256 -c spotdeck-ffmpeg-v6.1.7-sd.1-darwin-x64.zip.sha256
```

A integração prevista com o SpotDeck Player baixa a versão e arquitetura fixadas durante o empacotamento, verifica os hashes e inclui o executável e os avisos no instalador. Não é necessário que o usuário instale o FFmpeg separadamente. A integração e sua homologação ainda não equivalem a uma versão do Player publicada.

## Código-fonte correspondente

Os pacotes de fontes e seus SHA-256 são disponibilizados junto aos executáveis da respectiva release. Para `v6.1.7-sd.1`:

- `spotdeck-ffmpeg-v6.1.7-sd.1-sources.tar.gz`: fontes e receita do commit `11270b578905702aff831cd1173cd35adaed3438` (Windows ia32, Linux x64 e macOS).
- `spotdeck-ffmpeg-v6.1.7-sd.1-sources-440fed4f508a4f06b80a9e6b7e3d689ba5693f33.tar.gz`: fontes e receita do Windows x64, cujo executável original foi revalidado sem recompilação.

Os pacotes de plataforma incluem também configurações, relatórios de compilação e arquivos GNU config. A documentação [Licenciamento e fontes](docs/LICENCIAMENTO.md) descreve a obtenção dos materiais do toolchain Windows e as condições de distribuição. Os arquivos automáticos `Source code` do GitHub não substituem os pacotes de fontes correspondentes.

## Compilar e manter a distribuição

A receita usa insumos versionados e verificados. A manutenção pode compilar apenas uma arquitetura; não é necessário recompilar este componente em cada release do Player. O histórico de compilação, revalidação e consolidação está em [Manutenção](docs/MANUTENCAO.md). Consulte também [Homologação](docs/HOMOLOGACAO.md) e [Diagnóstico e integração](docs/DIAGNOSTICO-E-INTEGRACAO.md).

Os textos de licença e avisos originais permanecem junto aos componentes. FFmpeg é um projeto independente; esta distribuição não implica endosso pelo projeto FFmpeg. Não há garantia adicional sobre os componentes de terceiros além dos termos aplicáveis.
