# Gerador de treinos: plano

> Situação: **decisões respondidas pelo usuário em 2026-12-24; construção iniciada**. O andamento fica em `CHECKLIST.md`, Fases 21 a 25.
> Onde o texto divergir da tabela [12.2](#122-decisões), vale a tabela.

---

## 1. Resumo

A pessoa toca em **Gerar treino**, escolhe as partes do corpo e o equipamento que tem, e o app monta o treino: exercícios em ordem, séries, repetições, descanso e tempo estimado. O resultado explica para que serve o treino e o que cada exercício trabalha. Dali ela começa na hora, troca o que não gostar, pede outro ou salva como ficha.

O treino sai de **regras fixas**, sem inteligência artificial. A mesma escolha com o mesmo sorteio dá sempre o mesmo treino, o que permite testar e corrigir. O cálculo roda no aparelho e funciona sem internet.

**O catálogo já sustenta a ideia, mas não está pronto.** Dos `887` exercícios, cerca de `501` servem para gerar treinos. Falta registrar o tipo de movimento, separar os exercícios parecidos e corrigir níveis: hoje, por exemplo, a barra fixa aparece como exercício de iniciante. Por isso a primeira fase é de dados, não de tela.

| Dentro da primeira versão | Fora da primeira versão |
|---|---|
| Escolher uma ou mais partes do corpo, ou um atalho como corpo inteiro | Programa de várias semanas ou divisão automática por dia |
| Filtrar por tipo de equipamento, com combinações | Sugestão de carga em quilos para exercício nunca feito |
| Ajustar objetivo, experiência e tempo | Treino de reabilitação, gestação ou condição de saúde |
| Explicação do treino e de cada exercício | Sessões só de cardio ou só de alongamento |
| Trocar exercício, gerar outro, começar agora, salvar como ficha | Séries combinadas sem descanso entre dois exercícios |
| Funcionar sem internet depois do primeiro uso | Exercícios criados pela própria pessoa entrando no sorteio |
| | Promessa de calorias ou de resultado |

Dentro do módulo de treino (`W01`–`W32` em `docs/FITNESS-PLAN.md`), as funções novas seriam: `W33` gerar treino, `W34` explicar o treino, `W35` trocar e gerar outro, `W36` lembrar as escolhas e usar o histórico.

---

## 2. Partes do corpo

### 2.1 O que a pessoa vê

Os nomes seguem os que o app já usa em `MUSCLE_LABELS` (`frontend/src/lib/db/workoutSeedFallback.ts`), com uma exceção: `Core / Abdômen` aparece aqui só como `Abdômen`.

| Nome na tela | Grupo no catálogo | Para que serve (texto da tela) | No catálogo | Aproveitáveis |
|---|---|---|---:|---:|
| Peito | `chest` | Empurrar: uma porta, um carrinho, o próprio corpo do chão. | 79 | 62 |
| Costas | `back` | Puxar e carregar. Ajuda a sustentar a postura. | 92 | 67 |
| Ombros | `shoulders` | Levantar e alcançar coisas acima da cabeça. | 126 | 83 |
| Bíceps | `biceps` | Dobrar o braço e trazer peso para perto. | 50 | 50 |
| Tríceps | `triceps` | Esticar o braço. Ajuda em tudo que é empurrar. | 69 | 58 |
| Antebraços | `forearms` | Segurar firme: sacola, barra, ferramenta. | 21 | 18 |
| Abdômen | `core` | Manter o tronco firme quando você se move ou carrega peso. | 88 | 67 |
| Quadríceps | `quads` | Frente da coxa. Levantar da cadeira e subir escada. | 125 | 44 |
| Posterior de coxa | `hamstrings` | Parte de trás da coxa. Abaixar para pegar algo e correr. | 60 | 21 |
| Glúteos | `glutes` | Quadril. Impulso para subir, caminhar e correr. | 19 | 17 |
| Panturrilha | `calves` | Impulso do pé em cada passo e estabilidade do tornozelo. | 15 | 14 |

`Cardio` (`26`) e `Mobilidade` (`117`) ficam fora das opções. O aquecimento entra como orientação escrita, não como exercício sorteado.

A coluna "aproveitáveis" é uma **estimativa** feita com filtro por palavras. Ela retira nível avançado, saltos, arremessos, levantamentos olímpicos, barra atrás do pescoço e exercícios que dependem de parceiro ou de aparelho raro. A lista final sai da curadoria da Fase 21.

### 2.2 Atalhos

| Atalho | O que marca |
|---|---|
| Corpo inteiro | Receita própria (seção 5.4): pernas, empurrar, puxar e tronco |
| Parte de cima | Peito, costas, ombros, bíceps e tríceps |
| Pernas e glúteos | Quadríceps, posterior de coxa, glúteos e panturrilha |

O atalho só preenche a escolha: a pessoa ainda pode marcar ou desmarcar partes.

### 2.3 O que o catálogo mistura

`MUSCLE_MAP`, em `scripts/build_workout_catalog.py`, junta grupos diferentes da fonte original:

- **Costas** reúne dorsais (`42` na fonte), meio das costas (`34`), lombar (`26`) e trapézio (`15`). Sem separar, um treino de costas poderia sair com três encolhimentos de ombro.
- **Quadríceps** inclui a parte interna da coxa (`14`); **glúteos** inclui a lateral do quadril (`8`).
- **Ombros** inclui exercícios de pescoço (`8`), que devem ficar fora do gerador.

A tela continua com 11 partes. O gerador passa a usar um campo interno, `body_region` (seção 7), para distribuir bem dentro de cada uma.

---

## 3. Equipamento

### 3.1 Filtros

| Nome na tela | Valor no catálogo | No catálogo | Observação |
|---|---|---:|---|
| Peso do corpo | `bodyweight` | 188 | Hoje a biblioteca chama de `Sem equip.` |
| Halteres | `dumbbell` | 125 | `72` dos exercícios de força com halteres citam banco |
| Barra | `barbell` | 177 | Inclui a barra W |
| Máquinas | `machine` | 68 | Inclui `19` no Smith |
| Polia | `cable` | 81 | Também conhecida como cabo ou crossover |
| Kettlebell | `kettlebell` | 55 | Poucos exercícios simples |
| Elástico | `band` | 20 | Cobertura pequena |
| Outros acessórios | `other` | 173 | Bola, bola de peso, rolo, anilha, corda |

O valor `bench` é aceito pelo banco de dados, mas **nenhum exercício o usa**. O banco não vira filtro: vira um "também tenho".

### 3.2 Como as escolhas funcionam

1. **Vale qualquer uma das marcadas.** `Halteres` e `Máquinas` juntos trazem exercícios de um ou de outro.
2. **O filtro é uma promessa.** Só halteres traz só halteres. O app não coloca outro equipamento escondido.
3. **Peso do corpo não entra sozinho.** Se faltar exercício, o app oferece incluir (seção 5.8).
4. **"Também tenho"** aparece dentro do mesmo bloco, só quando faz diferença: `Banco`, `Barra fixa`, `Barras paralelas`. Sem marcar, o exercício que depende daquele apoio não aparece.
5. A escolha inicial vem de `Meus equipamentos` do Perfil (`available_equipment`), quando preenchido. Mudar no gerador **não** altera o Perfil.

O item 4 resolve um erro real. Dos `70` exercícios aproveitáveis de peso do corpo, `29` pedem algum objeto. Quem escolhe "só peso do corpo" em casa receberia barra fixa sem ter uma.

### 3.3 O que cada filtro consegue entregar

Quantidade de exercícios aproveitáveis para **iniciantes**, por parte do corpo:

| Filtro | Peito | Costas | Ombros | Bíceps | Tríceps | Anteb. | Abdômen | Quadr. | Post. | Glúteos | Pantur. |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Peso do corpo, sem apoio | 7 | 1 | **0** | **0** | **0** | **0** | 21 | 1 | **0** | 4 | **0** |
| Peso do corpo, com apoios | 11 | 3 | **0** | **0** | 2 | **0** | 29 | 2 | **0** | 6 | **0** |
| Halteres, sem banco | **0** | 4 | 11 | 6 | 4 | **0** | 2 | 3 | 1 | **0** | **0** |
| Halteres, com banco | 12 | 7 | 20 | 19 | 12 | 5 | 2 | 5 | 1 | **0** | 1 |
| Barra | 3 | 8 | 7 | 10 | 5 | 7 | 3 | 2 | **0** | **0** | 3 |
| Máquinas | 9 | 7 | 5 | 2 | 3 | **0** | 1 | 9 | 4 | 1 | 6 |
| Máquinas e polia | 15 | 19 | 17 | 7 | 13 | 2 | 15 | 11 | 4 | 2 | 6 |
| Kettlebell | 2 | **0** | 1 | **0** | 1 | **0** | **0** | **0** | **0** | **0** | **0** |
| Elástico | 2 | 1 | 6 | **0** | 1 | **0** | **0** | 3 | 2 | 3 | 1 |
| Halteres e máquinas | 21 | 14 | 25 | 21 | 15 | 5 | 3 | 14 | 5 | 1 | 7 |
| Halteres, corpo e elástico | 25 | 11 | 26 | 19 | 15 | 5 | 31 | 10 | 3 | 9 | 2 |
| Tudo, menos outros acessórios | 45 | 38 | 51 | 36 | 34 | 14 | 49 | 23 | 7 | 11 | 11 |

O que isso mostra:

- **Combinações funcionam bem.** Halteres com peso do corpo já têm ao menos um exercício em todas as 11 partes.
- **"Só halteres" com banco** atende 10 das 11 partes; falta glúteos.
- **"Só máquinas"** atende 10 das 11, mas glúteos e abdômen têm uma única opção.
- **"Só peso do corpo" é o ponto fraco:** em casa e sem apoio, seis partes ficam sem nenhum exercício para iniciantes.
- **Kettlebell sozinho** não monta treino para iniciantes. Para quem tem experiência cobre 6 das 11 partes, 3 delas com ao menos três opções.

As linhas "sem apoio" e "sem banco" foram contadas pela menção do objeto no texto. Alguns exercícios citam banco como opção, então o número real pode ser um pouco maior.

---

## 4. Telas

Todas dentro da aba **Treino**, sem aba nova. O gerador é mais uma tela interna de `workout.subScreen`, ao lado de `library` e `editor`. Antes de programar, as telas são desenhadas como prévia e aprovadas, como manda o `AGENTS.md`.

### 4.1 Entrada

Recomendação: uma linha **Gerar treino** no topo do bloco `Fichas prontas` de `WorkoutHubScreen.svelte`, no mesmo formato das linhas atuais.

> **Gerar treino**
> Escolha os músculos e o app monta para você

O bloco continua com um assunto só: treinos que o app já monta. O cartão `Treino de hoje`, com `Iniciar treino`, não muda. É uma alteração de fluxo e precisa de aprovação (**decisão 1**).

### 4.2 Tela 1: Gerar treino

Uma tela com três blocos. O terceiro nasce fechado.

| Bloco | Conteúdo |
|---|---|
| **O que você quer treinar?** | Atalhos, as 11 partes e o mapa do corpo acendendo as escolhidas. Ao marcar uma parte, a frase "para que serve" aparece abaixo, no mesmo bloco. |
| **Com o que você vai treinar?** | Os 8 tipos de equipamento. O "Também tenho" surge dentro do bloco quando for útil. |
| **Ajustes** | Fechado mostra o resumo: `Saúde e disposição · Iniciante · 45 minutos`. Aberto permite mudar os três. |

**Botão principal:** `Gerar treino`, fixo embaixo. Voltar fica no cabeçalho.

| Ajuste | Opções |
|---|---|
| Objetivo | `Saúde e disposição` · `Ganhar massa muscular` · `Ganhar força` |
| Experiência | `Iniciante`: estou começando ou voltando agora · `Intermediário`: treino com frequência há mais de 6 meses · `Avançado`: treino há mais de 2 anos e domino os movimentos |
| Tempo | `20`, `30`, `45` ou `60 minutos` |

Os cortes de 6 meses e 2 anos são **escolha nossa**, para a pessoa se reconhecer. Não são uma classificação oficial.

### 4.3 Tela 2: Seu treino

| Bloco | Conteúdo |
|---|---|
| **Resumo** | Título (`Peito e tríceps`), `6 exercícios · cerca de 45 minutos`, mapa do corpo e a frase do objetivo. |
| **Exercícios** | Lista em ordem. Cada linha: miniatura, nome, `Trabalha o peito`, `3 séries de 8 a 12 repetições`. Tocar abre o detalhe que já existe, com o passo a passo. A linha tem a ação `Trocar`. |
| **Antes de começar** | Fechado por padrão: aquecimento, como escolher o peso e quando parar. |

**Botão principal:** `Começar agora`. **Ação secundária, sem preenchimento:** `Salvar como ficha`. No cabeçalho, com texto: `Gerar outro`.

- **Começar agora** abre a tela de treino ativo que já existe. Ao terminar, o app já oferece `Salvar como ficha`.
- **Salvar como ficha** pede o nome, já preenchido, em um modal com o botão `Salvar ficha`.
- **Gerar outro** troca a lista inteira e mostra `Treino trocado` com `Desfazer`.

Exemplos da frase do objetivo:

> Este treino trabalha **peito e tríceps**, os músculos que você usa para empurrar. As séries e os descansos foram escolhidos para **ganhar massa muscular**.

> Este treino passa pelo **corpo inteiro**: pernas, empurrar, puxar e tronco. É uma boa escolha para quem treina de duas a três vezes por semana.

### 4.4 Trocar um exercício

Modal central `Trocar exercício` com até 5 opções da mesma parte, do mesmo tipo de movimento e dentro do equipamento marcado. Cada opção diz a diferença de forma simples: `Mesmo movimento, com o banco inclinado`. Tocar na opção já troca e fecha, com `Desfazer`. Não há botão principal: a escolha é a própria ação.

### 4.5 Estados

| Situação | O que aparece |
|---|---|
| Primeira vez | Nada marcado em músculos. Equipamento vem do Perfil, se houver. Ajustes já preenchidos. |
| Tocou em gerar sem escolher músculo | O foco vai para o bloco: `Escolha pelo menos uma parte do corpo.` |
| Tocou em gerar sem escolher equipamento | `Marque com o que você vai treinar. Se não tiver nada, escolha Peso do corpo.` |
| Preparando os exercícios pela primeira vez | Contorno da lista e `Preparando os exercícios…`. O cálculo em si é imediato, sem espera inventada. |
| Sem internet, já preparado | Funciona normal. Miniatura não baixada usa o mapa muscular, como hoje. |
| Sem internet, nunca preparado | `Para gerar o primeiro treino, conecte-se à internet. Depois disso, funciona sem conexão.` Botão `Tentar de novo`. |
| Falha no servidor | `Não foi possível carregar os exercícios agora.` Botão `Tentar de novo`. As escolhas ficam guardadas. |
| Faltou exercício para uma parte | Mostra o treino com o que deu e avisa no resumo (seção 5.8). |
| Nenhum exercício possível | `Não há exercícios de posterior de coxa só com kettlebell para iniciantes.` Botão `Incluir halteres`; ação secundária `Mudar escolhas`. |
| Já existe treino em andamento | Mantém a proteção atual (`resumeOngoingWorkout`): volta para o treino aberto e avisa. |

---

## 5. Regras do gerador

### 5.1 Entrada, saída e repetição

```text
gerar(catálogo, escolhas, histórico, idade, sorteio) → treino
```

- É uma função pura: não lê relógio, rede nem banco. Data de referência e histórico entram como dados.
- `sorteio` é um número inteiro. "Gerar outro" soma 1 e informa os exercícios já mostrados.
- Pontuações em números inteiros e desempate por `slug`, para dar o mesmo resultado em qualquer aparelho.
- A saída guarda a versão das regras e do catálogo, para reproduzir um caso relatado.

### 5.2 O que dizem as fontes e o que é escolha nossa

| Regra | Base | Tipo |
|---|---|---|
| Trabalhar os principais grupos ao menos 2 dias por semana | [Guia de Atividade Física para a População Brasileira](https://bvsms.saude.gov.br/bvs/publicacoes/guia_atividade_fisica_populacao_brasileira.pdf), [ACSM 2026](https://pubmed.ncbi.nlm.nih.gov/41843416/) | Consenso |
| Exercícios que usam várias articulações antes dos isolados | [ACSM 2009](https://pubmed.ncbi.nlm.nih.gov/19204579/). [Nunes 2021](https://pubmed.ncbi.nlm.nih.gov/32077380/): ajuda a força do que vem primeiro e não muda o ganho de massa | Consenso prático |
| De 8 a 12 repetições para quem começa | [ACSM 2009](https://pubmed.ncbi.nlm.nih.gov/19204579/) | Consenso |
| Massa muscular aceita faixa ampla de repetições | [Schoenfeld 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC7927075/) | Boa evidência; a faixa exata é nossa |
| Força pede carga alta, 2 a 3 séries, no início da sessão | [ACSM 2026](https://pubmed.ncbi.nlm.nih.gov/41843416/) | Boa evidência |
| Descanso acima de 60 s para massa, com pouco ganho extra acima de 90 s | [Singer 2024](https://pubmed.ncbi.nlm.nih.gov/39205815/) | Boa evidência, efeito pequeno |
| Descanso de 60 a 120 s basta para iniciantes; treinados se beneficiam de mais de 2 min para força | [Grgic 2018](https://pubmed.ncbi.nlm.nih.gov/28933024/) | Boa evidência |
| Mais séries por semana dão mais massa; referência de 10 por grupo | [Schoenfeld 2017](https://pubmed.ncbi.nlm.nih.gov/27433992/), [ACSM 2026](https://pubmed.ncbi.nlm.nih.gov/41843416/) | Boa evidência |
| Com pouco tempo: um exercício de pernas, um de puxar e um de empurrar | [Iversen 2021](https://pubmed.ncbi.nlm.nih.gov/34125411/) | Recomendação de revisão |
| Não é preciso ir até a falha; tipo de equipamento não muda o resultado de forma consistente | [ACSM 2026](https://pubmed.ncbi.nlm.nih.gov/41843416/) | Boa evidência |
| Limite por parte em uma sessão, pontuações, tempo por repetição, avisos de 48 horas | nenhuma fonte fixa um número | **Escolha nossa** |

### 5.3 Passo a passo

1. **Filtrar.** Ficam os exercícios liberados pela curadoria, da parte escolhida, com o equipamento marcado, com os apoios disponíveis e até a experiência informada.
2. **Montar as vagas.** Cada parte tem uma receita de movimentos em ordem de prioridade (5.4).
3. **Distribuir.** Uma vaga para cada parte escolhida; depois, rodadas de mais uma vaga por parte até o tempo acabar. Partes grandes primeiro: quadríceps, costas, peito, posterior, glúteos, ombros, tríceps, bíceps, abdômen, panturrilha, antebraços.
4. **Escolher o exercício de cada vaga** pela pontuação (5.5).
5. **Ordenar** (5.6), **definir séries e descansos** (5.7) e **somar o tempo**.
6. **Conferir** as regras obrigatórias da seção 10. Se alguma falhar, devolve erro tratado, nunca um treino incorreto.

### 5.4 Receitas por parte

| Parte | 1ª vaga | 2ª vaga | 3ª vaga | 4ª vaga |
|---|---|---|---|---|
| Peito | empurrar na horizontal | empurrar inclinado | abrir e fechar os braços | outro empurrar |
| Costas | puxar de cima | remar | outro remar ou puxar | lombar ou trapézio |
| Ombros | empurrar para cima | elevação lateral | parte de trás do ombro | elevação frontal |
| Bíceps | rosca com palma para cima | rosca neutra | rosca com braço apoiado | não há |
| Tríceps | esticar para baixo ou supino fechado | esticar acima da cabeça | coice ou testa | não há |
| Antebraços | flexão de punho | extensão de punho | segurar peso | não há |
| Abdômen | resistir ao movimento (prancha) | dobrar o tronco | girar ou inclinar | elevar as pernas |
| Quadríceps | agachar ou empurrar com as pernas | passada | esticar o joelho | parte interna da coxa |
| Posterior | dobrar o quadril (stiff) | dobrar o joelho | outro de quadril | não há |
| Glúteos | elevar o quadril | passada ou subida | abrir a perna para o lado | coice |
| Panturrilha | em pé | sentado | não há | não há |

**Corpo inteiro** usa esta ordem, cortando do fim conforme o tempo: agachar, empurrar na horizontal, remar, dobrar o quadril, empurrar para cima, puxar de cima, abdômen, panturrilha. A mesma receita vale quando a pessoa marca 7 partes ou mais. Nesse caso, partes marcadas que não couberem são avisadas.

**Limite por parte em uma sessão (escolha nossa):**

| Experiência | Exercícios | Séries |
|---|--:|--:|
| Iniciante | 3 | 9 |
| Intermediário | 4 | 12 |
| Avançado | 5 | 15 |

Quando a receita da parte acaba antes do limite, a vaga seguinte repete a primeira, com outra família de exercício. O limite evita encher o tempo com exercício repetido. Só peito, para iniciante, rende cerca de 25 minutos mesmo que a pessoa peça 45, e a tela explica: `Só peito cabe em cerca de 25 minutos. Se quiser usar o tempo todo, some tríceps ou ombros.`

### 5.5 Pontuação

| Critério | Pontos |
|---|--:|
| Nível igual à experiência informada | +20 |
| Tem demonstração própria em 3D | +15 |
| Exercício em destaque no catálogo (`popularity_score` acima de 100) | +15 |
| Favorito da pessoa | +12 |
| Já feito nos últimos 28 dias (o app já conhece a carga) | +8 |
| Equipamento diferente do exercício anterior, quando há mais de um marcado | +4 |
| Feito nos últimos 2 dias | −25 |
| Apareceu no treino gerado logo antes | −40 |

Entre os candidatos a até 15 pontos do melhor, no máximo 5, o sorteio escolhe um. Assim há variedade sem cair em um exercício ruim. Todos os pesos são **escolha nossa** e ficam em uma única tabela no código.

**Evitar repetidos:** nunca dois exercícios da mesma `variation_family`. Hoje existem, por exemplo, `Tríceps testa unilateral com pegada pronada` e `com pegada supinada`; os dois na mesma sessão seriam quase o mesmo exercício.

### 5.6 Ordem

1. Movimentos grandes de pernas, costas e peito.
2. Movimentos grandes de ombros e braços.
3. Isolados.
4. Antebraços, panturrilha e abdômen.

Dentro da mesma faixa, alterna as partes para dar descanso (peito, costas, peito). O abdômen fica no fim para não cansar o tronco antes de agachar. A pegada fica no fim para não atrapalhar as puxadas.

### 5.7 Séries, repetições e descanso

| Objetivo | Movimento grande | Isolado | Descanso (grande e isolado) |
|---|---|---|---|
| Saúde e disposição | 10 a 15 | 10 a 15 | 75 s e 60 s |
| Ganhar massa muscular | 8 a 12 | 10 a 15 | 90 s e 60 s |
| Ganhar força, com experiência | 4 a 6 | 8 a 12 | 150 s e 90 s |
| Ganhar força, iniciante ou menor de 18 anos | 8 a 12 | 10 a 15 | 120 s e 60 s |

- **Séries:** 3 por exercício; 2 quando o tempo é de 20 minutos.
- **Peso do corpo:** 8 a 15 repetições em qualquer objetivo. Com `Ganhar força`, a tela avisa que carga externa ajuda mais.
- **Por tempo** (prancha): 20 a 30 segundos para iniciante, 30 a 45 para os demais, descanso de 60 s.
- **Esforço:** `Termine cada série sentindo que ainda faria mais duas repetições.`
- **Carga:** o app repete a última usada, quando existe. Sem histórico: `Comece leve e aumente quando completar todas as repetições com facilidade.`

**Tempo estimado (escolha nossa):** 5 minutos de aquecimento, mais, por exercício: `séries × repetições máximas × 4 s`, os descansos entre séries e a troca de aparelho (90 s nos grandes, 60 s nos isolados). Exercício de um lado por vez conta o dobro de execução. O treino pode passar até 10% do tempo pedido e tem no máximo 8 exercícios. A tela arredonda de 5 em 5 minutos e diz `cerca de`.

| Tempo | Saúde | Massa | Força (com experiência) |
|---|--:|--:|--:|
| 20 minutos | 3 exercícios | 3 | 3 |
| 30 minutos | 4 | 4 | 3 |
| 45 minutos | 6 | 6 | 6 |
| 60 minutos | 8 | 8 | 8 |

São os tetos quando há partes suficientes, com metade dos exercícios grandes e metade isolados.

### 5.8 Quando faltam exercícios

O app **nunca** sai do filtro nem do nível por conta própria. A ordem é:

1. Tentar a próxima vaga da receita da mesma parte.
2. Aceitar outra família do mesmo movimento.
3. Entregar menos exercícios para aquela parte.
4. Avisar e oferecer o equipamento que mais resolve, calculado na hora.

> Só com halteres não há exercício de glúteos para iniciantes. `Incluir peso do corpo`

Se a escolha tem mais partes do que cabe no tempo, as grandes entram primeiro e a tela informa: `Em 20 minutos não coube panturrilha nem antebraços.`

### 5.9 Uso do histórico

O gerador lê os últimos 28 dias de treinos concluídos guardados no aparelho.

- **Treinou a mesma parte há menos de 48 horas:** aviso curto, sem bloquear: `Você treinou peito ontem. Pode valer dar mais um dia de descanso.`
- **Equilíbrio da semana:** a contagem de séries por parte já existe em `get_analytics`. Na Fase 25, a tela 1 pode dizer: `Nesta semana você ainda não treinou costas.` É sugestão, nunca marca sozinha.
- Sem histórico, tudo funciona com os valores padrão.

### 5.10 Exemplo

Montado à mão com exercícios reais do catálogo, para ilustrar. Escolhas: peito e tríceps, halteres com banco, iniciante, massa, 45 minutos.

| Ordem | Exercício | Séries | Descanso |
|--:|---|---|--:|
| 1 | Supino reto com halteres | 3 séries de 8 a 12 | 90 s |
| 2 | Supino inclinado com halteres | 3 séries de 8 a 12 | 90 s |
| 3 | Supino fechado com um halter atravessado no banco | 3 séries de 8 a 12 | 90 s |
| 4 | Crucifixo reto com halteres | 3 séries de 10 a 15 | 60 s |
| 5 | Tríceps francês com halter | 3 séries de 10 a 15 | 60 s |
| 6 | Tríceps coice com halter | 3 séries de 10 a 15 | 60 s |

A conta dá 44 minutos. A tela mostraria `cerca de 45 minutos`.

---

## 6. Segurança

### 6.1 O que o gerador não escolhe

Cada exercício recebe um dos três estados: `eligible` (liberado), `experienced_only` (só intermediário e avançado) ou `excluded` (fora do gerador, mas ainda na biblioteca).

| Grupo | Estado | Motivo |
|---|---|---|
| Barra atrás do pescoço (desenvolvimento e puxada) e supino descendo no pescoço | `excluded` | Prudência. [Kolber 2013](https://pubmed.ncbi.nlm.nih.gov/22836608/) encontrou associação com sinais de instabilidade no ombro, sem provar causa. Um [estudo de 2025](https://pubmed.ncbi.nlm.nih.gov/42713087/) considera a versão atrás adequada. Ele mediu ativação muscular, não lesões. A versão pela frente trabalha praticamente os mesmos músculos. |
| Levantamentos olímpicos, saltos, arremessos | `excluded` | Exigem técnica ensinada ao vivo |
| Exercícios de pescoço | `excluded` | Risco sem ganho para o público geral |
| Com parceiro, correntes, trenó | `excluded` | Dependem do que a maioria não tem |
| Barra fixa, paralelas, agachamento e supino com barra livre, stiff com barra | `experienced_only` | Exigem força ou técnica de base |

Não há exercício "proibido" por consenso científico. Essa lista é **escolha nossa** e precisa de revisão por profissional de Educação Física antes da publicação.

### 6.2 Avisos

Em `Antes de começar`, na tela 2, e uma vez antes do primeiro treino gerado:

> **Antes de começar**
> Aqueça por 5 minutos e faça a primeira série com pouco peso.
> Pare se sentir dor, tontura, enjoo ou falta de ar fora do normal, e procure um profissional de saúde.
> Se você tem alguma condição de saúde, está grávida ou voltando de uma lesão, converse com um profissional antes.
> Este treino é uma sugestão geral e não substitui a orientação de um profissional de Educação Física.

O conselho de parar segue o [Guia do Ministério da Saúde](https://bvsms.saude.gov.br/bvs/publicacoes/guia_atividade_fisica_populacao_brasileira.pdf). O texto é nosso: o questionário PAR-Q+ tem direitos autorais e não deve ser copiado.

### 6.3 Cuidados no comportamento

- O padrão é sempre `Iniciante`.
- O app aceita pessoas a partir de 14 anos. Menores de 18 não recebem séries de 4 a 6 repetições (escolha nossa).
- O gerador não pergunta nem guarda condição de saúde. É dado sensível e o app não saberia adaptar o treino com segurança.
- Nada de promessa de emagrecimento, prazo ou calorias. Os valores de gasto do catálogo chegam a `5,8`, enquanto o [Compêndio 2024](https://pacompendium.com/conditioning-exercise) traz `3,5` para musculação comum e `6,0` só para esforço vigoroso. Podem estar altos.

---

## 7. Dados

### 7.1 O que foi medido

Fonte: `backend/data/workout_exercises_br.json` em 2026-12-24.

| Grupo | Corpo | Halteres | Barra | Máquina | Polia | Kettlebell | Elástico | Outros | Total |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Peito | 16 | 15 | 10 | 9 | 9 | 5 | 2 | 13 | 79 |
| Costas | 9 | 8 | 21 | 8 | 18 | 5 | 1 | 22 | 92 |
| Quadríceps | 18 | 8 | 46 | 15 | 2 | 3 | 3 | 30 | 125 |
| Posterior | 7 | 3 | 23 | 7 | **0** | 10 | 2 | 8 | 60 |
| Glúteos | 6 | 1 | 4 | 1 | 2 | **0** | 3 | 2 | 19 |
| Ombros | 4 | 38 | 22 | 5 | 13 | 24 | 6 | 14 | 126 |
| Bíceps | **0** | 24 | 14 | 2 | 9 | **0** | **0** | 1 | 50 |
| Tríceps | 8 | 17 | 20 | 3 | 12 | 1 | 2 | 6 | 69 |
| Antebraços | **0** | 6 | 7 | **0** | 2 | 1 | **0** | 5 | 21 |
| Abdômen | 40 | 2 | 7 | 2 | 14 | 6 | **0** | 17 | 88 |
| Panturrilha | **0** | 3 | 3 | 6 | **0** | **0** | 1 | 2 | 15 |

Por nível (iniciante, intermediário, avançado):

| Grupo | Inic. | Interm. | Avanç. | | Grupo | Inic. | Interm. | Avanç. |
|---|--:|--:|--:|---|---|--:|--:|--:|
| Peito | 58 | 20 | 1 | | Bíceps | 37 | 13 | 0 |
| Costas | 50 | 35 | 7 | | Tríceps | 42 | 26 | 1 |
| Quadríceps | 57 | 51 | 17 | | Antebraços | 16 | 5 | 0 |
| Posterior | 21 | 33 | 6 | | Abdômen | 66 | 17 | 5 |
| Glúteos | 12 | 6 | 1 | | Panturrilha | 12 | 3 | 0 |
| Ombros | 67 | 52 | 7 | | | | | |

Total do catálogo por nível: `530` iniciante, `299` intermediário, `58` avançado.

**Combinações vazias**, considerando 11 grupos e 7 equipamentos (sem "outros"):

| Recorte | Vazias | Fracas (1 ou 2) |
|---|--:|--:|
| Grupo e equipamento, catálogo inteiro | 12 de 77 | |
| Grupo, equipamento e nível, catálogo inteiro | 116 de 231 | |
| Aproveitáveis para iniciantes | 22 de 77 | 20 |
| Aproveitáveis para intermediário e avançado | 15 de 77 | 19 |

### 7.2 Dados errados ou ausentes

| Problema | Tamanho | Exemplos |
|---|---|---|
| Nível fácil demais | ao menos 13 casos vistos | `pullups`, `chin-up`, `parallel-bar-dip`, `barbell-squat`, `jm-press`, `clean-deadlift`, `box-jump-multiple-response` como iniciante |
| Nível difícil demais | ao menos 2 | `barbell-squat-to-a-bench` avançado, `dumbbell-shoulder-press` intermediário |
| Apoio não informado | 177 dos 620 de força citam banco | Halteres `72`, barra `48`, peso do corpo `16` |
| Equipamento trocado | ao menos 3 | Flexão no Smith (`incline-push-up-medium`) como peso do corpo; `smith-incline-shoulder-raise` como barra; `donkey-calf-raises` como outros |
| Grupo discutível | ao menos 3 | `overhead-slam` em costas; `leg-lift` (flexão de joelho) em glúteos; remada alta em costas |
| Músculos auxiliares vazios | 284 de 887 | 32 são movimentos grandes, como a remada invertida |
| Grande ou isolado não registrado | 887 | A fonte tem o dado, mas o script o descarta |
| Classificação errada na própria fonte | a revisar | `Crucifixo inclinado com halteres` vem como movimento grande; é isolado |
| Sem imagem animada | 12 | Usam o mapa muscular |

Só `88` exercícios têm demonstração própria em 3D, e `78` deles estão entre os aproveitáveis. A tarefa `T-2006` está ampliando esse número.

### 7.3 Falha que precisa vir antes

Em `backend/src/seed.rs`, a atualização do catálogo (`ON CONFLICT (slug) DO UPDATE`) **não inclui `level`, `met_value` nem `popularity_score`**. Corrigir o nível no JSON não muda nada em um banco já populado, inclusive o de produção.

### 7.4 Campos novos

| Campo em `workout_exercises` | Valores | Preenchimento |
|---|---|---|
| `mechanic` | `compound`, `isolation` | Fonte original (537 e 350), com revisão |
| `movement_pattern` | cerca de 25 valores, das receitas da seção 5.4 | Sugestão por script, revisão humana |
| `body_region` | `lats`, `mid_back`, `lower_back`, `traps`, `adductors`, `abductors`, `front_delt`, `side_delt`, `rear_delt`… | Fonte original; ombros à mão |
| `variation_family` | texto curto, como `supino-reto` | À mão |
| `requirements` | lista: `bench`, `pullup_bar`, `dip_bars`, `box`, `smith`, `partner`… | Script pelo texto, com revisão |
| `is_unilateral` | sim ou não | Script pelo nome, com revisão |
| `generator_status` | `pending`, `eligible`, `experienced_only`, `excluded` | À mão; o padrão é `pending` e não entra em treino |

| Campo em `user_workout_prefs` | Valores |
|---|---|
| `training_level` | `beginner`, `intermediate`, `advanced` ou vazio |
| `training_goal` | `health`, `muscle`, `strength` ou vazio |
| `training_minutes` | 20, 30, 45, 60 ou vazio |
| `available_accessories` | lista: `bench`, `pullup_bar`, `dip_bars` |

### 7.5 Migração e preenchimento

1. `backend/migrations/0007_workout_generator.sql` só acrescenta colunas (vazias ou com valor padrão) e regras de valores permitidos. Nada é apagado nem renomeado; a versão anterior do servidor continua funcionando.
2. A curadoria fica em **arquivo separado**, `backend/data/workout_generator_br.json`, com a chave `slug`. O JSON principal está sendo atualizado pela esteira de animações (`T-2006`), e dois trabalhos no mesmo arquivo de 920 KB dariam conflito.
3. O seed lê os dois arquivos e atualiza só as linhas que mudaram.
4. Correções de `level`, `equipment` e `muscle_group` entram na curadoria já existente (`scripts/workout_curation/`) e regeneram o JSON principal, combinado com a esteira.
5. Um validador novo, `scripts/validate_workout_generator.py`, recusa `slug` inexistente, valor fora da lista, item liberado sem movimento ou família e filtro principal sem cobertura.

Volume: `620` exercícios de força para classificar, em lotes por grupo muscular. O script preenche a sugestão e a pessoa revisora confirma.

### 7.6 Exercícios que faltam

Para melhorar "só peso do corpo", as lacunas são ombros, bíceps, tríceps, antebraços, posterior e panturrilha. Candidatos simples: panturrilha em pé no chão, panturrilha em um degrau, ponte de glúteos com os pés afastados (posterior), flexão com o quadril elevado (ombros) e flexão fechada no chão (tríceps). Bíceps sem nenhum equipamento não tem boa opção: o app deve dizer isso. Cada exercício novo precisa de texto revisado e demonstração (**decisão 8**).

---

## 8. API e backend

### 8.1 Onde o cálculo roda

| Opção | A favor | Contra |
|---|---|---|
| **No aparelho (recomendada)** | Funciona sem internet, resposta imediata, uma única implementação | Regra nova exige atualizar o app |
| No servidor | Regra muda sem atualizar o app | Não funciona sem internet, contra o princípio do projeto |
| Nos dois | Cobre tudo | Duas cópias das mesmas regras, em Rust e TypeScript, que podem divergir |

O servidor entrega o catálogo, confere e guarda. Ele não gera.

### 8.2 Rotas

**Nova: `GET /api/v1/workouts/generator/catalog`**, autenticada como as demais de `/workouts`.

```json
{
  "version": "sha256 curto do conteúdo",
  "items": [{
    "id": "uuid", "slug": "dumbbell-bench-press", "namePt": "Supino reto com halteres",
    "muscleGroup": "chest", "secondaryMuscles": ["triceps", "shoulders"],
    "equipment": "dumbbell", "level": "beginner", "trackingMode": "weight_reps",
    "mechanic": "compound", "movementPattern": "horizontal_push",
    "bodyRegion": "mid_chest", "variationFamily": "supino-reto",
    "requirements": ["bench"], "isUnilateral": false,
    "generatorStatus": "eligible", "popularityScore": 190,
    "mediaUrl": "…", "posterUrl": "…",
    "instructionsPt": ["…"], "commonMistakesPt": ["…"]
  }]
}
```

- Só exercícios oficiais `eligible` e `experienced_only`. Nenhum dado pessoal na resposta.
- `ETag` com a versão; `304` quando nada mudou.
- Medido: `501` itens **com o passo a passo** dão cerca de `480 KB`, ou **`84 KB` comprimidos**. Baixa uma vez e as instruções também ficam disponíveis sem internet. O `frontend/Caddyfile.prod` já comprime as respostas de `/api/*`.

**Alteradas:**

| Rota | Mudança |
|---|---|
| `PATCH /api/v1/workouts/prefs` | Aceita os quatro campos novos, todos opcionais. Um aplicativo antigo continua funcionando. |
| `POST` e `PATCH /api/v1/workouts/routines` | Passa a recusar repetição mínima maior que a máxima. |
| `GET /api/v1/workouts/exercises/{id}` | Alternativas ordenadas por mesmo movimento, equipamento disponível e nível, em vez de só grupo e popularidade. |

**Sem mudança:** iniciar e concluir treino usam o fluxo atual.

### 8.3 Validação e idempotência

- **Gerar** não grava nada; não precisa de chave de idempotência.
- **Salvar** usa o que existe: `Idempotency-Key` em `create_routine` e a fila `workout_routine.upsert`, com identificador criado no aparelho.
- O servidor não confia no aparelho: `upsert_routine_core` já limita a 30 exercícios e ajusta os valores.
- Valores desconhecidos em `training_level` ou `training_goal` devolvem erro de validação com o campo e uma mensagem em português.
- **Atenção na recusa de mínima maior que máxima:** fichas já salvas ou paradas na fila com esse erro ficariam presas. Na fila (`sync.rs`), o servidor deve trocar os dois valores de lugar em vez de recusar.
- Código sem `unwrap`, `expect`, `panic` ou `unsafe`; erros por `AppError`. A lógica nova vai para `backend/src/modules/workout_generator.rs`, porque `workouts.rs` já tem 2.869 linhas.
- A exportação de dados pessoais em `auth.rs` hoje não inclui as preferências de treino. Os campos novos precisam entrar nela.

---

## 9. Frontend

### 9.1 Reaproveitar

| Peça | Uso |
|---|---|
| `MuscleMapSvg.svelte` | Mapa das partes escolhidas e do resumo |
| `ExerciseMediaPlayer.svelte` | Miniaturas |
| `ExerciseDetailModal.svelte` | Passo a passo ao tocar no exercício |
| `GlassModalSheet.svelte` | Trocar exercício, nome da ficha, primeiro aviso |
| `SegmentedControl.svelte` | Objetivo, experiência e tempo |
| `UndoToast.svelte` | Desfazer troca e "gerar outro" |
| `saveRoutine`, `buildInitialSets`, `precacheRoutineMedia` em `workoutState.svelte.ts` | Salvar, iniciar e baixar imagens |
| Botões de filtro de `ExerciseLibraryScreen.svelte` | Mesmo visual e mesmo `aria-pressed` |

Os ícones necessários já existem em `frontend/src/lib/icons/paths.ts`: `barbell-duotone`, `arrows-clockwise-duotone`, `arrows-left-right-duotone`, `timer-duotone`, `play-fill`, `arrow-left-bold`. Nenhum ícone, cor ou estilo novo.

### 9.2 Criar

| Arquivo | Papel |
|---|---|
| `frontend/src/lib/workout-generator/rules.ts` | Receitas, pontos, séries e textos, só dados |
| `frontend/src/lib/workout-generator/generate.ts` | A função pura |
| `frontend/src/lib/workout-generator/catalog.ts` | Baixar, versionar e ler do aparelho |
| `frontend/src/lib/screens/WorkoutGeneratorScreen.svelte` | Telas 1 e 2 |
| `frontend/src/lib/screens/SwapExerciseSheet.svelte` | Trocar exercício |

Em `idb.ts`, `DB_VERSION` passa de 3 para 4 com uma área nova, `workout_generator`, para o catálogo e as últimas escolhas. Em `workoutState.svelte.ts`, `subScreen` ganha `generator` e uma função `startGenerated`, que respeita `resumeOngoingWorkout`.

### 9.3 Correções necessárias no que já existe

1. `buildInitialSets` usa sempre 45 segundos em exercícios por tempo e ignora a meta. A prancha de 20 a 30 segundos começaria com 45.
2. `RoutineEditorScreen.svelte` só edita a repetição mínima, que pode ficar maior que a máxima.
3. A biblioteca não tem filtro para `Antebraços` nem para outros acessórios, embora existam exercícios.

### 9.4 Tamanho

O JavaScript inicial está em **`64.130` bytes comprimidos, com limite de 65 KB**: sobram cerca de `870` bytes. Nada do gerador pode entrar no arquivo inicial.

- Tela, regras e catálogo carregam só ao abrir o gerador.
- `workoutState.svelte.ts` já fica em arquivo separado (`20,7 KB`) e deve receber só o mínimo.
- Meta para o arquivo do gerador: até `15 KB` comprimidos. Conferir o inicial em cada entrega.

### 9.5 Acessibilidade (WCAG 2.2 AA)

- Partes do corpo são botões com `aria-pressed`, em grupo com nome. O mapa é complemento: nunca é o único meio de escolher.
- Área de toque de 44 px, contraste conferido nos dois temas, escolha indicada também por marca visível e não só por cor.
- Depois de gerar, o foco vai para o título `Seu treino` e o leitor de tela ouve `Treino pronto: 6 exercícios, cerca de 45 minutos`.
- `Trocar` tem nome completo: `Trocar Supino reto com halteres`. Ao fechar o modal, o foco volta para a mesma linha.
- Erro de escolha ligado ao bloco e anunciado.
- Funciona com letra ampliada a 200% e respeita a opção de reduzir movimento. A pendência `ISS-026`, sobre pausar miniaturas, também vale para a lista gerada.

---

## 10. Testes e critérios de aceite

### 10.1 Regras do gerador

O frontend não tem executor de testes unitários. O Node 24 roda testes e lê TypeScript simples sem dependência nova: `node --test`. Para isso, `rules.ts` e `generate.ts` não podem importar Svelte nem usar recursos que exijam transformação, e a importação entre eles precisa da extensão `.ts`.

**Regras que valem para todo treino gerado:**

1. Só equipamento marcado e só apoios disponíveis.
2. Nenhum exercício `excluded` ou `pending`; nenhum `experienced_only` para iniciante.
3. Nenhum exercício ou família repetida.
4. Movimento grande antes do isolado, dentro da mesma parte.
5. Séries e exercícios dentro do limite por parte.
6. Tempo estimado até 10% acima do pedido e no máximo 8 exercícios.
7. Toda parte escolhida aparece no treino **ou** no aviso do que faltou.
8. Mesma entrada e mesmo sorteio dão resultado idêntico.
9. "Gerar outro" muda ao menos metade dos exercícios quando há opções suficientes.
10. Repetição mínima nunca maior que a máxima.

**Cobertura:** 70 escolhas de partes (uma, duas e atalhos) × 37 filtros × 3 níveis × 3 objetivos × 4 tempos = `93.240` treinos conferidos com as regras acima. Além disso, cerca de 20 casos fixos salvos em arquivo, revisados por uma pessoa.

### 10.2 Demais camadas

| Camada | O que conferir |
|---|---|
| Dados | Validador sem erro; todo `slug` existe; níveis corrigidos chegam a um banco já populado |
| Backend | `clippy -D warnings`; testes do catálogo (`200`, `304`, `401`), das preferências, da ficha com mínima e máxima invertidas e da fila repetida sem duplicar |
| Tela | `svelte-check` com 0 erros; Playwright em 390 e 360 px: gerar, trocar, desfazer, gerar outro, começar, salvar, tudo de novo sem internet |
| Acessibilidade | axe com 0 violações nas duas telas e no modal, claro e escuro |
| Tamanho | JavaScript inicial abaixo de 65 KB |

### 10.3 Critérios de aceite

- [x] Da aba Treino ao treino pronto em até 5 toques, com ajustes padrão.
- [x] "Só halteres" nunca mostra outro equipamento, nem um banco não informado.
- [x] Um iniciante nunca recebe barra fixa, paralelas ou barra atrás do pescoço.
- [x] Cada exercício diz qual parte trabalha, e o treino diz para que serve.
- [x] Com o catálogo preparado, tudo funciona em modo avião.
- [x] Todo resultado incompleto explica o motivo e oferece uma saída.
- [x] Um único botão preenchido por tela. Nenhum texto com `×`, emoji ou jargão.
- [x] O fluxo atual da aba Treino segue igual, fora o ponto de entrada aprovado.
- [x] A lista de liberados e as receitas passaram pela revisão interna, e nenhum texto do app sugere aprovação de um profissional.

---

## 11. Fases de entrega

Numeração proposta a partir do `CHECKLIST.md` atual (última fase: 20; última pendência registrada: `ISS-026`). A situação oficial fica no `CHECKLIST.md`. Cada fase pode ser publicada sozinha.

### Fase 21: catálogo confiável

Já melhora a biblioteca e as alternativas, mesmo sem o gerador.

- [x] **ISS-027** — *(Dados / Média)* Seed não atualiza `level`, `met_value` nem `popularity_score` em bancos já populados.
- [x] **ISS-028** — *(Treino / Média)* Editor permite repetição mínima maior que a máxima, e o servidor aceita.
- [x] **ISS-029** — *(Treino / Média)* Exercício por tempo começa sempre com 45 segundos e ignora a meta da ficha.
- [x] **ISS-030** — *(Treino / Média)* Alternativas de um exercício ignoram movimento, nível e equipamento disponível.
- [x] **ISS-031** — *(Treino / Baixa)* Biblioteca sem filtro para `Antebraços` e outros acessórios. Aprovado em 2026-12-24.
- [x] **T-2101** — Migração `0007` com os campos novos em `workout_exercises` e `user_workout_prefs`.
- [x] **T-2102** — Script que aproveita `mechanic`, `category` e músculo original da fonte e sugere movimento, região, família e apoios.
- [x] **T-2103** — Curadoria dos `620` exercícios de força, em lotes por grupo, em `backend/data/workout_generator_br.json`.
- [x] **T-2104** — Corrigir níveis, equipamentos e grupos errados (seção 7.2), combinado com a esteira `T-2006`.
- [x] **T-2105** — Validador `scripts/validate_workout_generator.py` com relatório de cobertura.
- [x] **T-2106** — Revisão interna da lista de liberados e das receitas, **sem** profissional de Educação Física (decisão 10).

### Fase 22: motor de regras

Publicável sem nada visível: rota nova e código que ninguém ainda chama.

- [x] **T-2201** — Rota `GET /api/v1/workouts/generator/catalog` com versão, `304` e testes.
- [x] **T-2202** — Preferências novas em `GET`/`PATCH /workouts/prefs`, na fila e na exportação de dados.
- [x] **T-2203** — `rules.ts` e `generate.ts`, função pura.
- [x] **T-2204** — Testes com `node --test`: 10 regras, `93.240` combinações e casos fixos.
- [x] **T-2205** — Catálogo guardado no aparelho (na área `workout_prefs` do `idb.ts`) e leitura sem internet.

### Fase 23: gerar treino (primeira versão visível)

- [x] **T-2301** — Prévia das telas, claro e escuro, e **aprovação do usuário**.
- [x] **T-2302** — Entrada na aba Treino, conforme a decisão 1.
- [x] **T-2303** — Tela 1 com partes, equipamento, ajustes e estados.
- [x] **T-2304** — Tela 2 com explicação, lista e `Antes de começar`.
- [x] **T-2305** — Trocar exercício e gerar outro, com desfazer.
- [x] **T-2306** — `Começar agora` e `Salvar como ficha`, com e sem internet.
- [x] **T-2307** — Avisos de segurança e textos finais.
- [x] **T-2308** — Playwright, axe, tamanho, registro em `docs/funcionalidades.md` e publicação.

### Fase 24: o gerador conhece a pessoa

- [x] **T-2401** — Lembrar experiência, objetivo, tempo e apoios.
- [x] **T-2402** — Usar o histórico na pontuação e avisar sobre treino há menos de 48 horas.
- [x] **T-2403** — Editar essas preferências em Perfil, no painel `Equipamentos e treino`. Aprovado em 2026-12-24.

### Fase 25: cobertura e equilíbrio

- [x] **T-2501** — Exercícios novos de peso do corpo para as lacunas da seção 7.6, com texto e demonstração (`14`, em `scripts/workout_own_exercises.json` e `scripts/workout_curation/proprios.json`).
- [x] **T-2502** — Sugestão da parte menos treinada na semana. Aprovada em 2026-12-24.
- [x] **T-2503** — Decidido em 2026-12-24: **não medir** as trocas. Nada novo é guardado. Reavaliar se houver mais gente usando.

---

## 12. Riscos e decisões do usuário

### 12.1 Riscos

| Risco | Efeito | Como reduzir |
|---|---|---|
| Curadoria incompleta ou errada | Treino ruim ou inadequado | Nada entra sem `eligible`; revisão profissional; publicar por grupo |
| Conflito com a esteira de animações | Trabalho perdido no JSON de 920 KB | Arquivo separado para os campos novos |
| Estouro do limite de 65 KB | Portão reprovado | Tudo carregado sob demanda; medir a cada entrega |
| "Só peso do corpo" decepciona | Pessoa acha que está quebrado | Aviso claro com saída, depois Fase 25 |
| Pessoa segue o treino com dor ou condição de saúde | Dano real | Avisos curtos, padrão iniciante, sem promessa |
| Regras viram caixa-preta | Difícil corrigir | Tabelas em um único arquivo e casos fixos |

Uma divergência nos documentos: o `CLAUDE.md` fala em 3 abas; `docs/DESIGN.md` e o app têm 4. Este plano considera 4 e não altera nenhuma.

### 12.2 Decisões

**Respostas do usuário (2026-12-24):**

| # | Assunto | Escolha | Consequência |
|--:|---|---|---|
| 1 | Entrada | **A.** Linha no topo de `Fichas prontas` | Como descrito em 4.1 |
| 2 | Polia | **A.** Separada de `Máquinas` | Oito filtros, como em 3.1 |
| 3 | Completar com peso do corpo | **A.** Só se a pessoa aceitar | Como descrito em 5.8 |
| 4 | Experiência | **B.** Perguntar antes do primeiro treino | Substitui o padrão `Iniciante` de 4.2, 4.5 e 6.3. Nada vem marcado até a pessoa responder; depois a resposta é lembrada |
| 5 | Exercícios de risco maior | **A.** Fora do gerador para todos | Estado `excluded` |
| 6 | Níveis errados | **A.** Corrigir no app todo | Correção na origem do catálogo |
| 7 | Botão principal | **A.** `Começar agora` | Como descrito em 4.3 |
| 8 | Exercícios de peso do corpo | **B.** Criar antes de lançar | `T-2501` passa a ser condição para publicar a Fase 23 |
| 9 | Demonstrações em 3D | Não perguntada | Perdeu o sentido: a `T-2006` termina antes do gerador |
| 10 | Revisão técnica | **B.** Só revisão interna e avisos | Nenhum profissional habilitado revisou as receitas. O app **não pode** afirmar o contrário, e os avisos de 6.2 são obrigatórios |

As opções apresentadas ficam registradas abaixo.

**Decisão 1 — Onde fica a entrada?** Muda o fluxo da aba Treino, que é travado.
- **A. Linha no topo de `Fichas prontas` (recomendada).** Não mexe em nada existente, mas exige rolar um pouco a tela.
- B. Dentro de `+ Ficha`, com "Gerar para mim" e "Montar do zero". Fica perto da ideia de criar, mas acrescenta um toque para quem já monta fichas.
- C. No lugar de `Livre`, ao lado de `Iniciar treino`. É o mais visível, mas tira o treino livre de onde a pessoa conhece.

**Decisão 2 — "Máquinas" inclui a polia?** Muda o que "só máquinas" entrega.
- **A. Separadas (recomendada).** Igual à biblioteca e ao Perfil. Abdômen, glúteos e antebraços ficam fracos só com máquinas, e o app sugere a polia.
- B. Juntas. Mais opções com um toque, mas a mesma palavra passa a ter dois sentidos no app.

**Decisão 3 — O filtro pode ser completado com peso do corpo?** Define se "só halteres" é literal.
- **A. Nunca sozinho; o app oferece (recomendada).** A escolha é respeitada, e às vezes o treino vem menor.
- B. Sempre completar. Treinos mais cheios, mas aparece exercício que a pessoa não pediu.

**Decisão 4 — Como saber a experiência da pessoa?** Hoje o app não guarda isso, e ela define a segurança.
- **A. Começar em `Iniciante`, visível e editável (recomendada).** Nenhuma pergunta extra. Quem já treina ajusta uma vez.
- B. Perguntar antes do primeiro treino. Mais preciso, com um passo a mais.

**Decisão 5 — O que fazer com exercícios de risco maior?** Vale para barra atrás do pescoço, levantamentos olímpicos e saltos.
- **A. Fora do gerador para todos, ainda na biblioteca (recomendada).** Mais prudente, com menos variedade para avançados.
- B. Liberar para avançados com aviso. Mais variedade e mais responsabilidade.

**Decisão 6 — Corrigir os níveis em todo o app?** A correção muda a informação mostrada na biblioteca.
- **A. Corrigir na origem, para todos (recomendada).** Uma verdade só.
- B. Corrigir só no gerador. A biblioteca não muda, mas o app passa a se contradizer.

**Decisão 7 — Qual é o botão principal do treino gerado?** Só um pode ter destaque.
- **A. `Começar agora` (recomendada).** Quem gera costuma querer treinar, e a opção de salvar volta ao final.
- B. `Salvar como ficha`. Melhor para quem planeja a semana, com um passo a mais para treinar.

**Decisão 8 — Criar exercícios de peso do corpo antes de lançar?** Seis partes não têm opção para iniciantes sem equipamento nem apoio.
- **A. Lançar com aviso e completar na Fase 25 (recomendada).** Chega antes, com o limite explicado.
- B. Criar antes. Lança mais completo, porém depende de textos e novas demonstrações.

**Decisão 9 — Esperar as demonstrações em 3D?** Só `78` dos cerca de `501` aproveitáveis têm animação própria.
- **A. Não esperar e dar preferência aos que já têm (recomendada).** Os outros usam a imagem atual, então o visual fica misturado por um tempo.
- B. Usar apenas os que têm. Visual uniforme, mas muitas combinações ficam vazias.
- C. Esperar a `T-2006` terminar. Mais bonito, com lançamento bem depois.

**Decisão 10 — Quem revisa a parte técnica?** As receitas e a lista de liberados afetam a segurança.
- **A. Um profissional de Educação Física, antes de publicar a Fase 23 (recomendada).** Mais segurança, com custo e prazo.
- B. Publicar no piloto só com revisão interna e avisos. Mais rápido, com risco maior.


### 12.3 O que mudou durante a construção

| Assunto | No plano | Como ficou | Motivo |
|---|---|---|---|
| Faixa de repetições invertida | O servidor recusa | Troca os dois valores de lugar | Recusar deixaria fichas antigas presas |
| `body_region` | Campo próprio | Não existe | `movement_pattern` já separa puxar, remar, lombar e trapézio |
| Apoios | Banco, barra fixa, paralelas | Mais três: banco que inclina, ponto firme para elástico e estrutura de academia | Sem isso, "só barra" sugeria supino sem suporte |
| Pontos | Nível `+20`, animação própria `+15` | Nível `+5`, sem ponto de animação | Com `+20`, o intermediário recebia variações raras no lugar dos básicos; todos já têm animação |
| Corpo inteiro | Segunda puxada em 6º | Segunda puxada por último | Abdômen e panturrilha ficavam de fora com costas repetidas |
| Força, um lado por vez | 4 a 6 repetições | 8 a 12 | Equilíbrio com carga alta |
| Equilíbrio da semana | `Nesta semana você ainda não treinou costas.` | `Nos últimos 7 dias, você não fez exercícios de costas`, com botão para incluir; só partes grandes, no máximo duas | Na segunda-feira tudo pareceria faltar, e braço, panturrilha e antebraço já trabalham junto com as partes grandes |
| Aviso de treino recente | Um por parte | Um só, com todas as partes do dia | Frases repetidas |
| Remada alta | Não citada | Fora do gerador | Prudência com o ombro, escolha nossa |

A lista liberada tem `387` exercícios. Para ler treinos por escrito: `node unit/show.ts` dentro de `frontend/`.

---

## Fontes

**Saúde e treino:** [ACSM 2026](https://pubmed.ncbi.nlm.nih.gov/41843416/) · [ACSM 2009](https://pubmed.ncbi.nlm.nih.gov/19204579/) · [Guia de Atividade Física para a População Brasileira](https://bvsms.saude.gov.br/bvs/publicacoes/guia_atividade_fisica_populacao_brasileira.pdf) · [OMS 2020](https://pubmed.ncbi.nlm.nih.gov/33239350/) · [Schoenfeld 2017](https://pubmed.ncbi.nlm.nih.gov/27433992/) · [Schoenfeld 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC7927075/) · [Singer 2024](https://pubmed.ncbi.nlm.nih.gov/39205815/) · [Grgic 2018](https://pubmed.ncbi.nlm.nih.gov/28933024/) · [Nunes 2021](https://pubmed.ncbi.nlm.nih.gov/32077380/) · [Iversen 2021](https://pubmed.ncbi.nlm.nih.gov/34125411/)

**Ombro:** [Kolber 2010](https://pubmed.ncbi.nlm.nih.gov/20508476/) · [Kolber 2013](https://pubmed.ncbi.nlm.nih.gov/22836608/) · [Padovan 2025](https://pubmed.ncbi.nlm.nih.gov/42713087/)

**Gasto de energia:** [Compêndio 2024](https://pacompendium.com/conditioning-exercise)

**Catálogo:** [free-exercise-db](https://github.com/yuhonas/free-exercise-db), domínio público (Unlicense)

A maior parte dos estudos foi conferida pelo resumo no PubMed, não pelo texto completo. Antes de citar qualquer um deles dentro do app, vale ler o artigo inteiro.
