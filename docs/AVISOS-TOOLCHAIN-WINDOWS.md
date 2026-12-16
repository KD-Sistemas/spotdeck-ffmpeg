# Avisos adicionais — executáveis Windows

Os relatórios `reports/toolchain.txt` e `reports/mingw-libssp.txt` dos executáveis v6.1.7-sd.1 registram a compilação cruzada em Ubuntu 22.04 com GCC MinGW 10.3.0 (`10.3.0-14ubuntu1+24.3`), MinGW-w64 (`8.0.0-1`) e o runtime estático libssp do GCC. O GNU Binutils utilizado é 2.38; a ferramenta de compilação não é distribuída como executável neste pacote.

Os avisos em `licenses/toolchain/gcc/` incluem GPLv3, GCC Runtime Library Exception 3.1 e o copyright do pacote Ubuntu gcc-mingw-w64-base na versão registrada. A exceção aplica-se aos arquivos que a declaram e às condições de compilação elegível; não substitui as licenças dos módulos independentes. `libssp` possui avisos próprios de vinculação nas fontes GCC. Os avisos em `licenses/toolchain/mingw-w64/` incluem os textos upstream COPYING/AUTHORS da versão 8.0.0 e o copyright do pacote Ubuntu mingw-w64-common correspondente. Os materiais são preservados sem tradução ou edição.

Referências de obtenção e verificação:

- GCC: https://gcc.gnu.org/ ; https://github.com/gcc-mirror/gcc/tree/releases/gcc-10.3.0/libssp ; https://www.gnu.org/licenses/gcc-exception-3.1.html
- Pacote Ubuntu GCC MinGW: https://packages.ubuntu.com/jammy/gcc-mingw-w64 ; versão `10.3.0-14ubuntu1+24.3`, fonte correspondente Ubuntu em https://launchpad.net/ubuntu/+source/gcc-mingw-w64/10.3.0-14ubuntu1+24.3
- MinGW-w64: https://github.com/mingw-w64/mingw-w64/tree/v8.0.0 ; https://www.mingw-w64.org/
- Pacote Ubuntu MinGW-w64: https://packages.ubuntu.com/jammy/mingw-w64-common ; versão `8.0.0-1`, fonte correspondente Ubuntu em https://launchpad.net/ubuntu/+source/mingw-w64/8.0.0-1

As versões exatas e os hashes dos arquivos adicionados constam de `reports/toolchain-notices.json`. Esta complementação preserva todos os arquivos originais, inclusive o manifesto e o executável; somente o hash do ZIP muda. Não constitui parecer jurídico nem substitui a conferência dos avisos de arquivos específicos do runtime, das condições LGPL de distribuição, dos direitos de substituição e das fontes correspondentes efetivamente exigidas. Os pacotes de fontes FFmpeg da release não incluem a fonte integral do toolchain. Se material adicional for exigido, preservá-lo junto à versão antes de disponibilizar a distribuição aos destinatários.
