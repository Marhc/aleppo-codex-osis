# Primeiro piloto: três trechos dos Profetas

22/12/2026. Leitor: claude-opus-5-6, uma única leitura, sem segundo leitor nem revisor humano.

## O que foi lido

| Arquivo | Trecho | Imagem (Wikimedia Commons) | Por quê |
|---|---|---|---|
| `jeremias.txt` | Jr 1:3–7, coluna do meio, linhas 1–14 | `Aleppo-HighRes2-Neviim6-Jeremiah (page 1 crop).jpg`, sha1 `b83bcc37fd112d9864121c0b2d59d941b220fb66` | página nítida, com nota `יתיר ו` |
| `sofonias.txt` | Sf 2:5–9, coluna da esquerda, linhas 1–14 | `Aleppo-HighRes2-Neviim8-TwleveMinorProphets (page 1 crop).jpg`, sha1 `2c8eed1b0313ebe66ec748ac8f0e10678239726d` | página nítida, com nota `שביתם קרי` |
| `reis.txt` | 1Rs 11:23–26, coluna da esquerda, linhas 4–14 | página 20 de `Aleppo-HighRes2-Neviim4a-Kings1.pdf` (sha1 do PDF `4cf78689b3cd67661f05bf9db8dd9997124a9c15`), em 1920 px | linhas 6 e 13 borradas e desbotadas |

As leituras foram gravadas num commit (`SELO.sha256`) antes de se abrir o MAM ou o controle. Depois foram comparadas sinal a sinal com os dois, e cada diferença foi conferida de novo na foto. Os arquivos selados não foram corrigidos.

## Resultado

| Camada | Total | Erros confirmados | Limite superior (95%) |
|---|---|---|---|
| Letras | 610 | 0 | 0,5% |
| Vogais, dagesh, ponto do shin | 517 | 0 | 0,6% |
| Acentos e gaʿya | 145 | 1 | 3,2% |
| Notas de qere | 2 | 0 | amostra pequena demais |

O erro: 1Rs 11:25, `יְמֵ֣י` tem munaḥ, e a leitura traz merkha. O recorte cortava o pé do sinal; com folga, a forma é clara. Das 5 dúvidas marcadas com `~`, todas em 1 Reis, nenhuma era erro.

## Por que isto não é a taxa de erro do método

- **O leitor já conhecia o texto.** Um acerto pode vir da memória, não da imagem.
- **Quem julgou as diferenças foi o próprio leitor.** Falta um hebraísta.
- **Um erro igual na leitura, no MAM e no controle não aparece** nesta comparação.
- São 39 linhas. Nenhuma página tinha texto perdido, só borrado.

## Indício de que a imagem foi mesmo lida

Nestes 4 lugares Alepo, segundo o MAM, difere de Leningrado. Quem repetisse o texto corrente erraria. A leitura trouxe a forma de Alepo nos 4:

| Lugar | Alepo | Leningrado |
|---|---|---|
| Jr 1:6 `לא` | com gaʿya | sem |
| Sf 2:8 `וגדפי` | sem vav | `וגדופי` |
| Sf 2:9 `כי` | sem gaʿya | com |
| 1Rs 11:23 `מלך` | sem gaʿya | com |

Em outros 5 lugares a foto difere do que trazem o MAM e o controle, e a segunda conferência confirmou a leitura: falta o sof pasuq no fim de linha em Jr 1:4, Sf 2:5, Sf 2:8 e 1Rs 11:23, e falta o ḥolam em `אדני` de Jr 1:6. São sinais que uma edição normaliza. A vocalização do nome divino também difere do MAM, que a padroniza.

## O que mudou no método

1. Recortes com folga acima e abaixo.
2. A margem pode dizer `יתיר ו` em vez de dar o qere com `ק`. A ferramenta agora aceita essa forma.
3. Letras de enchimento anuladas pelo escriba (em Jr 1:6, `ידע` no fim da linha 12) não se transcrevem.
4. Sof pasuq só quando está escrito.

## Depois do piloto

Um revisor humano conferiu estes trechos, com erros plantados, e depois decidiu entre opções em outros: [primeiro teste](revisao-1.md), [segundo teste](revisao-2.md). A [revisão das duas leituras](revisao-3.md) veio depois. Um leitor automático, que não conhece o texto, leu as consoantes: [resultado](leitor-1.md). Depois, treinado com páginas de Alepo, leu também vogais e acentos: [resultado](leitor-2.md). Faltam um segundo leitor e páginas com texto de fato perdido.
