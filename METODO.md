# Método

Objetivo: transcrever letras, vogais, dagesh, acentos, gaʿyot e as notas de qere da margem do Códice de Alepo a partir das fotografias, de modo que qualquer pessoa possa refazer o resultado e contestar cada sinal.

O método não depende dos leitores nem dos textos que usamos: qualquer pessoa ou IA pode ler, e qualquer texto vocalizado pode servir de controle. Veja [ARRANJOS.md](ARRANJOS.md).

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
| `rascunho` | alguma divergência sem revisor, ou revisores em desacordo sem um primeiro revisor nem valor automático a que voltar | trabalho interno |
| `triado` | um revisor humano em todas, menos nas que uma regra já provada aceitou ([triagem](ARRANJOS.md#triagem-cada-arranjo-prova-a-sua)) | leitura, com mais ressalva |
| `provisorio` | um revisor humano em todas | leitura, com ressalva |
| `revisto` | dois revisores independentes concordam, uma terceira pessoa desempatou, ou o primeiro revisor reexaminou a foto e aderiu à maioria | pesquisa, com a taxa de erro medida ao lado |

O nível de uma coluna é o do seu pior ponto. Um segundo revisor pode elevar o nível, nunca baixá-lo: onde discorda, vale o primeiro, e o ponto fica em `revisao/discordancias.csv` até uma terceira pessoa desempatar.

Quando dois ou mais revisores concordam entre si contra o primeiro, e são mais do que os que ficam com ele, o texto não muda sozinho: uma issue "Reexame" chama o primeiro a olhar a foto de novo. Se ele adere, o ponto passa a revisto. Se mantém a sua leitura, ela vale, mas o ponto não sobe de nível. Enquanto as leituras divergirem, a nota do ponto diz quantos leram de outra forma, e o que leram.

Uma pessoa sozinha já produz texto utilizável, sem que ele pareça mais seguro do que é.

## Etapas

**1. Registrar a coluna** em `colunas.csv`: imagem, hash, região em pixels (`x`, `y`, `l`, `a`), faixa horizontal que inclui as margens (`margem_x`, `margem_l`), linhas, primeiro e último versículo. Se a coluna corta um versículo, marque `parcial_inicio` ou `parcial_fim` com 1 e confira o corte na imagem: uma omissão do escriba nesse ponto passaria despercebida.

**2. Duas leituras independentes** segundo `prompts/leitura.md`. Leitores diferentes, que não se veem. Sinais trocados por palpite são o maior risco com vogais e acentos, porque quem conhece a palavra adivinha a vogal; daí a ordem de ver a forma antes do nome.

A leitura B pode vir do [leitor treinado em Alepo](piloto/leitor-2.md), que erra em lugares diferentes dos de uma pessoa ou de uma IA geral. Ele não separa palavras nem escreve maqqef e sof pasuq; nesses pontos a comparação usa só a leitura A e o controle. Um leitor treinado repete hábitos do texto com que aprendeu: o `leitor-v1`, treinado com o MAM, põe um ḥolam no nome divino que a foto não tem.

**2b. Duas leituras da margem** segundo `prompts/margem.md`, em `A-margem.txt` e `B-margem.txt`. É uma passada própria, para que a atenção ao texto não prejudique a margem. Quem leu e não achou qere escreve `nenhuma`; sem isso, a coluna não passa de `rascunho`.

**3. Comparação automática,** letra a letra e sinal a sinal, de A com B e com o controle (no arranjo atual, o Códice de Leningrado, OSHB/WLC), fixado por hash. Tipos:

- `leitura`: A e B discordam.
- `variante?`: A e B concordam contra o controle. É aqui que aparecem as leituras próprias de Alepo.
- `duvida`: um leitor marcou incerteza.
- `conferir`: sheva ou ḥaṭef em א ה ח ע. Confere-se sempre, porque a diferença é pequena na página e frequente entre códices.
- `apontado`: todos concordam, mas uma pessoa estranhou a foto e registrou a letra em `apontados.csv`, com o motivo. Decide-se como os outros. É a saída para um erro que A, B e controle repitam juntos.
- `qere esperado`: o controle tem um qere, e nenhum leitor viu a nota. Manda olhar a margem de novo; não preenche nada.
- `lacuna`: não pede decisão.

Os itens de qere trazem `qere` na coluna `camadas`.

**4. Revisão humana** em `revisao/COLUNA.html`. A página mostra o recorte da linha e as opções sem dizer de quem são. Cada revisor grava seu arquivo sem ver o do outro.

O texto é diplomático: traz o que se vê no manuscrito, não o que se esperava encontrar.

- Se a foto é clara, vale a foto, por estranha que seja a palavra.
- Se a foto admite duas letras ou dois sinais, fica o que o revisor acha mais parecido com o traço, marcado como incerto.
- Um sinal só entra no texto se algo se vê no lugar dele. Se a forma é difícil de distinguir, mas combina com um sinal conhecido, entra marcado como incerto; se nem isso se vê, fica fora, e a nota avisa.
- Sem revisor, três padrões seguem a leitura A mesmo contra a B e o controle: o Nome com ḥolam no he, אדנָי sem ḥolam, e ḥatef onde o controle tem sheva. Neles, Leningrado e o leitor treinado com ele têm um hábito que não é o de Alepo, e uma pessoa deu razão à leitura A em 57 de 58 pontos conferidos na foto (27/12/2026). O contrário, A com sheva e o controle com ḥatef, não entra na regra. Em cada livro, até seis desses pontos vão à primeira revisão, misturados aos outros, para que a regra continue sendo conferida.
- A nota precisa fazer sentido para quem não conhece o caso: diz o que está errado na letra ou na foto. Ponto sem problema não leva nota. Descreve só o que a foto mostra, sem afirmar nada sobre o pergaminho que só um exame direto provaria. O que não entrou se diz "omitido nesta transcrição", e a leitura nunca se justifica por outro manuscrito: a palavra do controle vem no fim, só para comparar.
- O sentido, o uso no próprio livro e outros códices não mudam o texto. Aparecem em nota (`notas.csv`: o ponto e a explicação em português e inglês), que descreve o que se vê, sem afirmar que o copista errou. O programa acrescenta a cada nota a palavra do controle naquele lugar. As notas saem no OSIS (`<note type="x-leitura">`) e no fim do `.txt`.
- O que um arranjo toma do controle, como a divisão de palavras e o maqqef, precisa estar dito no próprio arquivo. Onde a edição digital de Alepo e o controle diferem no maqqef, uma pessoa olha a foto, numa página que mistura esses lugares a outros em que os dois concordam; o que ela vê, igual ao controle ou não, fica em `divisao.csv`, e esses lugares vão também à segunda revisão.
- Nos livros de prosa, um classificador treinado no próprio códice (`leitor/sinais.py`) olha todos os fins de palavra. Uma pessoa confere na foto os lugares em que ele tem certeza de que falta o maqqef que as duas edições trazem, os paseq em que as edições divergem e uma amostra dos demais. Nos Profetas Menores, uma pessoa conferiu todos os paseq de Leningrado e os lugares em que o classificador viu sinal de outro. Nos outros livros de prosa, conferiu os paseq de Leningrado em que ele não teve certeza e os lugares em que ele viu um que Leningrado não tem, menos os de palavra com maqqef ou com acento que já a separa da seguinte. Onde as edições divergem no maqqef e o classificador tem certeza, vale ele. Uma pessoa conferiu também os lugares em que as duas edições trazem maqqef e o classificador hesita. A gramática só ajuda a decidir quando há vestígio claro do sinal na foto. Onde uma lacuna, mancha ou borrão impede vê-lo, ele não é transcrito, e a nota diz isso. Quando se esperava o maqqef, a nota diz também isso e cita os acentos que levam a essa conclusão. O resultado fica em `maqqef.csv`, com quem decidiu cada lugar.
- Nos livros automáticos, `aleppo.py omissoes` compara o texto pronto com o controle e lista as palavras que sumiram sem aviso. Uma pessoa olha cada lugar na foto, e o que ela vê fica em `trechos.csv`. Só se transcreve a letra que se distingue com segurança: a que falta vira um ponto entre colchetes, `[.]`, mesmo quando o sentido a deixa adivinhar, e a nota diz o que se vê ali. `[…]` marca pergaminho perdido, sem dizer quanto falta; junto da palavra, sem espaço, diz que o corte passa por ela.

**5. Medição.** A comparação não vê um erro que A, B e controle repitam juntos. Por isso:

- **Amostra:** duas pessoas que não participaram conferem, em separado, todas as letras e sinais de trechos sorteados, com semente publicada antes. Conte os erros por camada e use `limite ERROS TOTAL`.
- **Erros plantados:** na cópia que cada uma recebe, troque sinais em lugares sorteados e publique antes o hash do gabarito. A parte que a pessoa acha mostra quanto vale o que ela confirmou. Num [teste](piloto/revisao-1.md), um revisor achou 8 de 18: sem essa medida, "nenhum erro encontrado" não significa "nenhum erro".
- **Teste cego:** `cego` apaga letras e sinais da imagem em pontos sorteados. Publique `compromisso.txt` antes e o gabarito depois.

**6. Publicação** com o nível e as taxas medidas.

## Primeiro piloto

Três trechos dos Profetas, lidos por uma IA e selados antes da comparação: nenhum erro em 610 letras e 517 vogais, dagesh e pontos de shin; 1 erro em 145 acentos e gaʿyot. **Não vale como taxa de erro do método:** o leitor conhecia o texto e foi ele mesmo que julgou as diferenças. Detalhes em [piloto/README.md](piloto/README.md).

## Metas propostas

| Camada | Itens conferidos na amostra | Limite superior de 95% |
|---|---|---|
| Letras | 30.000, até 1 erro | 0,02% |
| Vogais e dagesh | 10.000, até 5 erros | 0,11% |
| Acentos e gaʿya | 10.000, até 10 erros | 0,17% |

Inclua páginas danificadas e informe-as em separado.

## Qere

De onde vem o qere, nesta ordem:

1. **A nota da margem,** com `ק` ou `קרי`, ou na forma `יתיר ו` ("vav a mais"), como em Jr 1:5. É a única fonte das letras do qere.
2. **As vogais escritas no texto.** O escriba pôs no ketiv as vogais do qere. Vogais que não combinam com as letras são indício de que há nota.
3. **Outros códices,** só como alerta (`qere esperado`). Alepo pode não ter a nota, ou ter outra.

No OSIS, o texto traz o ketiv com os sinais que o manuscrito lhe dá, em `<seg type="x-ketiv">`, e a nota traz as letras do qere, sem vogais, como na margem. A ferramenta não monta um qere vocalizado, porque isso seria inferência.

- Nota ilegível: `<rdg type="x-qere-ilegivel"/>`. Palavra escrita e não lida: `<rdg type="x-qere"/>` vazio. Palavra lida e não escrita: nota sem `<catchWord>`.
- Se o controle espera um qere e os revisores confirmam que Alepo não o traz, isso fica registrado em `divergencias/` e `decisoes/`, e o texto sai sem nota.
- O controle digital não dá vogais ao ketiv. Para comparar, a ferramenta passa as vogais do qere do controle às letras iguais do ketiv. Isso só muda o que é apontado como suspeita.
- O qere perpétuo (nome divino, ירושלם, הוא por היא) não costuma ter nota e não é apontado.

## Decisões de codificação

- **Sinais de mesma forma** que o Unicode separa pela função (merkha e gaʿya ou silluq, pashta e qadma, yetiv e mahpakh, deḥi e tipeḥa, zarqa e tsinorit, geresh e geresh muqdam, galgal e atnaḥ hafukh, qamats gadol e qatan) são comparados pela forma. O código final segue o controle, quando ele tem um sinal da mesma forma na mesma letra. Isso é convenção de codificação, não dado do manuscrito.
- **Gaʿya e silluq** usam o mesmo código.
- **Merkha e gaʿya** são o mesmo traço quase vertical nas fotos examinadas; só a posição na frase os separa. A leitura registra que há um traço, e nenhum revisor tem de escolher entre os dois. A presença ou a falta do traço continua a ser comparada. Se o controle não tem traço naquela letra, fica o código da leitura A, e o ponto vai para revisão. Decidido em 23/12/2026, depois da [primeira revisão](piloto/revisao-3.md).
- **Gaʿya de tom secundário:** quando o controle não tem traço naquela letra, o traço recebe o código de gaʿya, e não o de merkha, se a palavra já tem outro acento ou se o maqqef a liga à palavra seguinte, que leva o acento. A merkha é, em regra, o acento da palavra; a gaʿya marca o tom secundário. A palavra com tevir tem regra própria, a seguir. A regra vale para os livros de prosa e, desde 1/1/2027, também para os Salmos; ali ela só alcança o traço que vem antes do acento da palavra ou numa palavra com maqqef, porque a merkha que vem depois do ole é o próprio acento. Não muda o que se lê na foto. Decidido em 31/12/2026.
- **Merkha na palavra do tevir:** o traço que vem antes do tevir, na mesma palavra, recebe o código de merkha, mesmo que o controle traga gaʿya, quando está sob ṣere, ḥolam ou qamats, a letra seguinte tem sheva ou ḥatef e a palavra anterior do versículo não tem acento conjuntivo, como em יֵ֥לְכ֛וּ (Os 5:6). Ali a merkha é o servo do tevir. A regra está na *Horayat ha-Qore* e em Heidenheim (*Mishpete ha-Teʿamim*, 1808, porta 2); os editores do *Miqra ʿal pi ha-Masorah*, que citam Yeivin (*Keter Aram Tzova*, p. 217–218), também a seguem. É convenção de codificação: a forma do traço não distingue os dois sinais. Vale só para os livros de prosa. Decidido em 31/12/2026.
- **Paseq e legarmeh** usam o mesmo código.
- **Nome divino:** transcreve-se o que está escrito.

## Limites conhecidos

- Ficam fora: rafe, a Massorá que não é qere, os círculos, e a posição da gaʿya à esquerda ou à direita da vogal.
- Vogais escritas num espaço sem letras (qere sem ketiv) não têm onde ser transcritas; só a nota da margem é registrada.
- A divisão em versículos vem do controle. Os espaços são julgamento do leitor A.
- O gerador do teste cego é preliminar: letras apagadas deixam borrão visível, e as "encurtadas" nem sempre são vav. Detecção alta não prova boa leitura; detecção baixa reprova.
- Só se transcreve o que se conserva. Quase toda a Torá se perdeu.

## Direitos

O texto do códice é de domínio público. As imagens são as do Wikimedia Commons, usadas também pelo Wikisource em hebraico. A principal é o [PDF completo do códice](https://commons.wikimedia.org/wiki/File:1_Aleppo_Codex_FULL_high-resolution.pdf), feito com as imagens do [Internet Archive](https://archive.org/details/Aleppo_Codex); as fotografias são de Ardon Bar-Hama. As condições de uso estão na página de cada arquivo.

O repositório não guarda imagens nem recortes, só os endereços: não os inclua. As páginas de `revisao/livros/` seguem essa regra, e o navegador do revisor abre a foto direto do Commons. Os programas baixam o PDF uma vez, guardam-no para os trabalhos seguintes, identificam-se com o endereço do projeto e esperam quando o servidor pede.

O arranjo `padrao` não usa o MAM, que é CC BY-SA, nas leituras nem nas decisões, para manter a transcrição em CC0. O arranjo `automatico`, em teste, é diferente: o leitor A foi treinado com o near-Aleppo, que deriva do MAM. O texto do MAM não entra na transcrição, mas o leitor pode ter aprendido hábitos dele ([fontes e licença do modelo](leitor/MODELO-near-aleppo.md)). No treino, ele esteve por trás do `leitor-v1`; o `leitor-v2`, em uso, aprendeu só com o Leningrado ([resultado](piloto/leitor-2.md)). Quem montar outro arranjo pode fazer outra escolha, respeitando a licença do texto. Em nenhum arranjo se copia de uma edição para a leitura ou para a decisão: deixaria de ser leitura independente. O `leitor-v1` foi treinado com ele; o seguinte usa só o Leningrado, em domínio público. Nos livros poéticos, que o near-Aleppo não traz, os leitores A (`leitor-ps-a` e `leitor-jp-a`) foram treinados com o próprio MAM, e os leitores B (`leitor-ps-b` e `leitor-jp-b`), com Leningrado ([fontes e licença dos A](leitor/MODELO-poeticos-a.md), [dos B](leitor/MODELO-poeticos-b.md)).
