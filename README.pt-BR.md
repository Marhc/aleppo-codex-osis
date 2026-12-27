# Códice de Alepo: vogais e acentos a partir das imagens

[English](README.md) | **Português**

Transcrição aberta e auditável, em OSIS, em três camadas: consoantes, vogais e texto completo com acentos. O qere da margem vai em nota nas três. O raciocínio está em [METODO.md](METODO.md).

O projeto quer oferecer duas coisas: um **método aberto** para chegar a um texto confiável, e um texto feito com ele. O método aceita qualquer leitor (pessoa, Claude, ChatGPT, Gemini, modelo local, programa próprio) e qualquer texto de controle ou de treino. O arranjo que usamos hoje é só uma escolha: veja [ARRANJOS.md](ARRANJOS.md).

**Estado:** o primeiro livro, Sofonias (1:1 a 3:20, onde o códice se interrompe), está em nível `provisorio`: duas leituras, e um revisor humano decidiu todos os pontos apontados. Malaquias e Zacarias (9:17 a 14:21, o que resta) estão em nível `triado`: uma pessoa decidiu os pontos menos certos. Outros livros foram lidos só por programas e estão em nível `automatico`. Os textos prontos saem em [Releases](https://github.com/Marhc/aleppo-codex-osis/releases), com a situação no título. Dois trechos curtos, Jr 1:3–7 e 1Rs 11:23–26, também são provisórios. Nada está em nível `revisto`, que pede um segundo revisor. Os dois exemplos de Dt 33 só demonstram o fluxo; uma das leituras deles é sintética.

## Quero só ajudar a revisar

Não precisa instalar nada nem saber programar. Precisa ler hebraico com vogais e acentos.

**O mais útil agora é uma segunda revisão** dos livros que uma pessoa já reviu. Abra [as páginas de segunda revisão](https://marhc.github.io/aleppo-codex-osis/) e responda. A página abre as fotos do Wikimedia Commons, marca a letra em questão e, no fim, dá um texto para colar na issue do livro. Dá para parar e continuar. É preciso ter conta no GitHub: a revisão fica no nome da conta que publica o comentário.

Para rever uma coluna avulsa:

1. Baixe o repositório (botão **Code**, depois **Download ZIP**) e abra `revisao/COLUNA.html` no navegador.
2. Baixe a imagem pelo endereço que a página mostra e abra-a ali. Ela não sai do seu aparelho.
3. Para cada item, escolha o que está escrito na imagem.
4. Baixe o CSV e envie-o para `decisoes/COLUNA/` (no GitHub: **Add file**, **Upload files**).

Não olhe as decisões de outro revisor antes de terminar as suas.

## Quero refazer tudo

Requer Python 3.9 ou mais recente, sem bibliotecas extras, e internet na primeira vez.

```
python3 aleppo.py verificar
python3 aleppo.py estado
```

## Quero transcrever uma coluna

1. Acrescente-a em `colunas.csv`.
2. `python3 aleppo.py novo COLUNA`
3. Preencha `leituras/COLUNA/A.txt` e `B.txt` com dois leitores diferentes, usando `prompts/leitura.md`. Depois, `A-margem.txt` e `B-margem.txt`, com `prompts/margem.md`.
4. `python3 aleppo.py registrar COLUNA A nome-do-leitor versao` e o mesmo para `B`, `A-margem` e `B-margem`.
   Para usar uma IA por chave de API ou um programa, troque os passos 3 e 4 por `python3 aleppo.py ler COLUNA A gemini` (ou `claude`, `chatgpt`, `local`), ou rode a automação **ler** no GitHub. O [modelo treinado em Alepo](https://github.com/Marhc/aleppo-codex-osis/releases/tag/leitor-v2) chama-se `kraken-alepo`, só faz a parte `B` e, no seu computador, pede `pip install -r leitor/requisitos.txt`. Detalhes em [ARRANJOS.md](ARRANJOS.md). A sequência de verificações de cada livro está em [ROTEIRO.md](ROTEIRO.md).
5. `python3 aleppo.py gerar COLUNA`
6. Revise em `revisao/COLUNA.html`, ponha o CSV em `decisoes/COLUNA/` e rode `gerar` de novo.

`estado` sempre diz qual é o próximo passo.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `leituras/` | leituras brutas, seladas |
| `decisoes/` | um CSV por revisor; `desempate.csv` para a terceira pessoa |
| `notas.csv` | notas que explicam as leituras incertas; saem junto do texto |
| `leitores/`, `textos/`, `arranjos/` | fichas das ferramentas, dos textos e das combinações usadas |
| `divergencias/`, `revisao/`, `saida/` | geradas; não edite |

## Como citar

A CC0 não exige crédito, mas pedimos que cite a edição usada. Cada livro e edição traz a sua citação na publicação e no começo dos arquivos. Para o projeto inteiro:

> Códice de Alepo: transcrição diplomática com vogais e acentos. 2026. https://github.com/Marhc/aleppo-codex-osis

## Licenças

**Uso de IA.** O código e os documentos foram escritos com o Claude (Anthropic), sob a direção de Marcio Henrique Coutinho. As decisões sobre o texto são de revisores humanos e ficam em `decisoes/`; cada leitura em `leituras/` diz que pessoa, modelo ou serviço a fez. Os commits até 25 de dezembro de 2026 trazem o Claude como autor; os seguintes o citam como coautor.

© 2026 Marcio Henrique Coutinho. O código, os documentos e as instruções estão em MIT ([LICENSE](LICENSE)). O modelo treinado, em Releases, está em CC BY-SA 4.0 ([leitor/MODELO.md](leitor/MODELO.md)). A transcrição e as decisões (`leituras/`, `decisoes/`, `saida/`, `colunas.csv`, `notas.csv`) estão em CC0 1.0 ([LICENSE-DATA](LICENSE-DATA)); quem envia leituras ou decisões aceita publicá-las assim. O controle (OSHB, CC BY 4.0) é baixado, não redistribuído, mas trechos curtos dele aparecem em `divergencias/` e `revisao/`: Original work of the Open Scriptures Hebrew Bible available at https://github.com/openscriptures/morphhb.

**Imagens.** Usamos os arquivos do Wikimedia Commons, os mesmos do Wikisource em hebraico; o principal é o [PDF completo do códice](https://commons.wikimedia.org/wiki/File:1_Aleppo_Codex_FULL_high-resolution.pdf), feito com as imagens do [Internet Archive](https://archive.org/details/Aleppo_Codex). Fotografias: Ardon Bar-Hama. As condições de uso estão na página de cada arquivo. O repositório não contém imagens, só os endereços delas; não inclua imagens nem recortes.
