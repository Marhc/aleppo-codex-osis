# Leitor treinado em Alepo: letras, vogais e acentos

23/12/2026. O [BiblIA](leitor-1.md) lia só consoantes. Aqui ele foi treinado com 4.546 linhas de 1 e 2 Reis, Jeremias e Doze Profetas, associadas automaticamente ao texto do MAM (`leitor/treino.csv`). O treino durou 5 horas numa máquina gratuita do GitHub, sem placa gráfica; vale a 16ª de 19 passagens completas, a melhor nas páginas de validação.

## Resultado

| Camada | Páginas de teste (252 linhas), contra o MAM | Linhas do piloto (39), contra a leitura selada |
|---|---|---|
| Letras | 0,8% (32 de 4.152) | 1,1% (7 de 610) |
| Vogais, dagesh, ponto do shin | 1,7% (60 de 3.489) | 2,7% (14 de 517) |
| Acentos e gaʿya | 7,1% (71 de 1.006) | 9,0% (13 de 145) |
| Linhas com algum erro | 32% | 46% |

Nenhuma página de teste, de validação ou do piloto entrou no treino, e nenhuma palavra delas aparece nele.

## Como segunda leitura

No piloto, esta leitura e a primeira (de uma IA geral) discordam em 26 das 152 palavras. São essas que um revisor teria de decidir. O único erro conhecido da primeira leitura, o munaḥ de `ימי` em 1Rs 11:25, está entre elas: o leitor treinado leu certo.

## O que ele erra

- **Merkha e gaʿya** eram a troca mais comum. Têm a mesma forma, e desde 23/12/2026 o método não as distingue na leitura. Com essa regra, as mesmas leituras dão 5,8% de erro nos acentos das páginas de teste (58 de 1.006) e 6,9% no piloto (10 de 145).
- **Ele aprendeu hábitos do MAM, não só formas.** Em 4 das 26 palavras, pôs no nome divino um ḥolam que a foto não mostra, porque o MAM o escreve sempre. Fez o mesmo em `אדני` de Jr 1:6. Nesses casos ele não é testemunha independente.
- Nas linhas borradas de 1 Reis (6 e 13) erra bem mais.

## Limites

- As linhas de teste foram escolhidas entre as que o alinhamento automático conseguiu associar ao texto. Tendem a ser as mais legíveis; o piloto não tem esse filtro.
- O gabarito das páginas de teste é o MAM, que normaliza alguns sinais. Parte dos "erros" pode ser diferença real da foto.
- A primeira medição do piloto deu 26,6% de erro nas letras, porque as linhas eram recortadas em escala diferente da do treino. O recorte foi corrigido e a medição refeita, com o mesmo modelo.
- Repetir o treino dá um modelo parecido, não idêntico.

## Repetir

As automações são `preparar-treino`, `treinar-leitor` e `medir-leitor`. O modelo deriva do BiblIA e do MAM, ambos CC BY-SA 4.0, e segue a mesma licença.

## Segundo treino: sem o MAM

Decidido em 23/12/2026, para que nada do projeto dependa da licença do MAM (CC BY-SA). Um treino iniciado antes, no mesmo dia e ainda com o MAM, foi cancelado sem que nenhum resultado fosse visto.

- **Texto de treino:** o Códice de Leningrado digital (WLC, domínio público), o mesmo que já serve de controle.
- **Custo da troca:** nas linhas sem o nome divino nem `אדני`, os dois textos diferem em 0,13% das letras, 0,13% das vogais e 4% dos acentos, quase sempre um traço de gaʿya. Onde Alepo e Leningrado diferem, o treino ensina o sinal errado.
- **Sinais de mesma forma** têm um só código no treino.
- **Linhas com `אדני`** ficam fora, porque em Alepo pode faltar o ḥolam. As do nome divino voltam, porque o Leningrado o escreve em geral sem ḥolam, como Alepo nos 4 casos do piloto.

**Critério, fixado antes do resultado:** o modelo novo substitui o `leitor-v1` se somar no máximo 31 erros de letras, vogais e acentos nas 39 linhas do piloto, que é o que o `leitor-v1` soma com os sinais de mesma forma unidos (7 + 14 + 10). Se somar mais, a troca vira uma escolha entre qualidade e licença, a decidir. As páginas de teste passam a ser comparadas com o Leningrado e servem só de informação.

