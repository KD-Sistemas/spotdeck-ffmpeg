# Manutenção

`VERSION` identifica versão upstream e revisão da distribuição: `v6.1.7-sd.1`. Alterar revisão quando mudar insumo, opção ou ferramenta relevante. Não sobrescrever assets de versão já publicada; usar outra revisão e homologar novamente. O workflow não executa em pushes/tags comuns, somente sob acionamento manual. Um rascunho preexistente deve ser administrado explicitamente pelo responsável.

## Base e fontes

- FFmpeg 6.1.7, lançado em 02/12/2026: https://ffmpeg.org/download.html . A escolha mantém a família 6.1 do pacote anterior. A receita autentica o tarball pela chave oficial `FCF986EA15E6E293A5644F10B4322F04D67658D8`, registra o SHA-256 e conserva a assinatura. Não foi obtido hash fixo independente nem commit Git upstream nesta entrega; a identidade do insumo é a release assinada e o hash efetivo registrado. A autenticação acontece no job de fontes e é repetida em cada build. Não substituir assinatura por hash baixado junto sem revisão.
- Opus 1.6.1: https://opus-codec.org/downloads/ .
- Ogg/Vorbis: https://xiph.org/downloads/ .
- LAME 3.100: https://sourceforge.net/projects/lame/files/lame/3.100/ .
- OpenSSL 3.5.10: https://github.com/openssl/openssl/releases/tag/openssl-3.5.10 ; digest oficial do asset em https://github.com/openssl/openssl/releases/expanded_assets/openssl-3.5.10 .
- zlib 1.3.2: https://www.zlib.net/?source=dplot ; archive fossil. Versão fixada, sem alegar que seja a revisão mais recente.

Os digests das dependências foram consultados nas fontes acima; a primeira execução verifica os bytes realmente baixados. Versões das ferramentas, compiladores e imagens de runner variam; os relatórios registram o ambiente. A receita usa ações oficiais por versão principal (não SHA imutável), ponto a endurecer após a primeira homologação e revisão da organização. Não alegar build bit a bit reproduzível. A execução no GitHub pode consumir minutos do plano privado, especialmente macOS; verificar a franquia da organização.

A cada manutenção, revisar alertas de segurança e suporte upstream (FFmpeg, OpenSSL e demais), atualizar lock e impressão digital quando necessário mediante verificação oficial, incrementar `VERSION`, executar as cinco variantes, revisar inventário/links e homologar. Não recompilar FFmpeg a cada release do Player. A versão homologada e os hashes esperados devem ficar fixados no Player posteriormente.

## Compilação econômica após a primeira tentativa

Use `alvo` para compilar individualmente e mantenha o mesmo commit durante a coleta das variantes. Priorize Windows x64, depois Windows ia32 e Linux x64, deixando os runners macOS para depois. Preserve os artefatos antes que expirem. O `check-release.py` valida o conjunto completo obtido em execuções separadas; não precisa recompilar para montar o conjunto. Se a receita mudar, o verificador não aceita misturar commits, mesmo se `VERSION` continuar igual. A primeira versão candidata ainda não teve publicação; permanece `v6.1.7-sd.1`.

Em macOS, a receita remove `-force_cpusubtype_ALL` do configure do Vorbis, opção legada incompatível com o linker atual. Para Windows, informa explicitamente `--pkg-config` ao configure do FFmpeg, preservando o isolamento por prefixo e o vínculo estático. A prova antecipada de ligação do Opus e os relatórios de falha não substituem a verificação nativa ou homologação manual. As alterações ainda precisam passar pela CI.

## Segunda tentativa Windows — 15/12/2026

O Opus 1.6.1 foi localizado pelo pkg-config, mas o teste de vinculação falhou com `__memcpy_chk` e `__memset_chk`. A receita verifica o arquivo estático libssp.a do MinGW e seus símbolos antes da compilação, registra o caminho e os símbolos, declara `-lssp` em `Libs.private` do opus.pc instalado somente para Windows e mantém `--static` no pkg-config e `-static` no linker. O Opus e sua prova de vinculação passam a anteceder Ogg/Vorbis, LAME, zlib e OpenSSL. O arquivo opus.pc efetivo fica nos relatórios. Não desabilitar as proteções de memória. A verificação de DLLs já existente permanece obrigatória. A correção ainda precisa passar pela CI; executar apenas win32-x64 inicialmente. Não misturar artefatos de commits diferentes.

## Terceira tentativa Windows — 15/12/2026

