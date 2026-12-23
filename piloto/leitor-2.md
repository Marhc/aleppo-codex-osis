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

## Segundo treino: critério fixado antes do resultado

Iniciado em 23/12/2026, outra vez a partir do BiblIA e com as mesmas páginas de teste. Muda o seguinte:

- Os sinais de mesma forma têm um só código no texto de treino (merkha e gaʿya, pashta e qadma, e os outros do método).
- Ficam fora do treino as linhas com o nome divino ou `אדני`, cuja vocalização o MAM padroniza: 453 das 4.546. Restam 4.093.

O modelo novo só substitui o `leitor-v1` se cumprir as duas condições, sempre com os sinais de mesma forma unidos:

| Conjunto | Erros do `leitor-v1` (letras + vogais + acentos) | Condição |
|---|---|---|
| Páginas de teste, sem as linhas com o nome divino (225 linhas) | 30 + 53 + 51 = 134 | menos de 134 |
| Piloto (39 linhas) | 7 + 14 + 10 = 31 | no máximo 31 |

As linhas com o nome divino saem dessa conta porque o próprio MAM diverge da foto ali. As páginas de teste já serviram para avaliar o primeiro modelo; com esta escolha, deixam de ser um teste inteiramente novo.
