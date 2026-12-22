# Códice de Alepo: transcrição consonantal

Transcrição auditável das consoantes do Códice de Alepo, em OSIS. O método está em [METODO.md](METODO.md).

**Estado:** esqueleto com um exemplo de 9 linhas (Dt 33:11–14). O exemplo só demonstra o fluxo: a leitura B e as decisões são sintéticas. Nenhum texto foi revisado por pessoas.

## Refazer tudo a partir de um clone

Requer Python 3.9 ou mais recente e internet na primeira execução.

```
python3 aleppo.py controle
python3 aleppo.py verificar
python3 -m unittest discover testes
```

`verificar` confere os hashes, recalcula as divergências, exige as decisões e refaz o OSIS byte a byte.

## Acrescentar uma coluna

1. Registre-a em `colunas.csv`.
2. Grave `leituras/COLUNA/A.txt`, `B.txt` e os respectivos `.json`.
3. `python3 aleppo.py comparar COLUNA`
4. Preencha `decisoes/COLUNA.csv`.
5. `python3 aleppo.py montar COLUNA` e `python3 aleppo.py verificar`

O teste cego requer `pip install opencv-python-headless` e uma imagem baixada por você.

## Licenças

Sugeridas, a confirmar por quem publicar: código em MIT; transcrição e decisões em CC0. O controle (OSHB, CC BY 4.0) é baixado, não redistribuído. As imagens não fazem parte do repositório.
