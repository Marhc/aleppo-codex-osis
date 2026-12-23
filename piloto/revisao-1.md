# Quanto erro uma releitura completa deixa passar?

22/12/2026. Um revisor que lê hebraico com vogais e acentos conferiu, no celular, as 39 linhas (152 palavras) do [piloto](README.md), uma a uma, contra a foto. Antes, um programa plantou 18 erros em lugares sorteados. O revisor sabia que havia erros plantados, mas não quantos nem onde, e o gabarito só foi aberto depois da resposta (SHA-256 `335f09cc1137019d6a27c6ca81749fe4fe2632587772afd4cc1c9e5cd273bc56`).

## Resultado

| Tipo | Plantados | Corrigidos |
|---|---|---|
| Vogais e dagesh | 6 | 3 |
| Acentos e gaʿya | 8 | 4 |
| Letras parecidas | 4 | 1 |
| **Total** | **18** | **8 (44%; intervalo de 95%: 22% a 69%)** |

Por trecho: Jeremias 4 de 7, Sofonias 3 de 4, 1 Reis 1 de 7. O trecho de 1 Reis tinha a foto pior e foi o último; não dá para separar as duas causas.

- As 8 correções estavam certas. Houve 1 alteração indevida, numa palavra que tinha erro plantado: os dois pontos do sheva da linha de cima foram lidos como zaqef.
- O revisor não apontou nenhum erro novo na leitura do piloto. Como mais da metade dos plantados passou, isso prova pouco.
- A comparação automática com o controle aponta os 18 plantados, entre 28 palavras apontadas de 152. Isso é esperado: quase todo erro sorteado se afasta do Leningrado. O que ela não vê é o erro que coincide com ele.

## Conclusão

Uma única releitura de texto já escrito não serve para certificar uma coluna nem para medir a taxa de erro. O método mudou: a conferência completa da amostra passa a exigir duas pessoas, com erros plantados.

## Limites

Um revisor, um dia, 18 erros. Os lugares plantados foram escolhidos onde a leitura do piloto e o MAM concordam; as 10 palavras que não foram corrigidas foram reconferidas na foto por quem fez a leitura, não por terceiros.

## Em andamento

Um segundo teste mede a outra forma de revisar, a que a ferramenta usa: uma palavra por vez, com opções e sem dizer de onde vieram. São 33 palavras de outras colunas das mesmas páginas. SHA-256 do gabarito: `0ce3b44979766959690b7a835113be9106fe5452dff5044dc784ebc3c4d60a6b`.