A execução #4, commit `440fed4`, concluiu a compilação Windows x64. A verificação nativa parou na lista de DLLs por `AVICAP32.dll`, biblioteca de captura multimídia do Windows documentada pela Microsoft (https://learn.microsoft.com/pt-br/windows/win32/api/vfw/nf-vfw-capcreatecapturewindowa). O verificador aceita explicitamente essa DLL, registra a lista completa e reúne todos os nomes não autorizados em uma única falha. Não aceita novas DLLs por aproximação nem altera a receita. As verificações de execução ainda precisam concluir.

O workflow manual de revalidação recupera o artefato intermediário da execução original sem compilar novamente, verifica origem e commit e exige a receita inalterada. O manifesto conserva o commit original e os relatórios registram o commit do verificador. Não publica releases; o conjunto final ainda exige um único commit de build e as fontes correspondentes. O repositório tornou-se público; runners padrão não consomem franquia privada, mas a revalidação também evita tempo de compilação desnecessário.

## Consolidação da Rodada de CI de 15/12/2026

Windows x64 (build #4, commit 440fed4) foi revalidado no workflow #1; Windows ia32, Linux e macOS passaram nos builds #5–8 (commit 11270b5). O workflow `consolidate-release.yml` reaproveita os artefatos, exige origem e conclusão esperadas, valida SHA-256 e receitas equivalentes, conserva os dois pacotes de fontes originais e cria apenas rascunho. A opção explícita `--equivalent-recipes` do verificador exige a prova da revalidação e restringe diferenças entre commits aos arquivos conhecidos de verificação/documentação. O modo padrão permanece estrito. Não é uma autorização geral para misturar commits nem prova de homologação no Player. A revisão de conformidade e a publicação continuam separadas.

Na falha de consolidação de 16/12/2026, todos os artefatos foram recuperados, mas a conferência de fontes do Windows x64 foi bloqueada. O verificador agora informa os campos divergentes entre o manifesto, o relatório de fontes e o pacote de fontes correspondente, sem aceitar divergências. Em caso de falha, o coletor também consulta o artefato intermediário do build original e registra os hashes dos executáveis e a comparação dos relatórios, quando ainda disponíveis. Não há recompilação, alteração de manifestos, relaxamento de integridade ou publicação em caso de falha.

## Correção de codificação dos manifestos Windows — 16/12/2026

O diagnóstico da consolidação confirmou no Windows x64 a leitura de `sources-verified.json` em Windows-1252 em vez de UTF-8: somente `sources.ffmpeg.license` ficou com caracteres corrompidos. Os hashes do executável original, revalidado e declarado no manifesto são idênticos, e os relatórios originais coincidem com as fontes. `verify.py` e `package.py` passam a ler os arquivos explicitamente em UTF-8.

Para recuperar os artefatos existentes sem recompilar, o coletor aceita exclusivamente a transformação conhecida de `LGPL-3.0-or-later (configuração pretendida)` em sua representação incorreta Windows-1252, nas variantes Windows. Exige igualdade integral dos demais campos, recupera o artefato intermediário original, compara o relatório de fontes byte a byte, o commit e os hashes do executável, conserva o manifesto anterior e registra a correção em `reports/manifest-utf8-repair.json`. O ZIP recebe novo hash; o executável não muda. O verificador final continua exigindo igualdade integral com o pacote de fontes, hashes e proveniência. Qualquer outra divergência bloqueia a consolidação. A regra também cobre a variante ia32 se apresentar exatamente o mesmo defeito. Execute novamente `Consolidar FFmpeg existente` com os mesmos parâmetros, sem recompilar.

## Complementação de avisos Windows — 16/12/2026

Com a release v6.1.7-sd.1 em rascunho, execute `Complementar avisos Windows do FFmpeg` na main. A etapa recupera os 14 assets, valida as cinco variantes e as fontes existentes, conserva os quatro assets Windows originais em `windows-notices-backup`, obtém avisos das versões exatas registradas nos relatórios, adiciona os arquivos aos dois ZIPs sem mudar nenhuma entrada original, recalcula apenas os dois SHA-256 de ZIP e valida novamente o conjunto. Preserva também `windows-notices-updated` antes de substituir os quatro assets Windows do rascunho e confere os bytes enviados. Não compila nem publica. Não executar simultaneamente com a consolidação ou edição manual do rascunho. Em caso de falha após iniciar o upload, não publicar: os dois artefatos de backup permitem recuperar os quatro assets originais ou corrigidos sem recompilar. A operação de substituição no GitHub não é atômica. Conferir os avisos e fontes exigíveis antes da publicação. O script recusa versões diferentes de v6.1.7-sd.1 e pacotes já complementados; não repetir sobre uma release atualizada.
