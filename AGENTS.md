# GrandFit — Regras Obrigatórias do Projeto (`AGENTS.md`)

> **Atenção para TODOS os agentes e subagentes:** as regras abaixo têm prioridade máxima e são **obrigatórias sem exceção** em toda sessão, tarefa, refatoração ou revisão neste repositório.

---

## 1. REGRA OBRIGATÓRIA — PROTOCOLO DO `CHECKLIST.md` (LER, ATUALIZAR E INFORMAR)

Todo agente (principal ou subagente) **DEVE** seguir este ciclo em **toda** tarefa de implementação, correção, revisão ou mudança estrutural:

1. **Antes de iniciar qualquer trabalho:** leia obrigatoriamente [CHECKLIST.md](./CHECKLIST.md) para verificar o estado atual do projeto, dependências, tarefas `[ ]` abertas e issues `ISS-XXX` ativas.
2. **Ao finalizar ou implementar qualquer mudança:** atualize obrigatoriamente [CHECKLIST.md](./CHECKLIST.md):
   - Marque com `[x]` cada tarefa (`T-XXX`) ou issue (`ISS-XXX`) efetivamente concluída e verificada.
   - Registre novas issues, bugs ou débitos descobertos na seção **Issues & Bugs** com próximo ID sequencial (`ISS-XXX`) e `[ ]`.
   - Adicione uma linha objetiva na tabela **Changelog de Entregas** com data, resumo e IDs alterados.
3. **Na mensagem final ao usuário:** informe explicitamente quais tarefas/issues foram concluídas (`[x]`), quais mudanças foram aplicadas e se alguma issue nova foi aberta ou segue pendente (`[ ]`).

---

## 2. TRAVA INEGOCIÁVEL — DESIGN, ICONOGRAFIA & FLUXO DE AÇÕES (PROIBIDO ALTERAR SEM PERMISSÃO)

O design visual, a arquitetura de telas, a iconografia e o fluxo de ações aprovados pelo usuário em `grandfit.pen` (`pen.dev`), [docs/DESIGN.md](./docs/DESIGN.md) e [ICONS.md](./ICONS.md) estão **TRAVADOS**.

**NENHUM agente pode alterar paleta, estilo visual, família de ícones, estrutura de navegação, modais, rótulos estruturais ou organização de ações sem permissão prévia e explícita do usuário.**

### Contrato Travado (Imutável sem autorização explícita)
1. **Direção Visual:** **Verde Vivo & Limão · Apple Liquid Glass iOS** (Modo Claro, Escuro e Automático do sistema via tokens OKLCH em [docs/DESIGN.md](./docs/DESIGN.md)). Vidro translúcido (`backdrop-filter`) apenas na camada flutuante/chrome — nunca em dezenas de linhas de lista. **Modais travados como Pop-up Centralizado Liquid Glass Regular** (`Variante 1` aprovada: card flutuante arredondado nos 4 cantos `26px`, fundo desfocado com `backdrop-filter: blur(12px) saturate(140%)`, entrada composta `scale(0.94) -> 1` — proibido reverter para sheet colado na metade inferior da tela). **Fundo Ambiental Travado (`06 · Halos Orbitais · Refração Liquid Glass`, aprovado em 2026-12-17):** `AmbientBackdrop.svelte` com 3 halos OKLCH suaves (`--ambient-halo-1/2/3`, cobalto/índigo frio/celeste) em órbita contínua (`16s`) + pulso respiratório (`7,4s`) 100% composto na GPU (`transform`/`opacity`, zero `filter: blur`, suspenso no Scanner e respeitando `prefers-reduced-motion` / `prefers-reduced-transparency`).
2. **ZERO cara de "vibe coding" / template genérico de IA:**
   - Proibido cards brancos genéricos idênticos empilhados, gradientes roxo/azul, preto + verde neon, creme + terracota clichê, emojis na UI, barras arco-íris, strings decorativas (`A · B · C` em títulos, `WORD — subtexto`, etiquetas `ALL-CAPS` acima de todo cabeçalho ou pontinho colorido ao lado do logo).
