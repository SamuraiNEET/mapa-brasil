# Mapa do Brasil para GPS

Dados do mapa usado pelo app rotas-onibus: ruas com sentido (mão única e mão dupla), velocidade, comércio, locais, pontos de ônibus e semáforos.

- `mapa.json`: versão, tamanho das partes e nomes dos arquivos.
- `2026-12-16/`: dois arquivos PMTiles (`base` e `locais`) divididos em partes de 45 MB.
- `gerador/`: programas que geram o mapa. Ordem: `dl.py all`, `ocean.py`, `term.py` e `termgen.py` (terminais de Campo Grande), `fix.py` com cada tabela, `Mapa.java base` e `Mapa.java locais` (Java 25 e planetiler.jar 0.11.2), `pack.py`, `parts.py`. `verif.py` confere o sentido das ruas.

Fonte: Overture Maps, versão 2026-12-16.0. Ruas, água e áreas: © colaboradores do OpenStreetMap, licença ODbL. Locais: Overture Maps Foundation, licença CDLA Permissive 2.0 e outras indicadas pela Overture.

## Pontos de ônibus de Campo Grande
Vêm da lista feita pelo dono do app (`gerador/pontos.parquet`: nome, linhas e posição de 4.011 pontos), e não dos dados abertos. Os pontos dos dados abertos na mesma área ficam de fora por `gerador/ignorar.txt`. Na atualização anual, copie `pontos.parquet`, `terminais.parquet` e `ignorar.txt` para a pasta `ov/` antes de gerar o mapa.

`gerador/pontos.py` põe cada ponto a 1 m do meio-fio, do lado da rua em que ele já estava: lê `pontos_original.parquet` (posições como vieram do app) e grava `pontos.parquet`. Rode de novo quando as ruas ou a lista mudarem. A largura das vias é a tabela `LARGURA` de `mapa-brasil.js`; as duas precisam ser iguais.
