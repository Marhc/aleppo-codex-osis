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

Sofonias inteiro, 178 linhas, contra o texto decidido (`python3 leitor/placar.py sofonias-01 ... sofonias-10`). Três pontos ainda vão a exame e podem mudar os totais em poucas unidades.

| Erros | `leitor-v2` | near-Aleppo, Actions | `leitor-v2`, capturas | near-Aleppo, Colab |
|---|---|---|---|---|
| Letras (2.746) | 149 | 136 | 136 | 136 |
| Vogais (2.240) | 183 | 174 | 148 | 152 |
| Acentos (660) | 119 | 91 | 104 | 98 |
| **Total** | **451** | **401** | **388** | **386** |

- `leitor-v2` − near-Aleppo do Actions: 50, intervalo de 95% de −8 a 111.
- `leitor-v2` − near-Aleppo do Colab, nas mesmas capturas: 2, de −53 a 57.

**Os dois intervalos incluem o zero. Pelo critério, o `leitor-v2` continua em uso.** A vantagem do near-Aleppo do Actions vem das partes nítidas (22 erros a menos nas 83 linhas da parte 1) e some nas 26 linhas mais gastas (5 a mais).

O estado da foto pesa muito mais que o modelo: o `leitor-v2` errou 66 sinais nas 83 linhas da página nítida e 186 nas 26 linhas da coluna mais gasta. Por linha, são 9 vezes mais.
