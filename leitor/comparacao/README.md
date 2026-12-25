# Comparação de modelos em linhas novas

Sofonias inteiro, menos as 14 linhas do piloto: 178 linhas que nenhum dos modelos viu no treino. As leituras desta pasta servem só para escolher entre modelos treinados. **Não entram em `leituras/`, na comparação, nas decisões nem no texto.**

| Pasta | Modelo | Imagem lida |
|---|---|---|
| `leituras/sofonias-*/B.txt` | `leitor-v2` (Leningrado), a leitura B oficial | foto registrada |
| `near-aleppo-actions/` | near-Aleppo, treinado no GitHub Actions | foto registrada |
| `near-aleppo-colab/` | near-Aleppo, treinado no Colab | capturas de tela da foto, em outra escala |
| `leitor-v2-capturas/` | `leitor-v2`, para comparar com o do Colab nas mesmas condições | capturas de tela da foto |

**Critério, fixado antes da revisão (23/12/2026):** o gabarito será o texto decidido pela revisão humana. Compara-se a soma de erros de letras, vogais e acentos, com intervalo de 95% por sorteio de linhas. O `leitor-v2` só é trocado se a diferença em favor de outro modelo não incluir o zero. O near-Aleppo do Actions é julgado contra a leitura B oficial; o do Colab, contra `leitor-v2-capturas/`.

**Um limite:** o revisor vê as opções da leitura A, do `leitor-v2` e do controle, mas não as dos outros dois modelos. Isso pode favorecer um pouco o `leitor-v2`.

## Resultado, 24/12/2026

Sofonias inteiro, 178 linhas, contra o texto decidido (`python3 leitor/placar.py sofonias-01 ... sofonias-10`).

| Erros | `leitor-v2` | near-Aleppo, Actions | `leitor-v2`, capturas | near-Aleppo, Colab |
|---|---|---|---|---|
| Letras (2.746) | 150 | 135 | 136 | 136 |
| Vogais (2.240) | 183 | 175 | 148 | 151 |
| Acentos (660) | 119 | 91 | 104 | 98 |
| **Total** | **452** | **401** | **388** | **385** |

- `leitor-v2` − near-Aleppo do Actions: 51, intervalo de 95% de −6 a 112.
- `leitor-v2` − near-Aleppo do Colab, nas mesmas capturas: 3, de −52 a 58.

**Os dois intervalos incluem o zero. Pelo critério, o `leitor-v2` continua em uso.** A vantagem do near-Aleppo do Actions vem das partes nítidas (22 erros a menos nas 83 linhas da parte 1) e some nas 26 linhas mais gastas (5 a mais).

O estado da foto pesa muito mais que o modelo: o `leitor-v2` errou 66 sinais nas 83 linhas da página nítida e 186 nas 26 linhas da coluna mais gasta. Por linha, são 9 vezes mais.

**A leitura A (IA geral) no mesmo placar:** 12 erros em 5.646 (2 letras, 4 vogais e 6 acentos), 3 nas 97 linhas nítidas e 9 nas 81 da página gasta. Não é comparável com os modelos:

- ela conhecia o texto de Sofonias, e pelo menos um erro (3:11 `עלילתיך`, escrito pleno) parece vir da memória;
- o revisor só viu os pontos com divergência ou dúvida. Onde as leituras e o controle concordam num erro, ninguém olhou;
- nos pontos incertos, o texto decidido conserva a forma da leitura A, que ali não conta como erro.

## Treino com o códice inteiro, primeira etapa (24/12/2026)

`leitor/codice.py` divide o códice em duas metades de livros. Sofonias não entra em nenhuma. Mesmas fotos e mesmo gabarito do quadro acima; o critério também é o mesmo, contra o leitor A em uso (near-Aleppo do Actions).

| Erros | leitor A em uso | `codice-1` (Samuel, Reis, Crônicas) | `codice-2` (demais livros em prosa) |
|---|---|---|---|
| Letras (2.746) | 135 | 74 | 100 |
| Vogais (2.240) | 175 | 97 | 133 |
| Acentos (660) | 91 | 71 | 79 |
| **Total** | **401** | **242** | **312** |
| Diferença a favor, intervalo de 95% | | 159 (99 a 222) | 89 (23 a 157) |

Os dois intervalos excluem o zero. O ganho está quase todo na página gasta (81 linhas): 353 erros antes, 199 e 270 agora. Nas 97 linhas nítidas, 48 antes, 43 e 42 agora.

São modelos parciais: 5 e 4 passadas pelos dados, com o treino ainda em curso.

### Segunda etapa (25/12/2026)

| Erros | em uso | `codice-1` | `codice-2` |
|---|---|---|---|
| Letras (2.746) | 135 | 43 | 54 |
| Vogais (2.240) | 175 | 59 | 73 |
| Acentos (660) | 91 | 44 | 54 |
| **Total** | **401** | **146** | **181** |
| Diferença a favor, intervalo de 95% | | 255 (184 a 331) | 220 (152 a 293) |

Pontos difíceis em Sofonias, com o `leitor-v2` como leitor B: 200 com o leitor em uso, 99 com `codice-1` e 114 com `codice-2`.

### Terceira etapa (25/12/2026)

O texto de referência ganhou o ḥolam de 1:7, o que soma um erro de vogal ao leitor em uso e a alguns dos outros.

| Erros | `codice-1`, etapa 2 | `codice-1`, etapa 3 | `codice-2`, etapa 2 | `codice-2`, etapa 3 |
|---|---|---|---|---|
| Letras (2.746) | 43 | 33 | 54 | 70 |
| Vogais (2.241) | 60 | 62 | 72 | 82 |
| Acentos (660) | 44 | 43 | 54 | 53 |
| **Total** | **147** | **138** | **180** | **205** |
| Pontos difíceis | 99 | 95 | 114 | 122 |
| Precisão na validação | 0,990 | 0,991 | 0,994 | 0,994 |

O treino parou de render: a validação não sai do lugar, e um dos modelos piorou em Sofonias.
