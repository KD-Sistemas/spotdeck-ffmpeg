# Diagnóstico e integração futura

Base inspecionada: `Archive(20261207-183333).zip`, Player 1.0.45. O `package-lock.json` trava `ffmpeg-static` 5.3.0. O `electron-builder.yml` desempacota `node_modules/ffmpeg-static` do ASAR e os jobs macOS verificam a presença e arquitetura nesse caminho. Windows x64/ia32 fazem `npm ci` antes da seleção de arquitetura do Electron Builder; risco de incorporação do binário x64 no instalador ia32, ainda não confirmado. Linux prioriza FFmpeg do sistema em `electron/modules/ffmpeg.ts`. O ZIP anterior `ffmpeg-static.zip` continha um executável macOS ARM64 nonfree; isso não identifica o binário de cada release pública. Não é necessário transferir instaladores ao ChatGPT: a auditoria pode ser feita localmente pelo Hermes, em paralelo à homologação.

## Matriz funcional

| Arquivo/área | Requisitos preservados pela receita |
|---|---|
| `electron/handlers/handleEncodeAudio.ts` | Entrada WebM; MP3 LAME VBR, Ogg Vorbis, WAV PCM s16le, WebM stream copy |
| `electron/handlers/handleAnalyzeLoudness.ts` | `loudnorm`, JSON no stderr, saída null |
| `electron/handlers/handleStreaming.ts` | PCM/Opus de WebM pipe, MP3, AAC ADTS, Opus Ogg; stereo; `icecast`, `http`, `https`, `tcp`, `tls`, opções de PUT/basic/chunked/Expect; streaming para arquivo |
| `electron/modules/voice/audio/FfmpegPostProcessor.ts` | `loudnorm`, `ebur128`, WAV mono 22050 Hz e MP3 mono 44100 Hz 128 kbps; compatibilidade com áudio Piper |
| `electron/modules/studio/render/ffmpegAudio.ts` | PCM float32, `pan`, 44100 Hz estéreo, `loudnorm` em duas passagens, `aresample`, `volume`, `alimiter`, pico verdadeiro; WAV PCM16, MP3 192 kbps |
| `electron/modules/studio/media/WaveformService.ts` | Decodificação PCM por pipe, forma de onda |
| `electron/modules/ffmpeg.ts` | Resolver central, executável externo; não há chamadas FFprobe identificadas |

Mantidos codecs, muxers, demuxers, filtros e protocolos nativos habilitáveis sob LGPL, sem `--disable-everything`. Bibliotecas externas deliberadamente restritas às listadas no lock. Capacidades de vídeo, filtros ou dispositivos que dependiam de outras bibliotecas externas não são prometidas; comparar inventário de produção antes de aprovar a substituição. A reprodução/mixagem em WebAudio e metadados por music-metadata não precisam de alteração por esta entrega. Nenhuma alteração de parâmetros de áudio.

## Integração futura (não aplicada)

1. Aprovar os cinco executáveis e o material de licenciamento. Aprovar explicitamente a versão selecionada.
2. No repositório do Player, usar uma credencial de leitura de escopo mínimo (GitHub App ou fine-grained PAT autorizado na organização) para obter os assets privados do repositório `spotdeck-ffmpeg`; `GITHUB_TOKEN` do Player normalmente não concede acesso ao outro repositório privado. Nunca incorporar token ao aplicativo ou ao instalador. Fixar versão, identidade de release e SHA-256 esperado em arquivo versionado no Player; não confiar somente no hash baixado junto do ZIP. A credencial e os hashes aprovados ainda não foram configurados.
3. Obter o alvo explicitamente por arquitetura de empacotamento, não por arquitetura do runner. Validar arquivo, manifesto, assinatura/proveniência quando adotada, licença e arquitetura antes do empacotamento. Verificar os mesmos dados no executável já empacotado antes de `gh release upload`; macOS pode alterar hash na assinatura, então registrar e validar o hash do estágio final com cadeia de custódia documentada.
4. Avaliar `extraResources` para disponibilizar o executável em `process.resourcesPath/ffmpeg/ffmpeg[.exe]` e os avisos ao lado. O desenvolvimento local deve resolver uma cópia homologada da arquitetura corrente. Remover `ffmpeg-static` do `package.json` e do lockfile, ajustar `electron-builder.yml`, `electron/modules/ffmpeg.ts` e mensagens que mencionam `ffmpeg-static`. Não usar FFmpeg global por padrão em Linux. Preservar contratos do resolver e erros operacionais.
5. Alterar minimamente `release.yml`, sem modificar `deploy.yml`, nomes de instaladores, manifests, blockmaps, registro no Core ou atualização automática. Não aplicar até aprovação. O cliente não instala dependências adicionais.

## Auditoria de produção independente

O Hermes poderá extrair cada instalador correspondente à versão publicada e registrar tag, commit, asset, SHA-256 do instalador e executável (separados), `-version`, `-buildconf`, `-L`, arquitetura, dependências e caminho interno. Não é necessário anexar os executáveis. Um relatório pequeno basta. Se houver artefato confirmado como nonfree, recomendar suspensão da redistribuição correspondente e avaliação jurídica; não apagar releases ou alterar links por conta própria.

## Conferência do snapshot do Player de 15/12/2026

O pacote `Archive(20261215-231727).zip` contém `package.json`, `electron-builder.yml` e o código Electron; `release(1).yml` e `deploy(1).yml` foram recebidos separadamente. `package-lock.json` não veio nesse snapshot. O Player 1.0.45 ainda declara `ffmpeg-static` ^5.3.0, desempacota-o via `asarUnpack` e resolve o binário centralmente em `electron/modules/ffmpeg.ts` (Linux ainda prioriza o sistema). Há duas mensagens específicas em `handleStreaming.ts`. O workflow de release já compila o web uma vez e reutiliza `dist`/`dist-electron` nas cinco plataformas, mas instala dependências em cada job. As verificações de macOS apontam para `node_modules/ffmpeg-static`; Windows ia32 deve receber binário ia32 explicitamente. Não alterar o deploy do servidor neste ciclo.

Não acionar `release:patch` ou tags para teste: o workflow atual cria uma release não explicitamente em rascunho, envia assets e registra o canal stable no Core de produção. Antes de integrar, separar homologação de publicação e fixar os binários aprovados; não recompilar FFmpeg nos builds normais do Player. A substituição depende de executáveis reais, hashes aprovados e do lockfile atual. Nenhum arquivo do Player foi modificado nesta correção da receita.
