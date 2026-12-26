# Usar outros leitores, textos e serviços

O projeto tem dois objetivos: um **método aberto** para obter um texto confiável, e um texto feito com ele. O método não depende de nenhum modelo, texto ou empresa. O que usamos hoje é só um arranjo possível.

| Peça | O que o método exige | O que usamos hoje |
|---|---|---|
| Leitura A | qualquer leitor que separe as palavras: pessoa, IA ou programa | Claude |
| Leitura B | outro leitor, independente do primeiro | Kraken treinado em Alepo |
| Controle | qualquer texto vocalizado com os mesmos versículos | Leningrado (OSHB/WLC) |
| Texto de treino do leitor | qualquer texto vocalizado, se houver treino | veja `leitor/treinos/` |
| Decisão | pessoas que leiam hebraico com vogais e acentos | um revisor |

Um arranjo melhor ou pior muda o **trabalho** e a **taxa de erro**, que são medidos. Não muda as regras: leituras seladas, controle que só aponta suspeitas, decisão humana e nível declarado.

## Leitores: `leitores/NOME.json`

`python3 aleppo.py ler COLUNA PARTE LEITOR` baixa a foto, faz a leitura e a sela. PARTE é `A`, `B`, `A-margem` ou `B-margem`. Requer `pip install pillow`.

**Serviço com chave de API.** Há fichas para `claude`, `chatgpt`, `gemini`, `openrouter-nemotron`, `openrouter-gemma` e `local` (Ollama e parecidos, sem internet).

1. Preencha `modelo` na ficha com o nome que o serviço usa. O modelo precisa aceitar imagens.
2. Defina a chave na variável de ambiente indicada em `chave`, por exemplo `export GEMINI_API_KEY=...`. **Nunca a escreva em arquivo.** No GitHub, cadastre-a em *Settings > Secrets and variables > Actions* e rode a automação **ler**.
3. `python3 aleppo.py ler COLUNA A gemini`

Outro serviço: copie uma ficha e mude `url`, `chave` e `modelo`. `protocolo` é `openai` (chat completions, que muitos serviços aceitam) ou `anthropic`. O que estiver em `extra` vai junto no pedido, por exemplo `{"temperature": 0}`.

O recorte da foto é enviado ao serviço. Confira os termos dele, o preço e os direitos da imagem. O protocolo `openai` já leu uma passagem num serviço real (Google, Gemini 3.8 Flash). O `anthropic` só foi testado com um serviço simulado.

**Programa local.** Com `"tipo": "programa"`, `comando` pode ser qualquer programa que escreva em `{saida}` uma linha `NÚMERO TEXTO` por linha do manuscrito. Ele pode receber `{foto}` ou `{recortes}` (pasta com um recorte por linha). Se não separa palavras, declare `"escrita_continua": true`; se for a leitura A, a divisão de palavras vem do controle.

**Pessoa, ou conversa num site.** Siga `prompts/leitura.md`, escreva o arquivo em `leituras/COLUNA/` e sele com `registrar`.

## Textos: `textos/NOME.json`

Servem de controle, de texto de treino ou dos dois.

```
python3 aleppo.py texto meu-texto linhas "meus-textos/{livro}.txt" Jer Zeph
python3 aleppo.py controle meu-texto
```

O endereço pode ser uma URL. Cada livro fica fixado pelo SHA-256. Formatos:

- `osis`: como o do OSHB.
- `mam-json`: o do MAM-parsed-plus e do near-Aleppo.
- `linhas`: um versículo por linha, `Jer.1.5 texto`, com `{ketiv|qere}` onde houver. `{|qere}` lê-se sem estar escrito; `{ketiv|}` está escrito e não se lê.

Preencha a licença. Ela pode alcançar o que você publicar: trechos do controle aparecem em `divergencias/` e `revisao/`, e um modelo treinado pode herdar a licença do texto de treino.

