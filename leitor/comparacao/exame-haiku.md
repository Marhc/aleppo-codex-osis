# Exame por IA: Claude Haiku 5.5 em Sofonias

As respostas do Haiku nos 369 pontos das colunas `auto-sofonias-*` foram comparadas com as decisões que um revisor já tinha tomado, na mesma passagem, em 288 deles. As dúvidas do revisor contam pelo valor que ele escolheu. Limite: Clopper-Pearson, 95%, unilateral.

| Situação | Pontos | Erros | Limite de 95% |
|---|---|---|---|
| Leitor A = controle, sem exame | 153 | 1 | 3,1% |
| Leitor A = controle, e o Haiku confirma | 112 | 0 | 2,6% |
| Leitor A ≠ controle, e o Haiku escolhe o controle | 55 | 6 | 20,4% |
| Leitor A ≠ controle, e o Haiku escolhe outra forma | 60 | 44 (contra a escolha do Haiku) | – |

Conclusão: o Haiku só é seguro onde quase não faz falta. Nos pontos que nem as leituras resolvem, erra demais para poupar a revisão. Por isso o exame passou a ser feito só nesses pontos, e outro examinador será medido neles.

Duas rodadas. Na primeira, com 12 pontos por pedido, acertou 82 de 276 e lia o hataf como patah; custou US$ 0,10. Na segunda (`claude-haiku-5-5-pensa`), com a instrução corrigida, 4 pontos por pedido e mais raciocínio, acertou 172 de 276; custou US$ 0,26. A instrução foi corrigida depois de ver os erros da primeira, nos mesmos pontos: em texto novo, o resultado pode ser um pouco pior. A tabela é da segunda.
