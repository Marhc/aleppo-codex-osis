Modelo do Kraken 7.3 que lê letras, vogais e acentos dos livros poéticos do Códice de Alepo (Salmos, Jó e Provérbios), treinado com o texto do MAM. Há dois, e cada um só serve para ler os livros que não viu:

- `leitor-ps-a`: treinado em Salmos. Lê Jó e Provérbios.
- `leitor-jp-a`: treinado em Jó e Provérbios. Lê Salmos.

Continuam o treino do `leitor-codice-1` (`ps-a`) e do `leitor-codice-2` (`jp-a`). As páginas com Salmos 1 a 15 não entraram em nenhum e servem para medir: em Salmos 1 a 14, contra o MAM, o acerto foi de 98,33% (`ps-a`) e 97,44% (`jp-a`). O número de `ps-a` é mais favorável do que o esperado em Jó e Provérbios, porque ele treinou com outros Salmos. Medidas e limites: [leitor/comparacao/poeticos.md](https://github.com/Marhc/aleppo-codex-osis/blob/main/leitor/comparacao/poeticos.md).

Serve como uma das leituras do método, a ser comparada; não como texto final. Por ter aprendido com uma edição, tende a repetir a forma esperada onde o códice pode ser diferente.

A Kraken 7.3 model that reads letters, vowels and accents in the poetic books of the Aleppo Codex (Psalms, Job and Proverbs), trained with the MAM text. There are two, each meant only for the books it has not seen: `leitor-ps-a`, trained on Psalms, reads Job and Proverbs; `leitor-jp-a`, trained on Job and Proverbs, reads Psalms. They continue the training of `leitor-codice-1` (`ps-a`) and `leitor-codice-2` (`jp-a`). Accuracy on Psalms 1 to 14, kept out of every training and measured against MAM: 98.33% (`ps-a`) and 97.44% (`jp-a`). Meant as one reading to be compared, not as a final text. Having learned from an edition, it tends to repeat the expected form where the codex may differ.

**Licença / License: CC BY-SA 4.0** (https://creativecommons.org/licenses/by-sa/4.0/). Projeto / project: https://github.com/Marhc/aleppo-codex-osis. Diferente do código do repositório, que é MIT.

Obra derivada de / derived from:

- **BiblIA**, "Medieval Hebrew manuscripts version 1.0", Daniel Stökl Ben Ezra, https://doi.org/10.5281/zenodo.5468286, CC BY-SA 4.0. Alterações: ampliado e retreinado com páginas de Alepo.
- **Miqra according to the Masorah** (MAM), Avi Kadish e colaboradores, Wikisource em hebraico, CC BY-SA, na forma MAM-parsed-plus de Ben Denckla, versão 8fa685339f7aa7f6cefe043b2a59985ba6ab7d0c de https://github.com/bdenckla/MAM-basics. Alterações: usado como texto de treino, linha por linha, com sinais de mesma forma unidos.
- **near-Aleppo**, Ben Denckla, https://bdenckla.github.io/MAM-basics/near-aleppo/index.html, CC BY-SA, que também deriva do MAM: foi o texto de treino dos leitores de partida, `leitor-codice-1` e `leitor-codice-2`.

O modelo não contém fotos do códice.
