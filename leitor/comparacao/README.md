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