3. **Iconografia Travada (`#07 Comida Real` nas Refeições + `#05 Phosphor Duotone & Fill` na UI):**
   - **Refeições (aprovado em 2026-12-16):** usar exclusivamente **`MealIcon.svelte` (`#07 · Comida Real · Flat-Craft`)** em container neutro `--bg-well` (Café da manhã: xícara quente; Almoço: tigela cobalto de refeição; Lanches: maçã fresca com folha; Jantar: tigela índigo de sopa; Personalizada: bowl terracota), conforme [ICONS.md](./ICONS.md).
   - **Navegação, utilidades e ações:** usar exclusivamente **Phosphor Duotone** (`ph:*-duotone`) no conteúdo/ações e **Phosphor Fill** (`ph:*-fill`) na aba ativa da Tab Bar, conforme [ICONS.md](./ICONS.md).
   - Proibido usar `Lucide` wireframe ou emojis na UI do produto.
4. **Navegação Inferior Travada (Tab Bar Pura — 5 Abas, aprovada pelo usuário em 2026-12-25):**
   - Cápsula flutuante única Apple Liquid Glass com **Dieta · Treino · Corpo · Comunidade · Perfil** (ícones Phosphor Fill na aba ativa e Duotone nas inativas).
   - **Cada área é completa** (escolhido pelo usuário em 2026-12-25): `Dieta` só tem comida e água, `Treino` só tem exercício, e `Corpo` guarda o resultado dos dois. `Dieta` e `Treino` têm a chave **`Hoje | Evolução`** logo abaixo do título (num outro dia, a primeira opção da `Dieta` mostra qual é: `Ontem`, `16 dez`). **Proibido** pôr registro de exercício ou peso na `Dieta`, comida no `Treino` ou gráfico de uma área na outra (`e2e/areas.spec.ts`).
   - **Sem conta, a barra mostra só `Treino` e `Perfil`** (aprovado em 2026-12-25). As cinco aparecem ao entrar, e o app abre na `Dieta`. **Proibido** mostrar aba que só leva a um pedido de conta.
   - **Proibido** adicionar aba fixa `Buscar`, botão solto de scanner/câmera ou FAB flutuante na barra inferior.
