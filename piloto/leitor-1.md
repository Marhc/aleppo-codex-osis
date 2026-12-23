# Um leitor automático independente: primeiro teste, só consoantes

22/12/2026. O modelo **BiblIA** (Daniel Stökl Ben Ezra, [10.5281/zenodo.5468286](https://doi.org/10.5281/zenodo.5468286), CC BY-SA 4.0), feito para manuscritos hebraicos medievais, leu as 39 linhas do [piloto](README.md) no programa Kraken 7.3, sem nenhum treino com Alepo. O teste roda no próprio GitHub ([testar-leitor](../.github/workflows/testar-leitor.yml)); o modelo e as fotos são baixados na hora e não ficam no repositório.

O gabarito são as leituras seladas do piloto, em que não se achou erro de letra. Formas finais e comuns contam como iguais. Contam também as 3 letras anuladas no fim da linha 12 de Jeremias, que estão visíveis.

## Resultado

| Recorte da linha | Jeremias | Sofonias | 1 Reis | Todos (613 letras) |
|---|---|---|---|---|
| Só a faixa das letras | 7,8% | 0,9% | 6,8% | **5,1%** |
| Faixa com vogais e acentos | 11,2% | 9,7% | 40,3% | 19,7% |

- 22 das 39 linhas saíram sem nenhum erro.
- O erro mais comum é yod lido como vav (11 casos). Neste códice, as duas letras são quase iguais.
- Três letras a mais vêm de enfeites de fim de linha.
- As duas linhas borradas de 1 Reis (6 e 13) concentram boa parte dos erros desse trecho.
- Em Jr 1:4, o modelo leu `לאמו` em vez de `לאמר`. A última letra está espremida na margem e parece mesmo um vav: é o tipo de lugar que um revisor deve olhar.

Os recortes foram três, escolhidos antes do teste; o terceiro, com a linha de referência na base das letras, deu o mesmo resultado do primeiro.

## O que isso permite

- Ele não serve como única leitura, mas serve como **segunda leitura das consoantes**. Não conhece o texto bíblico de cor, erra em lugares diferentes dos de uma IA geral, e com versões fixas repete o mesmo resultado.
- Ele **não lê vogais nem acentos**. Para isso seria preciso treiná-lo com páginas de Alepo.

## Limites

39 linhas de três páginas, com as posições das linhas marcadas à mão. O gabarito ainda não tem duas revisões humanas.