**Um limite:** o leitor aprende com o Leningrado e o controle também é o Leningrado. Quando os dois concordam contra a primeira leitura, isso não vale como duas testemunhas.

O modelo novo ainda parte do BiblIA, e por isso continua em CC BY-SA 4.0. A transcrição continua em CC0.

### Resultado (23/12/2026)

**O critério não foi cumprido: 37 erros no piloto, e o máximo era 31.** O `leitor-v1` continua em uso, e o modelo novo não foi publicado.

| Piloto (39 linhas) | `leitor-v1` (MAM) | Novo (Leningrado) |
|---|---|---|
| Letras (610) | 7 | 10 |
| Vogais (517) | 14 | 12 |
| Acentos (145) | 10 | 15 |
| **Total** | **31** | **37** |

- **O ḥolam do nome divino sumiu:** 0 em 5 ocorrências, contra 5 em 5 no `leitor-v1`. *Correção:* em uma das cinco, Jr 1:6 (`יְהֹוִ֔ה`), a foto mostra o ḥolam. Indevidos eram 4 em 4; nessa quinta, a falta é erro.
- **Apareceu outro hábito:** 7 traços verticais (merkha ou gaʿya) a mais, contra 1 antes. É a diferença mais comum entre o Leningrado e o MAM no texto de treino.
- **O treino parou no limite de 5 horas**, depois de 14 passagens, sem ter estabilizado: a melhor validação foi a da última passagem (98,2%).
- A diferença de 6 erros em 39 linhas é pequena e pode ser acaso, mas o critério foi fixado antes e vale como está.

Nas páginas de teste, contra o Leningrado: letras 1,2%, vogais 2,4%, acentos 12,0%. Não se comparam com as do `leitor-v1`, medidas contra o MAM.

## Terceiro treino: near-Aleppo e continuação do Leningrado