5. **Fluxo Linear Único & Singularidade de Ações Travado (Zero Ramificação Prematura / Zero Duplicidade):**
   - **`01 · Dieta` (Hoje):** Cabeçalho com título + data + streak discreta integrada (sem sombra de botão clicável) e **2 botões utilitários no topo direito (`[Calendário mensal]` e `[Buscar]`)** → faixa semanal (expansível para calendário mensal inline) → **Hero Nutricional unificado** (anel óptico + 3 macros + divulgação progressiva interna de **`Fibras & Sódio` dentro do mesmo card**, respeitando Gestalt *One card, one subject* — **proibido** criar card solto de nutrientes no rodapé) → **`Refeições`** limpas no padrão **`02 · Minimalismo Apple Health (1 Linha)`** (aprovado em 2026-12-17: quando vazia exibe apenas ícone `#07 Comida Real` + título + botão `+`, **sem** `"Toque para registrar"` e **sem** `0 kcal` morto; ao registrar alimentos exibe resumo curto + kcal + botão `+`; **proibido** exibir lista corrida inline de alimentos) → linha final **`Água`** com `250 ml`. As calorias dos treinos e atividades aparecem só para leitura, na linha `Exercício` do Hero, porque podem somar na meta.
   - **`10–14 · Módulo Treino Fitness` ([docs/FITNESS-PLAN.md](./docs/FITNESS-PLAN.md), aprovado em 2026-12-18):** aba dedicada **`Treino`** com card Hero `Treino de hoje` (1 CTA primário `Iniciar treino`), acesso rápido `Exercícios` + botão de ajustes (`Equipamentos e treino`), `Nova ficha` no título de `Minhas fichas`, `Minhas fichas`, **`Outra atividade`** (caminhada, corrida, bike e gasto manual, com `Dia anterior` e `Próximo dia`; só com conta, porque soma no dia da `Dieta`) e `Histórico recente`; **Evolução** com força 1RM, volume semanal por músculo e recordes, que funciona também sem conta; **Biblioteca de Exercícios** (`800+` movimentos PT-BR filtráveis por músculo × equipamento — sem equipamento, halteres, barra, máquinas, polia, kettlebell, elástico — com demonstração **WebP animado** + fallback Mapa Muscular SVG + guia técnico/erros comuns); **Execução ao Vivo** (cronômetro persistente, timer de descanso Liquid Glass com `-15s/+15s/Pular` e vibração, coluna `Anterior`, tipos de série, troca rápida de exercício, superséries, calculadora de anilhas, detecção automática de PRs/1RM e sincronização de calorias na `Dieta`).
   - **`02 · Modal da Refeição`:** Pop-up Apple Liquid Glass com macros da refeição, itens organizados com edição de porção em botão clicável e **1 único CTA principal no rodapé (`+ Adicionar alimento`)**. Ações secundárias discretas: `Copiar de ontem` e `Renomear` (aprovado em 2026-12-24). **Proibido** colocar botão `Escanear` dentro deste modal.
   - **`03 · Buscar & Adicionar`:** Visão contextual com `← Voltar` + título `Buscar` + seletor interativo de refeição destino (`Almoço ⌄`) no topo direito → **barra de busca única Liquid Glass com `Escanear` integrado na borda direita** → 5 filtros enxutos (`Todos | Recentes | Mais usados | Favoritos | Receitas`) + histórico clicável de buscas → lista limpa com **checkboxes de multi-seleção em lote** (`Adicionar N itens`) e `+` rápido → rodapé progressivo **`Não encontrou? + Criar alimento`**.
   - **`04 · Scanner de Código de Barras`:** Topo limpo (`X` + seletor `Almoço ⌄`, sem jargão `EAN`); utilidades **`Lanterna | Digitar código`** em cápsula Liquid Glass na zona do polegar; card do produto detectado com seletor de porção inline (`Porção · ... ⌄`) e **1 único CTA principal (`+ Adicionar ao almoço`)**.
   - **`05 · Corpo & Evolução`:** um período só, **`7 dias | 30 dias | 90 dias`**, vale para as três evoluções. **`Corpo`:** cartão `Peso atual` (curva, distância até a meta e o CTA único **`Registrar peso`**) → `IMC` e `Meta` → `Histórico de pesagens`, quando houver → `Marcos de consistência`. **`Dieta > Evolução`:** aderência calórica + participação por refeição + ranking editorial de alimentos sem abreviação `×N` + macros e tabela Realizado vs. Meta com Fibras e Sódio. **`Treino > Evolução`:** força 1RM + volume semanal de séries por grupo muscular + recordes. Gráficos em SVG puro, sem outra fileira de sub-abas.
   - **`06 · Perfil`** (reorganizado a pedido do usuário em 2026-12-25)**:** só três assuntos: a pessoa (`Meus dados`), a `Meta diária` (`Editar`, com água, fim de semana e `Somar exercícios à meta`) e `Configurações` (Lembretes, Tema, Instalar no celular, Conta e segurança, Privacidade e dados). Sincronização e `Sair da conta` discretos no fim. **Sem conta**, é a tela inicial: o **único** convite para criar conta do app (o que ela libera, `Criar conta` e `Já tenho conta`), `Simular IMC e calorias` e as configurações do aparelho. **Proibido** devolver ao `Perfil` funções de outras abas: comunidade, jornal e álbum ficam em `Comunidade`; peso e marcos, em `Corpo`; equipamentos e preferências de treino, em `Treino`.
   - **`07 · Cadastrar (Alimento / Receita)`:** Barra superior `Cancelar | Cadastrar | [Almoço ⌄]` (sem botão `Salvar` duplicado no topo); campo `Código de barras (opcional)` com botão inline de scanner; **1 único CTA principal (`Salvar e adicionar`)**.
   - **`09 · Comunidade, Meu Jornal & Álbum`:** aba própria (`Feed | Meu Jornal | Álbum`), só com conta, privada por padrão, com fotos de refeições, curtidas, comentários e moderação (denunciar/bloquear).
   - **Conta e primeira configuração** (aprovado em 2026-12-25)**:** sem conta, a pessoa usa `Treino` e `Simular IMC e calorias`, e o convite para criar conta fica só no `Perfil`. Quem entra pela primeira vez passa pelo passo a passo em tela cheia, uma pergunta por vez, com `Voltar`, `Continuar depois` e rascunho guardado. A rotina do dia e os dias de treino definem o nível de atividade: **não** voltar a pedir "nível de atividade" pronto. Perder peso não é oferecido a menores de 18 anos nem a quem já está no limite da faixa adequada. **Proibido** mostrar números de exemplo como se fossem da pessoa.
   - **Listas de escolha:** usar `SelectField` quando o nome puder não caber; a lista nativa corta o texto.
