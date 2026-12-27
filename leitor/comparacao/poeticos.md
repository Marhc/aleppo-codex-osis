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
