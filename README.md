# Aleppo Codex: vowels and accents from the images

**English** | [Português](README.pt-BR.md)

An open, auditable way to transcribe the Aleppo Codex from photographs, in OSIS XML. It produces three layers: consonants, vowels, and the full text with accents. Qere notes written in the margin are recorded in all three.

**Status:** the first book, Zephaniah (1:1 to 3:20, where the codex breaks off), is at the `provisorio` (provisional) level: two readings, and one human reviewer decided every flagged point. Malachi and Zechariah (9:17 to 14:21, all that survives) are at the `triado` (triaged) level: one person decided the least certain points. Other books were read only by programs and are at the `automatico` (automatic) level. Finished texts are published in [Releases](https://github.com/Marhc/aleppo-codex-osis/releases), each with its status in the title. Two short passages, Jer 1:3–7 and 1 Kgs 11:23–26, are also provisional. Nothing is at the `revisto` (reviewed) level yet: that needs a second human reviewer. Two older examples from Deut 33 only show the workflow; one of their readings is synthetic.

The tool's commands, the review page and the detailed method ([METODO.md](METODO.md)) are in Portuguese. This page translates what you need to take part.

**The method does not depend on our tools.** The project aims at two things: an open method for reaching a reliable text, and a text made with it. Any reader works (a person, Claude, ChatGPT, Gemini, a local model, your own program), and so does any vocalized text, as control or for training. What we use today is one arrangement among many. See [Using other tools](#using-other-tools).

## How it works

1. **Two independent readings** of each column, by people or AI, sign by sign. Raw readings are sealed with a hash and never edited.
2. **Two separate readings of the margin,** looking only for qere notes.
3. **Automatic comparison** of the two readings with each other and with a control text (today, the Leningrad Codex, OSHB/WLC). The control only raises suspicions; it never corrects or fills in anything.
4. **Human review** of every disagreement, on a page that shows the line and the options without saying where each came from.
5. **Every file states its level,** set by its weakest point:

| Level | Meaning |
|---|---|
| `rascunho` (draft) | some item has no reviewer, or the margin has not been read |
| `triado` (triaged) | like `provisorio`, except that some items were accepted by a rule this arrangement has already proved |
| `provisorio` (provisional) | at least one human reviewer decided every item |
| `revisto` (reviewed) | two independent reviewers agree on every item, a third person settled it, or the first reviewer re-examined the photo and joined the majority |

Lost text stays marked as lost. The process from readings to OSIS can be repeated byte for byte. The reading of an image cannot, so it is made auditable instead.

## I just want to help review

You need to read Hebrew with vowels and accents. You don't need to install anything or know how to program.

**What helps most now is a second review** of the books one person has already reviewed. Open [the second-review pages](https://marhc.github.io/aleppo-codex-osis/) and answer. The page (Portuguese or English) opens the photographs from Wikimedia Commons, marks the letter in question and, at the end, gives you a text to paste into the issue for that book. You can stop and continue later. You need a GitHub account: the review is credited to the account that posts the comment.

To review a single column:

1. Download the repository (**Code**, then **Download ZIP**) and open `revisao/COLUMN.html` in your browser.
2. Download the original image from the address on that page, then open it there. It never leaves your device.
3. Type a reviewer name (lowercase letters, numbers, hyphens) and press **Começar** (Start).
4. For each item, choose what is written in the image.
5. Press **Baixar decisões (CSV)** (Download decisions) and upload the file to `decisoes/COLUMN/` (on GitHub: **Add file**, **Upload files**).

Please finish before looking at another reviewer's decisions.

| On the page | Meaning |
|---|---|
| Ampliar a linha | Enlarge the line |
| O que está escrito na imagem? | What is written in the image? |
| Item de margem | Margin item: which qere does the margin give for this word? Only notes with ק or יתיר ("superfluous letter") count |
| sem nota / ilegível / não se lê | no note / illegible / written but not read |
| Outra leitura, Usar | Another reading, Use it |
| Nota, se precisar | Comment, if needed |
| Anterior, Próxima | Previous, Next |

In your own answers, `∅` means no letter, `~` after a letter means a sign is uncertain, and, in margin items, `?` after a letter means that letter is uncertain.

## I want to reproduce everything

Python 3.9 or later, no extra libraries. The first run needs internet access.

```
python3 aleppo.py verificar   # check integrity and rebuild every output
python3 aleppo.py estado      # show the status and next step of each column
```

## I want to transcribe a column

1. Add it to `colunas.csv`: image address and hash, region in pixels, lines, first and last verse.
2. `python3 aleppo.py novo COLUMN` creates the files.
3. Fill in `leituras/COLUMN/A.txt` and `B.txt` with two different readers, following `prompts/leitura.md`. Then `A-margem.txt` and `B-margem.txt`, following `prompts/margem.md`.
4. `python3 aleppo.py registrar COLUMN A reader-name version` seals reading A. Repeat for `B`, `A-margem` and `B-margem`.
   To use an AI service or a program, replace steps 3 and 4 with `python3 aleppo.py ler COLUMN A gemini`, or run the **ler** workflow on GitHub. See [Using other tools](#using-other-tools).
5. `python3 aleppo.py gerar COLUMN` builds the comparison, the review page and the OSIS files.
6. Review `revisao/COLUMN.html`, put the CSV in `decisoes/COLUMN/` and run `gerar` again.

On GitHub, `gerar` runs by itself when readings or decisions reach the main branch.

## Using other tools

| Piece | File | How |
|---|---|---|
| Reader | `leitores/NAME.json` | An API (`claude`, `chatgpt`, `gemini`, `local`, or any service that speaks the OpenAI or Anthropic protocol) or any program that writes one numbered line per manuscript line |
| Control or training text | `textos/NAME.json` | `python3 aleppo.py texto NAME linhas "path/{livro}.txt" Jer Zeph`, one verse per line (`Jer.1.5 text`, with `{ketiv\|qere}`), or OSIS |
| Arrangement | `arranjos/NAME.json` | Which control to use, and the triage settings; chosen per column in `colunas.csv` |

For an API, set `modelo` in the reader's file and put the key in the environment variable named there, never in a file. The OpenAI protocol has read a passage on a real service (Google, Gemini 3.8 Flash); the Anthropic one has only been tested against a simulated service. Image crops are sent to the service, so check its terms.

The [model trained on Aleppo](https://github.com/Marhc/aleppo-codex-osis/releases/tag/leitor-v2) is the reader `kraken-alepo`. It makes only reading `B`, and not the margins.

**Triage has to be earned.** At first every item goes to human review. A kind of item is spared only after reviewers have decided enough of them, with the same readers and control, to put the 95% upper limit for "the reviewer overruled the rule" below 5%. With no overruling, that takes 59 decisions. Even then a random 10% still goes to review, and changing a reader or the control resets the count. Places where both readers agree against the control always go to review. `python3 aleppo.py triagem` shows where each arrangement stands. Details, in Portuguese: [ARRANJOS.md](ARRANJOS.md).

## Folders

| Folder | Contents |
|---|---|
| `leituras/` | raw readings, sealed |
| `decisoes/` | one CSV per reviewer; `desempate.csv` is for the third person |
| `notas.csv` | notes that explain uncertain readings; they appear in the text files |
| `leitor/` | the reader trained on Aleppo: training, measurement and use |
| `leitores/`, `textos/`, `arranjos/` | description of each reader, text and arrangement |
| `divergencias/`, `revisao/`, `saida/` | generated (disagreements, review pages, OSIS); do not edit |

## Out of scope for now

Rafe, Masoretic notes other than qere, circelli, and whether a gaʿya stands to the left or right of the vowel. The OSIS files have not been validated against the official schema.

## How to cite

CC0 does not require credit, but please cite the edition you used. Each book and edition carries its citation in its release and at the top of its files. For the project as a whole:

> Aleppo Codex: diplomatic transcription with vowels and accents. 2026. https://github.com/Marhc/aleppo-codex-osis

## Licenses

© 2026 Marcio Henrique Coutinho. Code, documents and instructions: MIT ([LICENSE](LICENSE)). Trained model (in Releases): CC BY-SA 4.0 ([leitor/MODELO.md](leitor/MODELO.md)). Transcription and decisions (`leituras/`, `decisoes/`, `saida/`, `colunas.csv`, `notas.csv`): CC0 1.0 ([LICENSE-DATA](LICENSE-DATA)); by sending readings or decisions you agree to release them this way.

**Use of AI.** The code and documents were written with Claude (Anthropic), under the direction of Marcio Henrique Coutinho. Decisions about the text are made by human reviewers and recorded in `decisoes/`; each reading in `leituras/` names the person, model or service that made it. Commits up to 25 December 2026 carry Claude's name as author; later ones name Claude as co-author.

The control text (OSHB, CC BY 4.0) is downloaded, not redistributed, but short excerpts appear in `divergencias/` and `revisao/`: Original work of the Open Scriptures Hebrew Bible available at https://github.com/openscriptures/morphhb.

**Images.** We use the files on Wikimedia Commons, the ones Hebrew Wikisource uses; the main one is the [full PDF of the codex](https://commons.wikimedia.org/wiki/File:1_Aleppo_Codex_FULL_high-resolution.pdf), made from the images at the [Internet Archive](https://archive.org/details/Aleppo_Codex). Photographs: Ardon Bar-Hama. The terms of use are on the page of each file. The repository contains no images, only their addresses; please do not add images or crops.
