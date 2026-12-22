# Método

Objetivo: transcrever letras, vogais, dagesh, acentos e gaʿyot do Códice de Alepo a partir das fotografias, de modo que qualquer pessoa possa refazer o resultado e contestar cada sinal.

O método é uma proposta deste projeto. Os critérios numéricos não são padrão estabelecido.

## Princípios

1. **O manuscrito decide.** O controle aponta suspeitas; nunca corrige.
2. **Nada se preenche.** O que se perdeu fica como lacuna.
3. **A confiança é visível.** Todo arquivo declara seu nível, e toda dúvida fica marcada.
4. **O erro é medido,** por camada, e publicado mesmo quando é ruim.
5. **As imagens não são distribuídas.** Guardam-se endereço e hash.

## O que é reproduzível

- **Leitura da imagem: auditável.** Modelos de IA e pessoas variam. A leitura bruta é selada com autor, versão, data, instrução e hash da imagem, e não se altera depois.
- **Da leitura ao OSIS: idêntico byte a byte.** `verificar` refaz tudo.

## Níveis

| Nível | Condição | Uso |
|---|---|---|
| `rascunho` | alguma divergência sem revisor, ou revisores em desacordo | trabalho interno |
| `provisorio` | um revisor humano em todas | leitura, com ressalva |
| `revisto` | dois revisores independentes concordam, ou uma terceira pessoa desempatou | pesquisa, com a taxa de erro medida ao lado |

O nível de uma coluna é o do seu pior ponto. Uma pessoa sozinha já produz texto utilizável, sem que ele pareça mais seguro do que é.

## Etapas

**1. Registrar a coluna** em `colunas.csv`: imagem, hash, região em pixels, linhas, primeiro e último versículo. Se a coluna corta um versículo, marque `parcial_inicio` ou `parcial_fim` com 1 e confira o corte na imagem: uma omissão do escriba nesse ponto passaria despercebida.

**2. Duas leituras independentes** segundo `prompts/leitura.md`. Leitores diferentes, que não se veem. Sinais trocados por palpite são o maior risco com vogais e acentos, porque quem conhece a palavra adivinha a vogal; daí a ordem de ver a forma antes do nome.

**3. Comparação automática,** letra a letra e sinal a sinal, de A com B e com o controle (Códice de Leningrado, OSHB/WLC, fixado por hash). Tipos:

- `leitura`: A e B discordam.
- `variante?`: A e B concordam contra o controle. É aqui que aparecem as leituras próprias de Alepo.
- `duvida`: um leitor marcou incerteza.
- `conferir`: sheva ou ḥaṭef em א ה ח ע. Confere-se sempre, porque a diferença é pequena na página e frequente entre códices.
- `lacuna`: não pede decisão.

**4. Revisão humana** em `revisao/COLUNA.html`. A página mostra o recorte da linha e as opções sem dizer de quem são. Cada revisor grava seu arquivo sem ver o do outro.

**5. Medição.** A comparação não vê um erro que A, B e controle repitam juntos. Por isso:

- **Amostra:** uma pessoa que não participou confere todas as letras e sinais de trechos sorteados, com semente publicada antes. Conte os erros por camada e use `limite ERROS TOTAL`.
- **Teste cego:** `cego` apaga letras e sinais da imagem em pontos sorteados. Publique `compromisso.txt` antes e o gabarito depois.

**6. Publicação** com o nível e as taxas medidas.

## Metas propostas

| Camada | Itens conferidos na amostra | Limite superior de 95% |
|---|---|---|
| Letras | 30.000, até 1 erro | 0,02% |
| Vogais e dagesh | 10.000, até 5 erros | 0,11% |
| Acentos e gaʿya | 10.000, até 10 erros | 0,17% |

Inclua páginas danificadas e informe-as em separado.

## Decisões de codificação

- **Sinais de mesma forma** que o Unicode separa pela função (pashta e qadma, yetiv e mahpakh, deḥi e tipeḥa, zarqa e tsinorit, qamats gadol e qatan) são comparados pela forma. O código final segue o controle, quando ele tem um sinal da mesma forma na mesma letra. Isso é convenção de codificação, não dado do manuscrito.
- **Gaʿya e silluq** usam o mesmo código.
- **Paseq e legarmeh** usam o mesmo código.
- **Nome divino:** transcreve-se o que está escrito.

## Limites conhecidos

- Ficam fora: rafe, Massorá, círculos, qere da margem, e a posição da gaʿya à esquerda ou à direita da vogal.
- A divisão em versículos vem do controle. Os espaços são julgamento do leitor A.
- O gerador do teste cego é preliminar: letras apagadas deixam borrão visível, e as "encurtadas" nem sempre são vav. Detecção alta não prova boa leitura; detecção baixa reprova.
- Só se transcreve o que se conserva. Quase toda a Torá se perdeu.

## Direitos

O texto do códice é de domínio público. Sobre as fotografias há indicações contraditórias, e o Instituto Ben-Zvi reivindica direitos. Não inclua imagens nem recortes, credite Ardon Bar-Hama e o Instituto e, para maior segurança, peça autorização. Isto não é parecer jurídico.

Não use o MAM nas leituras nem como fonte de decisões: ele é CC BY-SA, e deixaria de haver leitura independente.
