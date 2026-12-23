# Códice de Alepo: vogais e acentos a partir das imagens

[English](README.md) | **Português**

Transcrição aberta e auditável, em OSIS, em três camadas: consoantes, vogais e texto completo com acentos. O qere da margem vai em nota nas três. O raciocínio está em [METODO.md](METODO.md).

**Estado:** ferramenta pronta e três trechos curtos (39 linhas) em nível `provisorio`: Jr 1:3–7, Sf 2:5–9 e 1Rs 11:23–26. Cada um tem duas leituras, a de uma IA geral e a de um [modelo treinado em Alepo](piloto/leitor-2.md), e um revisor humano decidiu todos os pontos apontados ([detalhes](piloto/revisao-3.md)). Nada está em nível `revisto`, que pede um segundo revisor. Os dois exemplos de Dt 33 só demonstram o fluxo; uma das leituras deles é sintética.

## Quero só ajudar a revisar

Não precisa instalar nada nem saber programar. Precisa ler hebraico com vogais e acentos.

1. Baixe o repositório (botão **Code**, depois **Download ZIP**) e abra `revisao/COLUNA.html` no navegador.
2. Baixe a imagem pelo endereço que a página mostra e abra-a ali. Ela não sai do seu aparelho.
3. Para cada item, escolha o que está escrito na imagem.
4. Baixe o CSV e envie-o para `decisoes/COLUNA/` (no GitHub: **Add file**, **Upload files**).

Não olhe as decisões de outro revisor antes de terminar as suas.

## Quero refazer tudo

Requer Python 3.9 ou mais recente, sem bibliotecas extras, e internet na primeira vez.

```
python3 aleppo.py verificar
python3 aleppo.py estado
```

## Quero transcrever uma coluna

1. Acrescente-a em `colunas.csv`.
2. `python3 aleppo.py novo COLUNA`
3. Preencha `leituras/COLUNA/A.txt` e `B.txt` com dois leitores diferentes, usando `prompts/leitura.md`. Depois, `A-margem.txt` e `B-margem.txt`, com `prompts/margem.md`.
4. `python3 aleppo.py registrar COLUNA A nome-do-leitor versao` e o mesmo para `B`, `A-margem` e `B-margem`.
   Em vez de um segundo leitor do texto, dá para usar o [modelo treinado](https://github.com/Marhc/aleppo-codex-osis/releases/tag/leitor-v1): no GitHub, rode a automação **segunda-leitura** com o nome da coluna; ou, no seu computador, `pip install -r leitor/requisitos.txt` e `python3 leitor/ler.py COLUNA`. Ele grava e sela `B.txt`. Não lê as margens.
5. `python3 aleppo.py gerar COLUNA`
6. Revise em `revisao/COLUNA.html`, ponha o CSV em `decisoes/COLUNA/` e rode `gerar` de novo.

`estado` sempre diz qual é o próximo passo.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `leituras/` | leituras brutas, seladas |
| `decisoes/` | um CSV por revisor; `desempate.csv` para a terceira pessoa |
| `divergencias/`, `revisao/`, `saida/` | geradas; não edite |

## Licenças

© 2026 Marcio Henrique Coutinho. O código, os documentos e as instruções estão em MIT ([LICENSE](LICENSE)). O modelo treinado, em Releases, está em CC BY-SA 4.0 ([leitor/MODELO.md](leitor/MODELO.md)). A transcrição e as decisões (`leituras/`, `decisoes/`, `saida/`, `colunas.csv`) estão em CC0 1.0 ([LICENSE-DATA](LICENSE-DATA)); quem envia leituras ou decisões aceita publicá-las assim. O controle (OSHB, CC BY 4.0) é baixado, não redistribuído, mas trechos curtos dele aparecem em `divergencias/` e `revisao/`: Original work of the Open Scriptures Hebrew Bible available at https://github.com/openscriptures/morphhb. As imagens não fazem parte do repositório.
