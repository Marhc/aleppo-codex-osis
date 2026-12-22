# Método

Objetivo: transcrever as consoantes que o Códice de Alepo traz, de modo que qualquer pessoa, a partir de um clone deste repositório, possa refazer o resultado e contestar cada letra.

## O que significa "reproduzível" aqui

| Etapa | Garantia |
|---|---|
| Imagens → leituras | **Auditável.** Modelos de IA variam e saem do ar, e pessoas divergem. Por isso, a leitura bruta é gravada com autor, versão, data, instrução e hash da imagem, e nunca é editada. Qualquer um pode acrescentar outra leitura e comparar. |
| Leituras → divergências → OSIS | **Idêntica byte a byte.** `python3 aleppo.py verificar` refaz tudo, e a CI recusa qualquer diferença. |
| Decisões | **Rastreável.** Cada divergência tem identificador, leituras, controle, dois revisores e justificativa. |

## Princípios

1. **O manuscrito decide.** O controle serve para achar suspeitas, nunca para corrigir.
2. **Nada se preenche.** Trecho perdido fica como lacuna, mesmo que o texto seja conhecido.
3. **Toda dúvida aparece** no arquivo final.
4. **O erro é medido, não presumido.**
5. **As imagens não são distribuídas.** O repositório guarda endereço e hash.

## Procedimento

### 1. Registrar a coluna
Uma linha em `colunas.csv` por coluna de texto: endereço da imagem, hash, dimensões, região e os versículos inicial e final. Se um versículo é cortado pela coluna, marque `parcial_inicio` ou `parcial_fim` com 1. Só então a sobra do controle nas pontas é ignorada; confira na imagem que o corte é real, porque uma omissão do escriba nesse ponto passaria despercebida. Quem marca o intervalo não deve ser o leitor.

### 2. Duas leituras independentes
`leituras/COLUNA/A.txt` e `B.txt`, segundo `prompts/leitura.md`, com os metadados em `A.json` e `B.json`.

- As leituras não podem vir do mesmo modelo nem da mesma pessoa, e nenhuma vê a outra.
- Recomenda-se que uma delas venha de um modelo aberto de pesos fixos, que qualquer pessoa pode executar. Sugestão: Kraken com o modelo BiblIA (DOI 10.5281/zenodo.5468286, CC BY-SA 4.0). Registre o hash do modelo.
- Dois modelos de linguagem conhecem o mesmo texto bíblico e podem errar juntos. Por isso as etapas 4 e 5 são obrigatórias.

### 3. Comparar
`python3 aleppo.py comparar` alinha A com B e A com o controle, letra a letra, e grava `divergencias/COLUNA.csv`:

- `leitura`: A e B discordam.
- `variante?`: A e B concordam contra o controle. São as candidatas a variante real.
- `duvida`: A marcou a letra como incerta.
- `lacuna`: perda registrada; não pede decisão.

O controle é a transcrição do Códice de Leningrado (OSHB/WLC), fixada por commit e SHA-256 em `controle.lock.json`. Dela se usa o ketiv. Os espaços não entram na comparação, porque o escriba nem sempre separa bem as palavras.

### 4. Decidir
Para cada divergência, dois revisores humanos olham a imagem, sem ver a decisão um do outro, e registram em `decisoes/COLUNA.csv`:

`id,decisao,revisor1,revisor2,nota`

- `decisao`: as letras corretas para o trecho; `∅` se não há letra; `?` depois da letra se a dúvida persiste.
- Se não houver acordo, um terceiro decide, e a nota registra o desacordo.
- Correções de segunda mão no manuscrito vão na nota.

Sem decisão, `montar` não gera o OSIS.

### 5. Medir o erro
A concordância entre leitores e controle esconde erros comuns a todos. Dois testes os expõem:

**a) Releitura por amostra.** Sorteie colunas com semente publicada antes. Uma pessoa que não participou confere todas as letras da saída contra a imagem. Informe erros, letras conferidas e limite superior de 95%.

**b) Teste cego.** `aleppo.py cego` altera a imagem em pontos sorteados: apaga letras, encurta letras estreitas (vav vira yod) e faz retoques neutros, para que o borrão não denuncie a alteração. Publique `compromisso.txt` antes da leitura e o gabarito depois. O leitor anota em CSV as coordenadas `x,y` do que não corresponde ao texto esperado, e `aleppo.py medir` calcula a detecção.

O teste cego mede se o leitor olha a imagem ou recita. Uma detecção baixa invalida as leituras daquele leitor.

**Estado do gerador: preliminar.** Em inspeção visual de 8 alterações, ele encurtou também um mem final e um nun final, não só vav, e as letras apagadas deixaram borrão visível, ao contrário dos retoques neutros. Por enquanto, detecção alta não prova boa leitura; só detecção baixa é conclusiva. Antes do piloto, convém escolher os vav à mão e trocar letras por cópias de letras do próprio escriba.

### 6. Montar e publicar
`python3 aleppo.py montar` gera o OSIS, com `<milestone type="line"/>`, `<seg type="x-duvidosa">` e `<seg type="x-lacuna">`. Publique uma versão numerada somente depois de `verificar`.

## Critérios de aceitação propostos

São uma proposta deste projeto, não um padrão estabelecido.

- 100% das divergências decididas por dois revisores humanos.
- Releitura de ao menos 30.000 letras sorteadas, incluindo colunas danificadas, com no máximo 1 erro. Isso dá limite superior de 95% de cerca de 0,016%.
- Teste cego com ao menos 60 alterações reais por leitor e nenhuma perdida: limite superior de cerca de 5%.
- Resultados publicados mesmo quando reprovam.

## Limites conhecidos

- Se A, B e o controle errarem na mesma letra, só a etapa 5 pode revelar.
- A divisão em versículos vem do controle.
- O qere, as vogais, os acentos e a Massorá ficam fora.
- Só se transcreve o que se conserva. Fotografias antigas de folhas perdidas devem ser registradas como fonte distinta.

## Direitos

O texto do códice é de domínio público. Sobre as fotografias há indicações contraditórias, e o Instituto Ben-Zvi reivindica direitos. Não inclua imagens nem recortes no repositório, credite Ardon Bar-Hama e o Instituto e, para maior segurança, peça autorização. Isto não é parecer jurídico.

Não copie o texto do MAM para as leituras ou decisões: ele é CC BY-SA e, além disso, deixaria de haver leitura independente.