6. **Prévias e exemplos visuais:** criar prévias visuais no canvas vetorial configurado (OpenPencil MCP / `pen.dev`) ou em prévia interativa HTML/SVG renderizada no chat quando o usuário preferir validar antes de codar.
7. **Leis Inegociáveis de Arquitetura de Informação & Gestalt (PROIBIDO VIOLAR):**
   - **Um card, um assunto (`gestalt-ui-organisation` — *One card, one subject* / *Common Region*):** métricas, controles ou campos pertencentes ao **mesmo domínio conceitual** DEVEM viver juntos no **mesmo container** (ex.: Calorias + Proteína + Carbo + Gordura + Fibras + Sódio juntos no mesmo Hero Nutricional). **PROIBIDO** fragmentar métricas irmãs em cards soltos/órfãos espalhados pela tela.
   - **Divulgação progressiva interna, nunca card órfão (`progressive-disclosure`):** informações secundárias de um bloco expandem **dentro do próprio bloco** (ou em sheet/modal disparado a partir dele) — nunca como uma caixa solta pendurada no final da tela.
   - **Proximidade & Causa-Efeito (`gestalt-ui-organisation`, `design-everyday-things`):** o efeito de uma ação aparece junto do controle que a acionou; utilidades pontuais (ex.: `[Buscar]`, `[Calendário]`) ficam no cabeçalho contextual da tela, sem roubar espaço de navegação global na Tab Bar.
   - **Singularidade de CTA (`visual-emphasis-and-hierarchy`, `laws-of-ux`):** no máximo **1 botão primário preenchido** por visão/modal; zero botões duplicados, zero ramificação prematura, zero grade de atalhos repetidos entre abas.
   - **Uma vez só (`uma-vez-so`, exigência do usuário em 2026-12-25):** cada mensagem, convite e ação tem **um lugar só** no app inteiro. **PROIBIDO** repetir em outra aba ou tela o mesmo cartão com outro título, e mostrar porta que só leva a um bloqueio. `unit/repeticao.test.ts`, `e2e/repeticao.spec.ts`, `RepeticaoTest.kt` e `semRepeticao` barram a volta.
   - **Microcopy humano PT-BR (`ux-writing`, `apple-design/references/pt-br-copy.md`):** rótulos sempre orientados à ação e legíveis em português natural — **proibido** usar jargão técnico (`TDEE`, `EAN`, `CRUD`) ou abreviações de desenvolvedor coladas em nomes (como `×5`, `×4`; usar `5 registros · 192 kcal/vez`).
   - **Nomes sempre inteiros (exigência do usuário em 2026-12-25):** **PROIBIDO** cortar nome ou texto por falta de espaço (`truncate`, `line-clamp`, reticências, primeira palavra só). O texto quebra a linha e a altura cresce. `unit/texto.test.ts` e `e2e/nomes.spec.ts` barram a volta do corte.

---

## 3. REGRA OBRIGATÓRIA — EXECUÇÃO AO PÉ DA RISCA DE TODAS AS SKILLS (PROIBIDO "LER E IGNORAR")

**NUNCA crie, edite, planeje arquitetura, estilize ou refatore qualquer arquivo do projeto sem antes ler (`read_file`) o `SKILL.md` das skills correspondentes em `.agents/skills/` E aplicar rigorosamente TODOS os seus princípios e checklists!**

