Modelo do Kraken 7.3 que lê letras, vogais e acentos do Códice de Alepo, treinado com metade dos livros em prosa do códice e o texto near-Aleppo. Há dois, e cada um só serve para ler os livros que não viu:

- `leitor-codice-1`: treinado em Samuel, Reis e Crônicas. Lê todos os outros.
- `leitor-codice-2`: treinado em Deuteronômio, Josué, Juízes, Isaías, Jeremias, Ezequiel e Oseias a Habacuque. Lê Samuel, Reis e Crônicas.

Sofonias, Zacarias e Malaquias não entraram em nenhum. Medidas e limites: [leitor/comparacao](https://github.com/Marhc/aleppo-codex-osis/blob/main/leitor/comparacao/README.md). Serve como uma das leituras do método, a ser comparada; não como texto final. Por ter aprendido com uma edição, tende a repetir a forma esperada onde o códice pode ser diferente.

A Kraken 7.3 model that reads letters, vowels and accents of the Aleppo Codex, trained on half of its prose books with the near-Aleppo text. There are two, each meant only for the books it has not seen. Meant as one reading to be compared, not as a final text. Having learned from an edition, it tends to repeat the expected form where the codex may differ.

**Licença / License: CC BY-SA 4.0** (https://creativecommons.org/licenses/by-sa/4.0/). © 2026 Marcio Henrique Coutinho. Diferente do código do repositório, que é MIT.

Obra derivada de / derived from:

- **BiblIA**, "Medieval Hebrew manuscripts version 1.0", Daniel Stökl Ben Ezra, https://doi.org/10.5281/zenodo.5468286, CC BY-SA 4.0. Alterações: ampliado e retreinado com páginas de Alepo.
- **near-Aleppo**, Ben Denckla, https://bdenckla.github.io/MAM-basics/near-aleppo/index.html, versão 70bb9a479b9160b62e02e17a53e07ca4ac4bfe25 de https://github.com/bdenckla/MAM-basics, CC BY-SA. Alterações: usado como texto de treino, linha por linha, com sinais de mesma forma unidos.
- O near-Aleppo deriva de **Miqra according to the Masorah** (MAM), Avi Kadish e colaboradores, Wikisource em hebraico, CC BY-SA.

O modelo não contém fotos do códice.