**Treinar com outro texto:** crie uma ficha em `leitor/treinos/` e rode as automações `preparar-treino` e `treinar-leitor` com o nome dela. Com GPU, sem o limite de 5 horas do GitHub, use o [caderno do Colab](https://colab.research.google.com/github/Marhc/aleppo-codex-osis/blob/main/leitor/treinar_gpu.ipynb). Para aproveitar as linhas já localizadas, `TREINO=nome python3 leitor/treinar.py trocar-texto leningrado`. Em `leitor/modelo.json`, diga em `treinado_com` qual foi o texto.

## Arranjos: `arranjos/NOME.json`

Dizem qual é o controle e como funciona a triagem. A coluna `arranjo` de `colunas.csv` escolhe um. Para comparar dois arranjos na mesma passagem, registre-a duas vezes, com nomes diferentes.

## O arranjo `automatico` (em teste)

Dois leitores treinados fazem as leituras, uma IA geral examina o que sobra e uma pessoa decide no fim. São duas filas no GitHub Actions, que não esperam uma pela outra:

- **leitores**: lê as páginas listadas em `fila.txt`. Acha as linhas, descobre os versículos comparando com o controle, registra as colunas e faz as leituras A e B. Para ler mais páginas, acrescente uma faixa ao arquivo.
- **examinador**: pega cada coluna já lida e sem exame. Vê só o recorte e as opções embaralhadas, sem saber de quem é cada uma. As respostas ficam em `exames/`.

O exame **não é uma decisão**. A ideia é evitar que leituras duvidosas de Leningrado entrem no texto, sem mandar tudo para revisão. Por isso o exame só conta quando confirma o controle, e mesmo assim só depois de as decisões das pessoas provarem que esse tipo de resposta é seguro, pela mesma regra da triagem abaixo. Se contraria o controle ou fica em dúvida, decide uma pessoa.

Limites próprios: a divisão de palavras, o maqqef e o paseq vêm do controle, porque os leitores não os leem. Em Sofonias, revisto por inteiro, isso coincidiu com Alepo em todas as 706 palavras, nos 99 maqqefs e nos 5 paseqs. O sof pasuq não é transcrito: em 17 de 48 casos, Alepo não o traz onde o Leningrado o tem; da margem, só se conferem os lugares em que o controle tem qere. O OSIS avisa disso. Para comparar outro examinador, rode a automação **examinador** com o nome da ficha.

**Quando o leitor B e o controle concordam contra o leitor A**, o acordo vale pouco, porque o B aprendeu com o texto do controle. Esses pontos vão para revisão, com uma exceção: se a leitura A troca letras, sem mudar o número delas, e forma uma palavra que não existe em nenhum lugar do controle, o erro é provavelmente dela. Esse tipo de ponto também precisa provar que é seguro, como os outros. Letras a mais ou a menos (escrita plena ou defectiva) e diferenças só de sinais ficam sempre com a pessoa: é aí que Alepo tem hábitos próprios. A lista de palavras está em `textos/formas-leningrado.txt`.

## O arranjo `sozinho`: sem revisor

Lê o códice inteiro sem esperar por ninguém. O texto sai no nível `automatico`, abaixo de todos os que uma pessoa viu, e o arquivo diz isso.

1. **Leitores.** A é um dos dois modelos treinados no códice, sempre o que não viu aquele livro; B é o `leitor-v2`. Para cada ponto, `leitor/pesar.py` mede quanto cada um aceita cada opção.
2. **Certeza.** As notas dos dois leitores e o controle viram um número de 0 a 1. Os pesos não foram escolhidos à mão: `leitor/calibrar.py` os ajusta em Sofonias, que uma pessoa decidiu, e mede o acerto em colunas que não entraram no ajuste.
3. **Examinadores.** Os pontos menos certos vão para IAs gerais, conforme os cortes em `arranjos/sozinho.json`. Elas não veem a opinião dos leitores nem sabem qual opção é a do controle; escolhem e dizem a própria certeza, de 0 a 100. A escolha entra na conta com o peso que mostrou em Sofonias. Um examinador ainda não medido ali não conta.
4. **Texto.** Vale a opção de maior certeza. Abaixo de 0,9, a palavra sai marcada como incerta.
5. **Revisão, quando houver.** `revisao/prioridades.csv` lista esses pontos: primeiro os de menor apoio dos examinadores, depois os de menor certeza dos leitores.

6. **Colunas falsas.** O programa que acha as linhas às vezes toma por texto a Massorá, uma nota de fim de livro ou uma página em duas metades. Depois da leitura, `leitor/registrar.py --falsas` compara a coluna com os versículos em que ela foi registrada e retira a que tem acerto abaixo de 0,7, com aviso em `paginas.csv`. O trecho fica como não lido.
7. **Livro pronto para revisão.** `python3 aleppo.py prontos` lista os livros com todas as páginas lidas, sem notas por refazer e com os pontos menos certos já examinados: um examinador, pago ou gratuito, nos que têm certeza abaixo de 0,47, e dois nos abaixo de 0,40. A automação **avisar** abre uma issue para cada um. A automação abre então uma issue "Primeira revisão (só o proprietário)", trancada, e manda publicar a primeira edição automática (`publicar-automatico`, que o proprietário liga com a variável `PUBLICAR_AUTOMATICO`). Não se publica sozinho o livro em que algum versículo tenha 10 letras ou mais a menos que o controle, fora de lacuna e de beira de folha perdida: quase sempre é uma linha que o programa não achou.
8. **Segunda revisão.** `revisao/livros/LIVRO.html` leva a uma segunda pessoa os mesmos tipos de ponto em todos os livros: certeza abaixo de 0,9; os dois leitores contra o controle; e o que saiu com nota ou marca de incerto. Sofonias, anterior a esse cálculo, usa a certeza da leitura de calibração. A segunda revisão não cobre tudo, por isso não leva sozinha a `revisto`. O revisor é a conta do GitHub que publica o resultado na issue, e nunca um nome escrito no texto: a automação **segunda-revisao** confere e responde, e só importa depois que o dono do projeto comenta `/aceitar CONTA`. A conta e o comentário ficam em `revisores.csv`.
9. **Publicação sem revisão.** Um livro lido por inteiro pode sair em Releases como `automático`, com as palavras incertas marcadas. `leitor/medidas.py LIVRO` o compara antes com o near-Aleppo (ou com o MAM, nos livros que ele não traz) e com Leningrado e grava o resultado em `medidas.csv`.
10. **Linhas que os leitores não leem.** Quando a tinta está tão gasta que os dois leitores erram a linha toda, ela pode ser lida por outra IA na foto com o contraste tratado, e o texto vai para `releituras.csv`. Essa IA tem Leningrado à vista, por isso a releitura não é testemunho independente: a letra ou o sinal que não se vê leva `?` ou `~` e uma nota. As leituras seladas em `leituras/` não mudam. Uma pessoa ainda pode decidir de outro modo na revisão.

**O que ele faz mal.** Nos lugares em que Alepo difere de Leningrado, acerta bem menos do que no resto: em Sofonias, os leitores sozinhos recuperaram 26 de 70 dessas leituras, contando os dois modelos. Quando erra, tende à forma do controle. A certeza foi calibrada num livro só. Livros poéticos ficam de fora, e da margem nada se lê. Os cânticos dentro da prosa (Dt 32, Jz 5, 2 Sm 22), escritos em duas partes por linha, e outras páginas em duas metades (Js 12) saem fora de ordem e são retirados.

## Triagem: cada arranjo prova a sua

Rever todos os pontos é seguro e caro. A triagem permite rever só uma parte, mas **nenhum leitor é tido como confiável de antemão**.

1. No começo, **todos** os pontos vão para revisão.
2. As decisões dos revisores são contadas por tipo de ponto e por arranjo. Os tipos que podem ser poupados são dois: um leitor e o controle concordam contra o outro leitor; ou os três concordam, e o ponto era só de conferência.
3. Se o limite superior de 95% para "o revisor contrariou a regra" ficar abaixo de `limite` (5% no arranjo padrão), a regra passa a valer para aquele tipo. Sem nenhuma contradição, isso pede 59 decisões.
4. Mesmo então, uma **amostra sorteada** (10%) continua indo para revisão. Se as contradições aparecem, o tipo volta a ser revisto inteiro, também nas colunas já feitas.
5. Vão **sempre** para revisão: os pontos em que os dois leitores concordam contra o controle (as leituras próprias do manuscrito), os três diferentes, as dúvidas e todo qere. E também aqueles em que o único apoio do controle é um leitor treinado com o próprio controle, porque os dois não são testemunhas separadas.

Trocar um leitor, o modelo, a instrução ou o controle **zera a contagem**: a prova de um arranjo não vale para outro. Uma coluna com pontos aceitos por regra fica no nível `triado`, abaixo de `provisorio`, e o OSIS diz quantos são.

`python3 aleppo.py triagem` mostra a situação. Sem a chave `triagem`, tudo vai sempre para revisão.

**O que a triagem não garante.** Ela mede a concordância com os revisores, que também erram, e não vê o erro que os dois leitores e o controle repitam juntos. Isso só a medição do passo 5 do [método](METODO.md) mostra. Os números 5% e 10% são escolha deste projeto, não padrão estabelecido.

## O que ainda é fixo

- Duas leituras e um controle por coluna, nem mais nem menos.
- Vocalização tiberiense.
- O treino automático supõe páginas de três colunas como as de Alepo e usa o Kraken.
