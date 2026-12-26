# Mapa do Brasil para GPS

Dados do mapa usado pelo app rotas-onibus: ruas com sentido (mão única e mão dupla), velocidade, comércio, locais, pontos de ônibus e semáforos.

- `mapa.json`: versão, tamanho das partes e nomes dos arquivos.
- `2026-12-16/`: dois arquivos PMTiles (`base` e `locais`) divididos em partes de 45 MB.
- `gerador/`: programas que geram o mapa. Ordem: `dl.py all`, `ocean.py`, `term.py` e `termgen.py` (terminais de Campo Grande), `fix.py` com cada tabela, `Mapa.java base` e `Mapa.java locais` (Java 25 e planetiler.jar 0.11.2), `pack.py`, `parts.py`. `verif.py` confere o sentido das ruas.

Fonte: Overture Maps, versão 2026-12-16.0. Ruas, água e áreas: © colaboradores do OpenStreetMap, licença ODbL. Locais: Overture Maps Foundation, licença CDLA Permissive 2.0 e outras indicadas pela Overture.

## Pontos de ônibus de Campo Grande
Vêm da lista feita pelo dono do app (`gerador/pontos.parquet`: nome, linhas e posição de 4.011 pontos), e não dos dados abertos. Os pontos dos dados abertos na mesma área ficam de fora por `gerador/ignorar.txt`. Na atualização anual, copie `pontos.parquet`, `terminais.parquet`, `vias.parquet` e `ignorar.txt` para a pasta `ov/` antes de gerar o mapa.

As pistas de dentro dos terminais vêm dos desenhos do dono do app. `gerador/vias.py ov/vias.parquet` gera a tabela a partir dos traços e de `posicoes.json`.

`gerador/pontos.py` põe cada ponto a 1 m do meio-fio, do lado da rua em que ele já estava: lê `pontos_original.parquet` (posições como vieram do app) e grava `pontos.parquet`. Rode de novo quando as ruas ou a lista mudarem. A largura das vias é a tabela `LARGURA` de `mapa-brasil.js`; as duas precisam ser iguais.

## Mapa visto de longe (zoom 0 a 9)
`longe` é um arquivo à parte (9 MB) com as estradas principais inteiras, sem trechos descartados, e o mar em volta do Brasil. Gerar: `dlonge.py` com cada tabela (segment, water, land_use, division, division_boundary, ocean), `fix.py ../ovl/TABELA` para cada uma, `Mapa.java longe`, copiar `out/longe.pmtiles` para `VERSAO/longe.000.bin` e pôr em `mapa.json` a entrada `longe` (arquivo, bytes, zmin 0, zmax 9). Contorno, névoa e bandeiras do app: `contorno1.py`, `contorno2.py` e `bandeiras.js`, com o repositório do app como pasta de trabalho.

## Ajustes sem reenviar o mapa
`VERSAO/base-ajuste.000.bin` traz só os blocos de `base` que mudaram depois do envio (terminais e pontos de Campo Grande). O app lê este arquivo antes do principal. Gerar: `Mapa.java base` e depois `ajuste.py <base que está no ar, com as partes juntas> out/base.pmtiles <pasta do mapa-brasil>`; ele grava o arquivo e a entrada `ajuste` do `mapa.json`. Na atualização anual o mapa inteiro é refeito e o ajuste sai.