Preparado em 23/12/2026. O [near-Aleppo](https://bdenckla.github.io/MAM-basics/near-aleppo/index.html), de Ben Denckla (CC BY-SA 4.0), parte do MAM e procura seguir o corpo do texto de Alepo.

**O que medimos nele, antes de usar:**

- Nas 39 linhas do piloto, nenhuma letra, vogal ou acento difere do que a foto mostra. Só traz 4 sof pasuq que faltam no fim da linha em Alepo. Ele também acusa o único erro conhecido da primeira leitura (1Rs 11:25).
- Em 5.028 linhas de treino, o Leningrado traz 425 traços de merkha ou gaʿya que o near-Aleppo não traz, e o contrário em 135. É a origem provável dos traços a mais do segundo treino.

**Os dois treinos** partem do mesmo modelo (o do segundo treino), usam as mesmas linhas da foto e o mesmo tempo. Muda o texto, e com ele algumas linhas: no do Leningrado ficam fora as que trazem `אדני`; no do near-Aleppo, as poucas em que a associação falhou ou há ketiv.

**Critério, fixado antes do resultado:** substitui o `leitor-v1` o que tiver menos erros no piloto (letras + vogais + acentos), desde que sejam no máximo 31. No empate, fica o do Leningrado. As páginas de teste, comparadas com o near-Aleppo nos dois casos, servem de informação. Como a escolha é feita nas mesmas 39 linhas, o vencedor será confirmado em linhas novas.

**Onde o near-Aleppo não entra:** leituras, controle e decisões. Leitor e revisor não o consultam antes de selar a leitura ou decidir um ponto. Depois disso, ele pode servir de conferência por fora; com um leitor treinado nele, essa conferência deixa de ser independente da leitura B.

### Resultado (23/12/2026)

**Os dois cumpriram o critério. O do Leningrado teve menos erros no piloto e foi publicado como `leitor-v2`.**

| Piloto (39 linhas) | `leitor-v1` | **Leningrado (`leitor-v2`)** | near-Aleppo |
|---|---|---|---|
| Letras (610) | 7 | **4** | 7 |
| Vogais (517) | 14 | **10** | 11 |
| Acentos (145) | 10 | **6** | 8 |
| **Total** | 31 | **20** | 26 |

**As páginas de teste apontam o contrário.** Em 244 linhas, contra o near-Aleppo:

| | Leningrado (`leitor-v2`) | near-Aleppo |
|---|---|---|
| Letras (4.007) | 35 (0,9%) | 25 (0,6%) |
| Vogais (3.345) | 67 (2,0%) | 59 (1,8%) |
| Acentos (963) | 71 (7,4%) | 45 (4,7%) |
| **Total** | 173 | **129** |

O critério foi fixado antes e decide pelo piloto. Mas 39 linhas são poucas, e a diferença de 6 erros pode ser acaso. As páginas de teste são uma amostra seis vezes maior, com uma ressalva: o gabarito delas é o próprio near-Aleppo, o que favorece quem aprendeu com ele. **A escolha fica em aberto até a confirmação em linhas novas**, revistas na foto, com os dois modelos.

- O hábito dos traços a mais quase sumiu: 2 no piloto, contra 7 no segundo treino.
- Nenhum dos dois põe ḥolam indevido no nome divino (0 em 4). O único que escrevem é o de Jr 1:6 (`יְהֹוִ֔ה`), que está na foto. *Correção:* a primeira versão desta nota contava esse caso como erro.
- Os dois treinos pararam sozinhos, porque deixaram de melhorar: o do Leningrado na passagem 10 e o do near-Aleppo na 14 (numeradas a partir de 0).
- O `leitor-v2` aprendeu com o mesmo texto que serve de controle. Por isso a concordância entre ele e o controle nunca dispensa a revisão ([triagem](../ARRANJOS.md)).

### Comparação com GPU (23/12/2026)

Um revisor executou `leitor/treinar_gpu.ipynb` no Colab com o near-Aleppo. O treino partiu do BiblIA, e não do modelo do segundo treino, e por isso não é uma repetição exata. O arquivo guarda as passagens 0 a 18, com 98,7% na validação da última.

**Empatou com o `leitor-v2` no piloto, com 20 erros. Pela regra fixada antes, no empate fica o do Leningrado, e o `leitor-v2` continua em uso.** O modelo do Colab não foi publicado (sha256 `61f69c5eb40c7935134a09ba824090419a348e60aae8b99cfd9e0fa96230f106`).

| | `leitor-v2` (Leningrado) | near-Aleppo, Actions | near-Aleppo, Colab |
|---|---|---|---|
| Piloto: letras / vogais / acentos | 4 / 10 / 6 | 7 / 11 / 8 | 4 / 9 / 7 |
| **Piloto, total** | **20** | 26 | **20** |
| Teste: letras / vogais / acentos | 35 / 67 / 71 | 25 / 59 / 45 | 28 / 70 / 63 |
| **Teste, total** (contra o near-Aleppo) | 173 | **129** | 161 |

Intervalos de 95% para a diferença de erros, sorteando linhas de novo (5.000 vezes):

| Diferença | Piloto (39 linhas) | Teste (244 linhas) |
|---|---|---|
| `leitor-v2` − Colab | 0 (−9 a 8) | 12 (−26 a 51) |
| `leitor-v2` − near-Aleppo, Actions | −6 (−19 a 6) | 44 (13 a 77) |
| near-Aleppo, Actions − Colab | 6 (−3 a 16) | −32 (−66 a 2) |

- **O piloto não separa os três modelos.** Todos os intervalos incluem o zero.
- **No teste, só o `leitor-v2` e o near-Aleppo do Actions se separam**, com a ressalva do gabarito, que é o próprio near-Aleppo.
- **O mesmo texto deu 129 e 161 erros** em dois treinos com pontos de partida diferentes. O modo de treinar pode pesar tanto quanto o texto escolhido.
- O Colab também não põe ḥolam indevido no nome divino (0 em 4), mas deixou de ler o de Jr 1:6.
- A confirmação em linhas novas continua necessária. Ela está em andamento com Sofonias inteiro ([critério](../leitor/comparacao/README.md)).