### Protocolo Obrigatório "Ao Pé da Risca" (sem exceções)
1. **Leitura obrigatória antes de agir:** identifique TODOS os domínios envolvidos na tabela abaixo e leia os respectivos `.agents/skills/<skill>/SKILL.md` (exceto se já foram lidos nesta mesma sessão).
2. **Aplicação literal e explícita (proibido "ler por cima"):** cada decisão de layout, agrupamento, hierarquia, texto, ícone, query SQL, handler Rust, migração ou Docker DEVE respeitar integralmente os checklists e anti-padrões documentados nas skills lidas.
3. **Portão de Auto-Auditoria Pré-Entrega (obrigatório antes de mostrar ou marcar `[x]`):**
   - **Gestalt & IA:** existe algum card órfão ou métrica irmã separada em regiões distantes? Se sim, **unificar antes de entregar**.
   - **Repetição (`uma-vez-so`):** com **todas as abas lado a lado**, sem conta e com conta, alguma mensagem, cartão ou convite aparece em mais de um lugar? Se sim, **deixar só um antes de entregar**.
   - **Hierarquia & Fluxo:** existe mais de 1 CTA primário na visão, botão duplicado ou ação fora do lugar? Se sim, **corrigir antes de entregar**.
   - **Microcopy & Visual:** existe abreviação dev (`×N`), jargão técnico, emoji, ícone fora de Phosphor Duotone/Fill ou cara de template de IA? Se sim, **eliminar antes de entregar**.
   - **Engenharia & Qualidade:** validar `cargo clippy --all-targets -- -D warnings`, `cargo test`, `svelte-check`, bundle JS inicial `< 65 KB` gzip, `docker compose config --quiet`, Playwright E2E mobile e `axe-core` WCAG 2.2 AA (0 violações Claro/Escuro).
4. **Subagentes:** qualquer subagente delegado para implementar, projetar ou revisar algo também DEVE ler e cumprir ao pé da letra todas as skills correspondentes, a trava de design/Gestalt/fluxo e o protocolo do `CHECKLIST.md`.

### Mapa Obrigatório de Skills por Tipo de Tarefa (`.agents/skills/` — 78 Skills)

