# Homologação

Nenhum executável foi produzido na entrega inicial do repositório. Os controles de CI são verificações técnicas do componente, não testes automáticos adicionados ao Player.

## Critérios automáticos

- Fontes por SHA-256 fixo (dependências) e assinatura PGP verificada pela impressão digital oficial fixada (FFmpeg); SHA-256 efetivo registrado no manifesto único de fontes. Os cinco builds usam o mesmo conjunto verificado.
- Arquitetura PE/Mach-O/ELF, versão, licença declarada, flags, inventários e dependências. Bibliotecas não esperadas fazem o job falhar para revisão; não contornar a lista de dependências sem entender o vínculo.
- Execução em ambiente nativo: conversões MP3, AAC, Opus, Vorbis, WAV; WebM copy; decodificação FLAC/ALAC; PCM float32, filtros e relatórios JSON/ebur128. No Windows ia32, execução em WOW64; falta máquina ia32 real.
- Hash do executável, pacote de plataforma, arquivos de fontes; conferência conjunta antes do rascunho. Não publicar estável automaticamente.

## Roteiro manual por plataforma

| Verificação | Resultado inicial |
|---|---|
| macOS ARM64, Intel, Windows x64, Windows ia32, Linux x64 | Pendente nas cinco |
| Execução sem FFmpeg global e sem conexão externa para tarefas locais | Pendente |
| MP3, AAC, Opus em destinos reais Icecast e destinos suportados pelo Player | Pendente |
| HTTPS/TLS, certificado válido/inválido, reconexão e interrupção | Pendente |
| AzuraCast PUT/basic/Expect, Shoutcast e personalizado conforme uso real | Pendente |
| Gravação MP3, Vorbis, WAV, WebM | Pendente |
| Normalização Player: JSON, valores de ganho e arquivos problemáticos | Pendente |
| Voice: WAV 22.050 Hz mono, MP3 44.100 Hz 128 kbps, LUFS e pico | Pendente |
| Studio: WAV 44.100 Hz estéreo, MP3 192 kbps, PCM, waveform, LUFS, pico, limiter | Pendente |
| Caminhos Unicode, espaços, arquivos grandes, concorrência, encerramento e latência | Pendente |
| Compatibilidade mínima de SO, assinatura macOS final, instalação e atualização | Pendente |
| Inventário comparado com o binário real em produção (formatos adicionais) | Pendente |

Usar arquivos e destinos reais de homologação, sem credenciais em logs. Comparar qualidade, desempenho e valores do processamento com o Player vigente; não exigir identidade byte a byte entre revisões. O backend OpenSSL pode se comportar de maneira diferente quanto a certificados, protocolos e trust store: o FFmpeg atual não define explicitamente `tls_verify` nas chamadas mapeadas; não alterar políticas de segurança nesta entrega. A validação das cadeias de confiança e eventuais ajustes de parâmetros exigem revisão no Player. O teste sintético não valida TLS de ponta a ponta.

Após integração aprovada, testar os instaladores efetivos em máquinas limpas e os recursos sem internet. Não liberar plataforma não homologada. O retorno operacional deverá utilizar somente uma versão conhecida e redistribuível; nunca reintroduzir um binário confirmado nonfree.
