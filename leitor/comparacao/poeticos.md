# Leitores dos livros poéticos: primeira medida

Páginas 485 a 488 (Salmos 1 a 14), que ficaram fora dos treinos. Contra o MAM, nos 125 versículos em que a página foi bem recortada
(8.787 letras e sinais). `ps`: treinado com Salmos; `jp`: com Jó e Provérbios. `a`: texto de treino MAM; `b`: Leningrado. 27/12/2026.

| Leitor | Letras | Vogais | Acentos | Acerto |
|---|---|---|---|---|
| leitor-v2 (prosa) | 362 | 184 | 345 | 89,86% |
| leitor-codice-1 (prosa) | 99 | 113 | 275 | 94,46% |
| leitor-codice-2 (prosa) | 174 | 130 | 285 | 93,30% |
| ps-a | 77 | 40 | 54 | 98,05% |
| jp-a | 93 | 59 | 98 | 97,15% |
| ps-b | 86 | 107 | 76 | 96,94% |
| jp-b | 116 | 116 | 128 | 95,90% |

Letras em que os dois leitores concordam entre si, mas não com o MAM: 240 com o par da prosa, 55 com `jp-a` e `jp-b`.

As meias linhas passaram a procurar a altura e a inclinação em que melhor se leem (`ajustar`, em `leitor/codice.py`), porque a página
se curva. Os treinos desta medida ainda usaram os recortes antigos.

## Segunda medida (27/12/2026)

Os quatro leitores continuaram o treino a partir dos anteriores, com os recortes novos. Mesmos 125 versículos.

| Leitor | Letras | Vogais | Acentos | Acerto | Antes |
|---|---|---|---|---|---|
| ps-a | 62 | 41 | 44 | 98,33% | 98,05% |
| jp-a | 79 | 59 | 87 | 97,44% | 97,15% |
| ps-b | 70 | 106 | 68 | 97,22% | 96,94% |
| jp-b | 95 | 119 | 114 | 96,27% | 95,90% |

Pontos em que `jp-a` e `jp-b` divergem: 376 antes, 323 agora; em que concordam contra o MAM: 55 antes, 61 agora.
Com `ps-a` e `ps-b`: 301 e 265; 34 e 32. Salmos serão lidos por `jp`, e Jó e Provérbios por `ps`; a medida de `ps` em Salmos é, por
isso, mais favorável do que a leitura que ele fará.

## Calibração pela foto em Salmos 1 a 14 (27/12/2026)

Um revisor respondeu 120 pontos sorteados, sem saber de que tipo era cada um ([pontos](../calibracao/salmos-1-14.json), [respostas](../calibracao/salmos-1-14-revisor-1.json)).

- Nos 60 em que `jp-a`, `jp-b` e Leningrado concordam, o revisor confirmou todos, dois deles só numa segunda olhada. Com essa amostra, os erros que ninguém aponta ficam abaixo de uns 5%.
- Nos 57 em que divergem, fora o ḥolam do Nome, Leningrado estava certo em 46, `jp-a` em 28 e `jp-b` em 20. Com os dois leitores de acordo contra Leningrado (17), Leningrado estava certo em 11.
- Os leitores perdem acentos raros, de que Jó e Provérbios têm poucos exemplos. Leningrado, `jp-a` e `jp-b`: iluy 18, 7 e 4; galgal 26, 9 e 6; ole 37, 33 e 14.

Por isso os leitores de Salmos passam a treinar também na outra metade dos Salmos (`s1` e `s2`, em `leitor/codice.py`).

## Leitores com a outra metade dos Salmos, primeiro treino (27/12/2026)

Mesmos 125 versículos. O treino parou cedo demais (o melhor ponto foi quase sempre o primeiro ciclo), porque as páginas de validação eram de livros que `jp` já conhecia. Vai ser refeito com validação só em páginas de Salmos.

| Leitor | Acerto | iluy (18) | galgal (26) | ole (37) |
|---|---|---|---|---|
| jp-a | 97,44% | 7 | 9 | 33 |
| s1-a | 97,83% | 10 | 12 | 32 |
| s2-a | 97,89% | 11 | 13 | 33 |
| jp-b | 96,27% | 4 | 6 | 14 |
| s1-b | 96,92% | 10 | 19 | 26 |
| s2-b | 96,60% | 8 | 18 | 22 |

Entre parênteses, quantos há em Leningrado. Pontos em que A e B concordam contra o MAM: 61 em `jp`, 38 em `s1`, 34 em `s2`.

## Segundo treino, com validação só em Salmos (28/12/2026)

Mesmos 125 versículos. Nos acentos raros conta-se o que está no lugar certo, contra o MAM; por isso os números não são os da tabela de cima, que só contava quantos havia.

| Leitor | Acerto | Antes | iluy (18) | galgal (26) | ole (37) | shalshelet (6) |
|---|---|---|---|---|---|---|
| jp-a | 97,44% | | 5 | 8 | 22 | 0 |
| s1-a | 98,16% | 97,83% | 12 | 23 | 27 | 1 |
| s2-a | 98,11% | 97,89% | 9 | 14 | 29 | 0 |
| jp-b | 96,27% | | 2 | 4 | 10 | 0 |
| s1-b | 97,06% | 96,92% | 8 | 18 | 24 | 1 |
| s2-b | 96,89% | 96,60% | 5 | 19 | 23 | 0 |

Pontos em que A e B divergem: 323 em `jp`, 285 em `s1` e em `s2`. Em que concordam contra o MAM: 61, 33 e 46 (no primeiro treino, 38 em `s1` e 34 em `s2`).
Nos 60 pontos da calibração em que o revisor confirmou todos, os quatro acertam os 60. O `s1-a` é o da primeira etapa: a segunda não melhorou.
O shalshelet, muito raro, quase nunca é lido: esses lugares dependem do controle e do revisor.

## Recorte das linhas (28/12/2026)

Letras de Salmos 1 a 14 (5.191) que faltam na leitura, conforme o modo de ajustar a altura e a inclinação de cada meia linha. Sinais: letras achadas cujos sinais diferem do MAM.

| Ajuste | s1-a: faltam | sinais | s1-b: faltam | sinais |
|---|---|---|---|---|
| leitor de prosa (o de antes) | 76 | 154 | 82 | 278 |
| **leitor `jp-a`** | **67** | **146** | **73** | **271** |
| `jp-a`, com um segundo ajuste mais fino | 71 | 180 | 78 | 309 |
| `jp-a`, mais fino e com pontas alargadas | 52 | 188 | 65 | 309 |

Fica o ajuste por `jp-a`, sem o segundo: o ajuste fino acha mais letras, mas estraga vogais e acentos. Não entram na conta 28 letras de Salmos 9:15, que
todos os leitores leram: eram as medidas que as deixavam de fora, por estarem na primeira linha de uma coluna. A perda que resta é de umas 3 a 5 letras em cerca de dez versículos,
quase sempre na ponta de uma meia linha; Leningrado as tem, e por isso esses lugares aparecem como divergência e vão a exame.

`so_texto` tira as linhas da Massorá de cima e de baixo pela distância até o bloco do texto. Nas quatro páginas, tirou 45 pedaços, todos de Massorá.