| Quando for criar ou alterar... | Skills OBRIGATÓRIAS para consultar antes |
| :--- | :--- |
| **System Design, arquitetura distribuída, cache, filas, escala** | `system-design`, `api-and-interface-design`, `postgresql-table-design` |
| **Autenticação, sessões, OTP, reset de senha e e-mail transacional** | `auth-implementation-patterns`, `email-best-practices`, `resend`, `security-best-practices`, `api-and-interface-design` |
| **Design System, `DESIGN.md`, arquitetura de componentes e padrões** | `design-system-patterns`, `design-md`, `design-tokens`, `tailwind-design-system` |
| **Arquitetura de Informação, organização de ações, fluxos e navegação** | `uma-vez-so`, `information-architecture`, `navigation-patterns`, `user-flow-diagram`, `design-everyday-things`, `laws-of-ux`, `gestalt-ui-organisation`, `ui-density`, `visual-emphasis-and-hierarchy`, `critique-affordance`, `mobile-ux-optimizer`, `ux-friction-analyzer`, `cognitive-walkthrough`, `ux-audit-rethink`, `progressive-disclosure` |
| **Qualquer tela, layout, fluxo ou componente visual (UI/UX)** | `uma-vez-so`, `unslop-ui`, `apple-design`, `frontend-design`, `ui-ux-pro-max`, `web-design-guidelines`, `impeccable`, `top-design`, `refactoring-ui`, `better-layout`, `better-ui`, `better-interface`, `empty-state`, `layout-grid`, `emil-design-eng`, `interaction-design`, `ux-heuristics`, `design-mobile-apps`, `ios-hig-design`, `mobile-ios-design`, `liquid-glass-design` |
| **Ícones, SF Symbols, hierarquia visual e iconografia humana** | `better-icons`, `draw-icons`, `ios-hig-design`, `apple-design`, `liquid-glass-design` |
| **Gráficos, dashboards, métricas e visualização de dados** | `data-visualization`, `refactoring-ui`, `ui-density` |
| **Textos da interface, labels, botões, erros, estados vazios, onboarding** | `uma-vez-so`, `ux-writing`, `better-writing`, `empty-state`, `apple-design` (`references/pt-br-copy.md`) |
| **Paleta de cores, tema claro/escuro, design tokens** | `color-expert`, `oklch-skill`, `design-tokens` |
| **Tipografia, escalas de fonte e legibilidade** | `web-typography` |
| **Animações, transições, modais, drawers, microinterações** | `animation-performance`, `emil-design-eng`, `interaction-design`, `watermelon-ui` *(consultar física/coreografia no MCP `watermelon-ui` e portar nativamente em Svelte 5 + CSS/WAAPI sem React/Lucide)* |
| **Componentes Svelte 5 (`.svelte`, `.svelte.ts`) e TypeScript** | `svelte-code-writer`, `svelte-core-bestpractices`, `svelte5-best-practices`, `shadcn-svelte`, `typescript-best-practices` |
| **Estilização com Tailwind CSS v4** | `tailwind-4-docs`, `tailwind-design-system` |
| **PWA, manifest, Service Worker, cache offline / IndexedDB** | `pwa-development` |
| **Layout mobile iOS/Android, notch, barras de sistema** | `safe-area-handling` |
| **Otimização de bundle, carregamento, acessibilidade, auditoria** | `web-perf`, `performance-optimization`, `accessibility`, `web-quality-audit`, `design-review` |
| **Backend Rust (Axum, Tokio, domínio, handlers, erros, auth/JWT)** | `rust-best-practices`, `rust-async-patterns`, `api-and-interface-design`, `auth-implementation-patterns`, `security-best-practices` |
| **Testes (Rust unit/integração e E2E mobile Playwright) e segurança** | `rust-testing`, `rust-review`, `playwright-best-practices`, `security-best-practices` |
| **Banco PostgreSQL, tabelas, índices, queries, migrações SQLx** | `supabase-postgres-best-practices`, `postgresql-table-design`, `database-migrations` |
| **Dockerfiles e Docker Compose (Postgres, Meilisearch, API)** | `docker-compose-patterns`, `docker-build-strategies` |

---

## 4. REGRA OBRIGATÓRIA — MODO `"INICIAR ESTEIRA"` (EXECUÇÃO AUTÔNOMA ATÉ O FIM DO PLANO)

Quando o usuário disser **"iniciar esteira"** (ou equivalente explícito):

1. **Execução ponta a ponta sem pausas desnecessárias:** o agente (e subagentes delegados) **DEVE** construir continuamente **tudo o que depende do agente** até concluir o **plano inteiro do projeto** ([docs/PLAN.md](./docs/PLAN.md) e [CHECKLIST.md](./CHECKLIST.md)), sem parar entre fases para pedir "posso continuar?".
2. **Qualidade obrigatória em cada etapa da esteira:** antes de avançar para a fase seguinte, executar os portões de verificação da fase atual (migrações, builds, `cargo clippy -- -D warnings`, `cargo test`, `pnpm check`, orçamento de bundle `< 65 KB` gzip, testes E2E/acessibilidade) e atualizar o [CHECKLIST.md](./CHECKLIST.md) marcando `[x]`.
3. **Quando a esteira pode pausar:** **exclusivamente** em bloqueio real que o agente não consiga resolver sozinho (ex.: decisão de negócio que altere o contrato travado de design/fluxo, credencial/segredo externo ausente ou falha de ambiente sem contorno técnico).
4. **Se precisar decidir algo durante a esteira:** seguir obrigatoriamente a **Seção 5 (Modal de Perguntas)** abaixo.

---

## 4.1. REGRA OBRIGATÓRIA — NO COMPUTADOR SÓ SE ESCREVE CÓDIGO; O RESTO É NO GITHUB

