Modelo do Kraken 7.3 que lê letras, vogais e acentos dos Salmos no Códice de Alepo, treinado com o texto de Leningrado (WLC). Há dois, e cada um só serve para ler a metade dos Salmos que não viu:

- `leitor-s1-b`: treinado em Jó, Provérbios e Salmos 73 a 150. Lê Salmos 1 a 72.
- `leitor-s2-b`: treinado em Jó, Provérbios e Salmos 1 a 72. Lê Salmos 73 a 150.

Os Salmos 57, 60 e 108 ficaram fora dos dois treinos, porque o 108 repete trechos dos outros dois. Continuam o treino do `leitor-jp-b`, que só conhecia Jó e Provérbios e perdia os acentos raros. As páginas com Salmos 1 a 15 não entraram em nenhum e servem para medir: em Salmos 1 a 14, contra o MAM, o acerto foi de 97,06% (`s1-b`) e 96,89% (`s2-b`); o do `leitor-jp-b` era de 96,27%. Ainda se perdem acentos raros, sobretudo iluy e shalshelet. Medidas e limites: [leitor/comparacao/poeticos.md](https://github.com/Marhc/aleppo-codex-osis/blob/main/leitor/comparacao/poeticos.md).

Serve como uma das leituras do método, a ser comparada; não como texto final. Por ter aprendido com uma edição, tende a repetir a forma esperada onde o códice pode ser diferente.

A Kraken 7.3 model that reads letters, vowels and accents of the Psalms in the Aleppo Codex, trained with the Leningrad text (WLC). There are two, each meant only for the half of the Psalms it has not seen: `leitor-s1-b`, trained on Job, Proverbs and Psalms 73 to 150, reads Psalms 1 to 72; `leitor-s2-b`, trained on Job, Proverbs and Psalms 1 to 72, reads Psalms 73 to 150. Psalms 57, 60 and 108 are in neither training, because 108 repeats parts of the other two. They continue the training of `leitor-jp-b`. Accuracy on Psalms 1 to 14, kept out of every training and measured against MAM: 97.06% (`s1-b`) and 96.89% (`s2-b`); `leitor-jp-b` had 96.27%. Rare accents are still missed, above all iluy and shalshelet. Meant as one reading to be compared, not as a final text. Having learned from an edition, it tends to repeat the expected form where the codex may differ.

**Licença / License: CC BY-SA 4.0** (https://creativecommons.org/licenses/by-sa/4.0/). © 2026 Marcio Henrique Coutinho. Diferente do código do repositório, que é MIT.

Obra derivada de / derived from:

- **BiblIA**, "Medieval Hebrew manuscripts version 1.0", Daniel Stökl Ben Ezra, https://doi.org/10.5281/zenodo.5468286, CC BY-SA 4.0. Alterações: ampliado e retreinado com páginas de Alepo.

Texto de treino / training text: **Westminster Leningrad Codex** (WLC), domínio público, na forma da Open Scriptures Hebrew Bible, CC BY 4.0, https://github.com/openscriptures/morphhb, versão db6c5c9b46b8f39346f10915ddb1a70dcd429901. O MAM não entra neste treino nem nos dos leitores de partida, `leitor-jp-b` e, antes dele, `leitor-v2`.

O modelo não contém fotos do códice.
