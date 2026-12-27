Modelo do Kraken 7.3 que lê letras, vogais e acentos dos livros poéticos do Códice de Alepo (Salmos, Jó e Provérbios), treinado com o texto de Leningrado (WLC). Há dois, e cada um só serve para ler os livros que não viu:

- `leitor-ps-b`: treinado em Salmos. Lê Jó e Provérbios.
- `leitor-jp-b`: treinado em Jó e Provérbios. Lê Salmos.

Continuam o treino do `leitor-v2`. As páginas com Salmos 1 a 15 não entraram em nenhum e servem para medir: em Salmos 1 a 14, contra o MAM, o acerto foi de 97,22% (`ps-b`) e 96,27% (`jp-b`). O número de `ps-b` é mais favorável do que o esperado em Jó e Provérbios, porque ele treinou com outros Salmos. Medidas e limites: [leitor/comparacao/poeticos.md](https://github.com/Marhc/aleppo-codex-osis/blob/main/leitor/comparacao/poeticos.md).

Serve como uma das leituras do método, a ser comparada; não como texto final. Por ter aprendido com uma edição, tende a repetir a forma esperada onde o códice pode ser diferente.

A Kraken 7.3 model that reads letters, vowels and accents in the poetic books of the Aleppo Codex (Psalms, Job and Proverbs), trained with the Leningrad text (WLC). There are two, each meant only for the books it has not seen: `leitor-ps-b`, trained on Psalms, reads Job and Proverbs; `leitor-jp-b`, trained on Job and Proverbs, reads Psalms. They continue the training of `leitor-v2`. Accuracy on Psalms 1 to 14, kept out of every training and measured against MAM: 97.22% (`ps-b`) and 96.27% (`jp-b`). Meant as one reading to be compared, not as a final text. Having learned from an edition, it tends to repeat the expected form where the codex may differ.

**Licença / License: CC BY-SA 4.0** (https://creativecommons.org/licenses/by-sa/4.0/). Projeto / project: https://github.com/Marhc/aleppo-codex-osis. Diferente do código do repositório, que é MIT.

Obra derivada de / derived from:

- **BiblIA**, "Medieval Hebrew manuscripts version 1.0", Daniel Stökl Ben Ezra, https://doi.org/10.5281/zenodo.5468286, CC BY-SA 4.0. Alterações: ampliado e retreinado com páginas de Alepo.

Texto de treino / training text: **Westminster Leningrad Codex** (WLC), domínio público, na forma da Open Scriptures Hebrew Bible, CC BY 4.0, https://github.com/openscriptures/morphhb, versão db6c5c9b46b8f39346f10915ddb1a70dcd429901. O MAM não entra neste treino nem no do leitor de partida, `leitor-v2`.

O modelo não contém fotos do códice.