Pedido do usuário em 2026-12-25. Compilação, testes, checagens, imagem do servidor e ensaio de atualização rodam na **Esteira** do GitHub ([.github/workflows/esteira.yml](./.github/workflows/esteira.yml)).

1. **Proibido** rodar no computador do usuário `cargo build/clippy/test`, `pnpm build/check/test`, Playwright, Docker de teste ou servidores locais. Ler, buscar e editar arquivos pode.
2. **Fluxo:** escrever → commit e envio → acompanhar com `grandfit-gh run` → se falhar, ler `grandfit-gh run view --log-failed`, corrigir e enviar de novo. As capturas das telas vêm em `grandfit-gh run download` (`telas-iphone-14`, `telas-android-compact`).
3. Nenhuma tarefa é marcada `[x]` sem a Esteira verde no commit entregue.
4. **Versão:** enviar a etiqueta `shared-AAAAMMDD-N`. A Esteira testa, ensaia a atualização a partir da versão anterior e guarda o pacote. A publicação segue `deploy/README.md`.
5. **Este repositório é público.** `CHECKLIST.md`, `design/`, `docs/KOTLIN-PLAN.md` e a pasta `deploy/` (menos a montagem da imagem) existem só no computador e na cópia privada, e estão no `.gitignore`. **Proibido** enviar para cá endereço do servidor, regras de hospedagem, segredos, backups ou dados pessoais, inclusive em mensagens de commit e nomes de exemplo.
6. Animações novas: criar outro lançamento `midias-AAAAMMDD` e trocar `MEDIA_TAG` na Esteira.
7. **Uma conta só, a do GrandFit: `grandfitapp-eng`.** Tudo do projeto no GitHub usa somente essa conta, sempre por `grandfit-gh` (nunca o `gh` puro, que abre outra conta), e fica em dois repositórios: `grandfitapp` (público: código e Esteira) e `grandfit-privado` (privado: checklist, design, publicação e instaladores do Android). **Proibido** criar outros repositórios ou guardar algo do GrandFit em outra conta sem pedido do usuário.

---

## 5. REGRA OBRIGATÓRIA — PERGUNTAS & DÚVIDAS SEMPRE VIA MODAL (`ask_question`)

Sempre que o agente precisar fazer uma pergunta, esclarecer uma dúvida ou solicitar uma escolha do usuário:

1. **Exibir obrigatoriamente o modal interativo (`ask_question`)** na interface — **proibido** fazer perguntas de decisão apenas em texto solto no chat (exceto segredos/senhas, que usam `request_secret`).
2. **Explicação completa e clara em toda pergunta:** deixar explícito **por que a decisão é necessária** e **o que cada opção fará na prática** (efeito técnico, visual, escopo e consequências), sempre colocando a opção recomendada primeiro com `(Recommended)`.

---

## 6. Visão do Produto & Stack Travada
- **Produto:** **GrandFit** — PWA instalável (iOS e Android) focado em contagem de calorias, macros, scanner de código de barras, água, exercícios, metas calóricas (TMB/TDEE) e acompanhamento de peso para o mercado brasileiro, leve em celulares antigos (`< 65 KB` JS inicial gzip).
- **Frontend (`frontend/`):** Svelte 5 (Runes) + Vite + Tailwind CSS v4 + `vite-plugin-pwa` + SVGs inline **Phosphor Duotone/Fill** ([ICONS.md](./ICONS.md)) + `BarcodeDetector` / `zxing-wasm` lazy em Web Worker + `IndexedDB` local-first.
- **Backend (`backend/`):** Rust (Axum + Tokio + SQLx) + PostgreSQL 17 + Meilisearch + Open Food Facts cache-aside.
- **Base de Alimentos:** TACO / TBCA + Open Food Facts sob demanda (com cache no Postgres) + comunidade.
- **Idioma da Interface:** Português do Brasil (`pt-BR`), microcopy claro, direto e sem julgamento.
- **Mobile-first real:** `viewport-fit=cover`, `env(safe-area-inset-*)`, alvos de toque `>= 44px`, contraste WCAG AA e animações compostas (`transform`/`opacity`) a 60fps.
