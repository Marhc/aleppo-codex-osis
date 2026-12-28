Modelo do Kraken 7.3 que lê letras, vogais e acentos dos Salmos no Códice de Alepo, treinado com o texto do MAM. Há dois, e cada um só serve para ler a metade dos Salmos que não viu:

- `leitor-s1-a`: treinado em Jó, Provérbios e Salmos 73 a 150. Lê Salmos 1 a 72.
- `leitor-s2-a`: treinado em Jó, Provérbios e Salmos 1 a 72. Lê Salmos 73 a 150.

Os Salmos 57, 60 e 108 ficaram fora dos dois treinos, porque o 108 repete trechos dos outros dois. Continuam o treino do `leitor-jp-a`, que só conhecia Jó e Provérbios e perdia os acentos raros. As páginas com Salmos 1 a 15 não entraram em nenhum e servem para medir: em Salmos 1 a 14, contra o MAM, o acerto foi de 98,16% (`s1-a`) e 98,11% (`s2-a`); o do `leitor-jp-a` era de 97,44%. Ainda se perdem acentos raros, sobretudo iluy e shalshelet. Medidas e limites: [leitor/comparacao/poeticos.md](https://github.com/Marhc/aleppo-codex-osis/blob/main/leitor/comparacao/poeticos.md).

Serve como uma das leituras do método, a ser comparada; não como texto final. Por ter aprendido com uma edição, tende a repetir a forma esperada onde o códice pode ser diferente.

A Kraken 7.3 model that reads letters, vowels and accents of the Psalms in the Aleppo Codex, trained with the MAM text. There are two, each meant only for the half of the Psalms it has not seen: `leitor-s1-a`, trained on Job, Proverbs and Psalms 73 to 150, reads Psalms 1 to 72; `leitor-s2-a`, trained on Job, Proverbs and Psalms 1 to 72, reads Psalms 73 to 150. Psalms 57, 60 and 108 are in neither training, because 108 repeats parts of the other two. They continue the training of `leitor-jp-a`. Accuracy on Psalms 1 to 14, kept out of every training and measured against MAM: 98.16% (`s1-a`) and 98.11% (`s2-a`); `leitor-jp-a` had 97.44%. Rare accents are still missed, above all iluy and shalshelet. Meant as one reading to be compared, not as a final text. Having learned from an edition, it tends to repeat the expected form where the codex may differ.

**Licença / License: CC BY-SA 4.0** (https://creativecommons.org/licenses/by-sa/4.0/). © 2026 Marcio Henrique Coutinho. Diferente do código do repositório, que é MIT.

Obra derivada de / derived from:

- **BiblIA**, "Medieval Hebrew manuscripts version 1.0", Daniel Stökl Ben Ezra, https://doi.org/10.5281/zenodo.5468286, CC BY-SA 4.0. Alterações: ampliado e retreinado com páginas de Alepo.
- **Miqra according to the Masorah** (MAM), Avi Kadish e colaboradores, Wikisource em hebraico, CC BY-SA, na forma MAM-parsed-plus de Ben Denckla, versão 8fa685339f7aa7f6cefe043b2a59985ba6ab7d0c de https://github.com/bdenckla/MAM-basics. Alterações: usado como texto de treino, linha por linha, com sinais de mesma forma unidos.
- **near-Aleppo**, Ben Denckla, https://bdenckla.github.io/MAM-basics/near-aleppo/index.html, CC BY-SA, que também deriva do MAM: foi o texto de treino do `leitor-codice-2`, de que o `leitor-jp-a` partiu.

O modelo não contém fotos do códice.
