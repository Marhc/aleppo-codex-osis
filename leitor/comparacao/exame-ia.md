# Quem pode examinar os pontos difíceis

Pontos de Sofonias em que o leitor A (near-Aleppo) e o controle discordam, ou há dúvida, comparados com as decisões que um revisor já tinha tomado (24/12/2026). "Ficou com o controle e errou" é o erro mais grave: poria no texto a leitura de Leningrado.

| Examinador | Pontos | Certos | Ficou com o controle | Desses, errados |
|---|---|---|---|---|
| GPT-6 Luna | 135 | 75 | 80 | 17 |
| Claude Haiku 5.5 | 135 | 65 | 55 | 6 |
| Gemini 3.5 Flash-Lite | 135 | 63 | 81 | 23 |
| Cohere Command A Vision (interrompido) | 32 | 3 | 4 | 4 |
| Cohere Command A+ (interrompido) | 5 | 0 | 3 | 3 |
| Notas dos modelos near-Aleppo, somadas (Actions e Colab) | 135 | 49 | 32 | 3 |

"Notas dos modelos": para cada opção, a verossimilhança CTC da linha inteira com essa opção no lugar do ponto; vale a opção de maior nota. Foram calculadas sobre capturas de tela das fotos, não sobre os arquivos originais.

Nenhum chega perto do limite de 5% que a triagem pede. Quando as notas somadas e o Luna ficam ambos com o controle, não houve erro em 16 pontos, mas isso é pouco (limite de 95%: 17%), e a combinação foi escolhida entre várias depois de ver os resultados. Precisa ser confirmada em outro livro.

## Gemini 3.8 Flash (25/12/2026)

Nos 120 pontos difíceis que ele, o Haiku (com raciocínio) e o Luna examinaram:

| Examinador | Certos | Ficou com o controle | Desses, errados |
|---|---|---|---|
| Gemini 3.8 Flash | 88 | 73 | 3 |
| Claude Haiku 5.5 | 66 | 57 | 5 |
| GPT-6 Luna | 63 | 68 | 15 |

É o melhor até aqui, mas o limite de 95% para o erro quando fica com o controle é de 10%, acima dos 5% da triagem. Quando se afasta do controle, erra 27 de 45. Em 1:6 `דרשהו`, disse ver três pontos de qubuts onde uma mancha cobre a foto: a explicação que ele dá não serve de prova. Quando ele e o Haiku ficam ambos com o controle, houve 1 erro em 45 (limite de 10%).
