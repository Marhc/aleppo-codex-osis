# Roteiro de revisão e publicação de um livro

A sequência de verificações que usamos em cada livro, da leitura automática até depois de publicar. O que cada nível exige está em [METODO.md](METODO.md); as peças, em [ARRANJOS.md](ARRANJOS.md). `LIVRO` é o código OSIS (`Joel`, `1Chr`).

## 1. Antes da primeira edição automática

- [ ] `python3 aleppo.py prontos` lista o livro: todas as páginas lidas, sem notas por refazer, pontos fracos já examinados.
- [ ] `faltam` está vazio, ou cada versículo que falta tem explicação: folha perdida, ou versículo que o códice não traz (`OMITIDOS` em `aleppo.py`, como Js 21:36–37).
- [ ] `curtos` está vazio. Versículo com 10 letras a menos ou 8 a mais que o controle quer dizer linha não achada, coluna registrada no versículo errado ou tinta que os leitores não leem. Corrige-se a causa:
  - linha não achada ou mal cortada: automação **refazer**, `leitor/lugares.csv`, `leitor/paginas-largas.csv`;
  - coluna que começa ou acaba noutro versículo: `colunas.csv`;
  - tinta gasta: foto com o contraste tratado e, se preciso, `releituras.csv`, com nota onde não se vê.
- [ ] Depois de mudar uma coluna, as notas dos leitores são refeitas (**repesar**) e os pontos novos, examinados.
- [ ] `python3 leitor/medidas.py LIVRO` atualiza a precisão: near-Aleppo ou, onde ele falta, MAM; e Leningrado. Queda em relação à medida anterior se investiga antes de seguir.
- [ ] Publicar: `publicar-texto` com o livro e a edição, ou a rotina automática.
- [ ] Existe a issue "Primeira revisão (só o proprietário)", trancada e atribuída, com o número de pontos atual.

## 2. Primeira revisão humana

- [ ] `python3 aleppo.py primeira LIVRO` faz a página, com os pontos de menor certeza primeiro. Livros grandes vão em lotes de cerca de 60 pontos.
- [ ] As respostas são gravadas em `decisoes/COLUNA/revisor-1.csv`, sem mudança. Contradição ou resposta que não cabe no ponto volta como pergunta.
- [ ] **Segunda passada.** Voltam ao revisor, com foto ampliada, leitura atual e **leitura de Leningrado**:
  - as respostas marcadas como incertas;
  - as que criam uma forma estranha ou contrariam os dois leitores e o controle;
  - os pares fáceis de confundir: dálete e resh (o traço de rafe, aqui, vai sobre o dálete), bet e kaf, vav e zayin, merkha e gaʿya, qamats e pataḥ, sinal gasto e mancha.
- [ ] **Margens.** Procura-se qere em todas as páginas do livro, e não só onde Leningrado o tem.
- [ ] **Notas.** Cada uma diz o que se vê na foto, em português e inglês, e faz sentido para quem não conhece o caso. Não justifica a leitura por outro manuscrito nem afirma sobre o pergaminho o que só um exame direto provaria. A palavra de Leningrado entra sozinha no fim. Ponto resolvido perde a nota.
- [ ] O revisor recebe um PDF com **todas** as notas: foto, leitura, texto da nota e Leningrado. As fotos não entram no repositório.
- [ ] Ele aprova ou muda cada nota. As mudanças são aplicadas e o PDF é refeito.

## 3. Preparação da edição revista

- [ ] Refazer os textos do livro e `python3 aleppo.py notas LIVRO > livros/LIVRO.md`.
- [ ] Ler no texto final cada versículo mudado, e conferir marcas [?], lacunas e notas.
- [ ] `python3 leitor/medidas.py LIVRO` de novo.
- [ ] **Conferência gramatical.** `python3 aleppo.py diferencas LIVRO` lista as palavras com letra ou vogal diferente de Leningrado, com nota ou sem ela. As que não existem, ou têm sinal impossível na gramática, voltam à foto e ao revisor. Se a foto permite a leitura possível, ela fica no texto, e a nota diz o que o sinal "pode parecer", como o transcrevemos ("transcrevemos como X") e, quando necessário, o motivo, tirado da foto ou da gramática, nunca "pelo sentido". Letra cortada por um traço não se transcreve; vai para a nota. Sinal que não se vê não se completa.
- [ ] Listar as diferenças em que o texto é igual a Leningrado e difere do near-Aleppo (`leitor/medidas.py` só as conta): se seguem um padrão, é sinal de que o programa puxou o texto para Leningrado. Vão à foto, numa página de reexame; a decisão nunca vem do near-Aleppo.
- [ ] As notas dos outros livros já revistos não mudaram; se mudaram, saber por quê.
- [ ] `python3 aleppo.py situacao LIVRO` dá o nível esperado.
- [ ] A automação **verificar** passou na última versão. Nenhuma mudança em `.github/workflows` enquanto uma publicação está em curso.
- [ ] O proprietário publica (`publicar-texto`): 1 para a primeira edição daquele nível, ou o número seguinte.

## 4. Depois de publicar

- [ ] A edição aparece em Releases com o nível, a precisão, os avisos, a citação e os arquivos certos.
- [ ] A issue de primeira revisão se fechou (edição revista) ou existe com dados atuais (edição automática).
- [ ] A página de segunda revisão foi atualizada e abre com as fotos.
- [ ] Existe a issue "Segunda revisão", com o número de pontos e o trecho. O `publicar-texto` a abre na primeira edição revista por uma pessoa, qualquer que seja o número dela.
- [ ] Resultado de segundo revisor: o robô confere, o proprietário aceita com `/aceitar CONTA`. Discordância não muda o texto nem baixa o nível; se dois concordam contra o primeiro, abre-se um "Reexame".
- [ ] Defeito achado depois de publicar: corrigir a causa, procurar o mesmo defeito **em todos os livros**, criar uma trava que o impeça de voltar e publicar a edição seguinte.
