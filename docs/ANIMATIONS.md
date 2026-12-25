# GrandFit — Catálogo & Arquitetura de Animações (`docs/ANIMATIONS.md`)

> **Referência de Coreografia:** **Watermelon UI** (`https://ui.watermelon.sh` · MCP oficial `watermelon-ui` conectado em `https://mcp.watermelon.sh/mcp`)  
> **Implementação no GrandFit:** **Porte nativo 100% em Svelte 5 (Runes) + Tailwind CSS v4 + CSS/WAAPI**  
> **Contrato Visual Travado:** **Verde Vivo & Limão · Apple Liquid Glass iOS** ([DESIGN.md](./DESIGN.md)), iconografia **Phosphor Duotone/Fill** ([ICONS.md](../ICONS.md)), **Gestalt *One card, one subject*** e regras de [AGENTS.md](../AGENTS.md).

---

## 1. Regras Técnicas Obrigatórias de Motion (Skills Aplicadas)

Baseado rigorosamente nas skills `watermelon-ui`, `animation-performance`, `emil-design-eng`, `interaction-design`, `apple-design`, `liquid-glass-design` e `svelte-core-bestpractices`:

1. **ZERO dependências React/Framer/Lucide no frontend:** nunca instalar `react`, `motion`, `framer-motion` ou `lucide-react` em `frontend/`. Toda física e coreografia do Watermelon UI é estudada via MCP / registro (`https://registry.watermelon.sh/r/<slug>.json`) e portada nativamente em Svelte 5 + CSS/WAAPI.
2. **Orçamento rígido de performance:** manter o bundle JS inicial rigorosamente **`< 65 KB` gzip** e **60 fps** em celulares Android/iOS antigos.
3. **Somente propriedades compostas na GPU (`transform`, `opacity`):**
   - **Proibido** animar `width`, `height`, `top`, `left`, `margin`, `padding` ou `filter: blur(...)` durante transições de lista ou interação frequente (exceção controlada apenas para `grid-template-rows: 0fr -> 1fr` em divulgações progressivas pontuais sem reflow em cascata).
   - Substituir `layoutId` / `useMeasure` do React por traduções GPU determinísticas (`transform: translateX(calc(var(--idx) * 100%))`, `scaleX`, `scale`) e `will-change: transform` somente no elemento que se move.
4. **Curvas Apple / Spring calibradas (tokens em `frontend/src/styles/tokens.css`):**
   - `--ease-apple`: `cubic-bezier(0.22, 1, 0.36, 1)` (desaceleração elástica limpa sem bounce excessivo).
   - `--ease-spring`: `cubic-bezier(0.34, 1.38, 0.64, 1)` (micro-overshoot tátil contido para pop de números e ícones de confirmação).
   - `--dur-press`: `140ms` · `--dur-sheet`: `260ms`.
5. **Acessibilidade & Redução de Movimento:**
   - Todo movimento respeita `@media (prefers-reduced-motion: reduce)` (`app.css` + overrides locais).
   - Alvos de toque permanecem `>= 44×44 px` e contraste **WCAG 2.2 AA (`>= 4.5:1`)** nos modos Claro e Escuro.
   - Nenhuma animação altera o contrato travado de layout, Tab Bar (3 abas puras), 1 CTA primário por visão ou Gestalt *One card, one subject*.

---

## 2. Mapa Curado das 30 Animações Watermelon UI (3 Ondas)

Todos os 30 slugs abaixo foram verificados no catálogo oficial do Watermelon UI (`https://ui.watermelon.sh/sitemap.xml`).

### Onda 1 — Essenciais de Alto Impacto (Implementação Imediata · 6 componentes)

| # | Slug Watermelon UI | Componente / Tela GrandFit | Coreografia Nativa Svelte 5 + CSS | Status |
| :---: | :--- | :--- | :--- | :---: |
| 1 | `fluid-tabs` | `SegmentedControl.svelte` (13 usos) e `FloatingTabBar.svelte` (3 abas puras) | Cápsula ativa desliza via `transform: translateX(calc(var(--active-idx) * 100%))` com curva `--ease-apple` (zero layout shift; preserva `radiogroup`/`radio` e `aria-current="page"`). | Concluída (`T-1202`) |
| 2 | `card-split-accordian` | `SplitAccordion.svelte` → `Fibras & Sódio` dentro do Hero Nutricional (`DiaryScreen.svelte`) e `Medidas corporais` (`WeightSheet.svelte`) | Expansão interna suave (`grid-template-rows: 0fr -> 1fr`) + fade/slide interno (`opacity`/`translateY`) + chevron rotativo e separação sutil dentro do mesmo card (preservando Gestalt *One card, one subject*). | Concluída (`T-1203`) |
| 3 | `time-undo-action` | `UndoToast.svelte` + `appState.svelte.ts` (`UndoToastState.durationMs`) | Barra fina de contagem regressiva sincronizada ao `durationMs` real via `transform: scaleX(1 -> 0)` (`transform-origin: left`), reiniciada por `toast.id` via `{#key}`. | Concluída (`T-1204`) |
| 4 | `pop-stepper` | `PortionSheet.svelte` (stepper `- / +` de porções) | Pressão tátil nos botões `- / +` (`scale(0.91)`) + pop óptico no valor numérico (`scale(1) -> 1.16 -> 1` com direção direcional sutil em `tabular-nums`, zero rainbow/exagero). | Concluída (`T-1205`) |
| 5 | `inline-action` | `SearchScreen.svelte` (botões `+` de alimentos/receitas) e `DiaryScreen.svelte` (`+ 250 ml`) | Transição instantânea `+` → `check-bold` (`✓` em tom de sucesso/água por `650ms`) evitando toque duplo acidental e confirmando a ação no próprio polegar. | Concluída (`T-1206`) |
| 6 | `morphing-button` | `MorphButton.svelte` → `AuthSheet`, `PortionSheet`, `WeightSheet` e `GoalsSheet` | CTA principal único com largura/altura fixas (`50px`) transicionando suavemente `idle` → `loading` (spinner composto) → `success` (`check-bold`) com `aria-busy` e zero pulo de layout. | Concluída (`T-1207`) |

---

### Onda 2 — Produtividade & Dados no Diário e Progresso (12 componentes · Concluída `T-1301`–`T-1307`)

| # | Slug Watermelon UI | Aplicação Implementada no GrandFit | Status |
| :---: | :--- | :--- | :---: |
| 7 | `labeled-progress-indicator` | Barras de Proteína, Carbo, Gordura, Fibras e Sódio no Hero (`DiaryScreen`) com `scaleX` GPU. | Concluída (`T-1302`) |
| 8 | `calendar-widget` | Expansão do calendário mensal inline e troca de mês animada no `Diário`. | Concluída (`T-1302`) |
| 9 | `activities-card` | Contador tátil de `Exercício` no `Diário` e lista escalonada em `ExerciseSheet`. | Concluída (`T-1302` / `T-1304`) |
| 10 | `run-widget` | Cartão de gasto MET em tempo real com pop calórico + `MorphButton` em `ExerciseSheet`. | Concluída (`T-1304`) |
| 11 | `fractional-picker` | Atalhos fracionados (`0,5 · 1 · 1,5 · 2 · 3`) sincronizados ao `pop-stepper` em `PortionSheet`. | Concluída (`T-1304`) |
| 12 | `split-to-edit` | Linhas escalonadas e destaque contextual de ações em `MealDetailModal`. | Concluída (`T-1304`) |
| 13 | `inline-toast` | Pílula HUD animada de status contextual no `ScannerScreen`. | Concluída (`T-1305`) |
| 14 | `command-search` | Elevação de foco Liquid Glass na barra de busca e chips recentes em `SearchScreen`. | Concluída (`T-1303`) |
| 15 | `filter-disclosure` | Chips de filtro táteis (`SearchScreen`) e cápsula deslizante nas 3 sub-abas (`ProgressScreen`). | Concluída (`T-1303` / `T-1305`) |
| 16 | `floating-disclosure` | Entrada composta da barra flutuante de multi-seleção (`SearchScreen`) e folhas do `ScannerScreen`. | Concluída (`T-1303` / `T-1305`) |
| 17 | `weight-widget` | Curva SVG com traçado animado, barras `scaleY`/`scaleX` e histórico escalonado em `ProgressScreen`. | Concluída (`T-1305`) |
| 18 | `scrub-slider` | Ajuste deslizante fino nativo em `WeightSheet` (`±5 kg`) e `GoalsSheet` (`1.200–4.000 kcal`). | Concluída (`T-1306`) |

---

### Onda 3 — Polimento Premium, Onboarding, Rotina & Comunidade (12 componentes · Concluída `T-1401`–`T-1407`)

| # | Slug Watermelon UI | Aplicação Implementada no GrandFit | Status |
| :---: | :--- | :--- | :---: |
| 19 | `save-toggle` | Pop spring tátil ao favoritar (`star-duotone` → `star-fill`) em `SearchScreen` e curtir (`heart`) em `CommunityScreen`. | Concluída (`T-1401`) |
| 20 | `quick-option-picker` | Popover ancorado Liquid Glass com rotação da seta e lista escalonada em `MealSelectorPill` (`Almoço ⌄`). | Concluída (`T-1401`) |
| 21 | `progressive-input-stack` | Seções escalonadas, prévia calórica animada e `MorphButton` em `OnboardingSheet`. | Concluída (`T-1402`) |
| 22 | `adaptive-slider` | Faixa calórica adaptativa por objetivo + barra visual proporcional P/C/G em `GoalsSheet`. | Concluída (`T-1402`) |
| 23 | `budget-card` | Barras `scaleX` inline e linhas escalonadas em `Realizado vs. Meta` (`ProgressScreen`). | Concluída (`T-1403`) |
| 24 | `expand-details` | Revelação suave de rendimento, lista escalonada de ingredientes e `MorphButton` em `CreateFoodScreen` (+ `SplitAccordion` em `WeightSheet`). | Concluída (`T-1403`) |
| 25 | `dialog-stack` | Profundidade em camadas (`receded`: `scale(0.955) translateY(-10px)`) em `GlassModalSheet` quando `PortionSheet` abre sobre `MealDetailModal`. | Concluída (`T-1404`) |
| 26 | `quick-paste` | Pop por dígito escalonado ao colar, destaque ativo na cor da marca e botão `Colar código` em `OtpCodeInput`. | Concluída (`T-1404`) |
| 27 | `switch-mode` | Transição coordenada de tema sem FOUC (`theme-switching`) + indicador tátil Claro/Escuro em `ProfileScreen`. | Concluída (`T-1405`) |
| 28 | `event-reminders` | Switches spring, `SegmentedControl` deslizante e linhas escalonadas em `RemindersSheet`. | Concluída (`T-1405`) |
| 29 | `onboarding-checklist` | Barra geral de evolução (`scaleX`), barras GPU por marco e troféu animado em `MilestonesSheet`. | Concluída (`T-1406`) |
| 30 | `journal-navigation` | Troca editorial suave entre `Feed · Meu Jornal · Álbum` e grade escalonada em `CommunityScreen`. | Concluída (`T-1406`) |

---

## 3. Fundo Ambiental Aprovado (`AmbientBackdrop.svelte`)

| Variante Aprovada | Driver & Propriedades | Comportamento & Acessibilidade | Status |
| :--- | :--- | :--- | :---: |
| **`06 · Halos Orbitais (Refração Liquid Glass)`** | CSS Keyframes GPU (`transform: rotate(...)`, `transform: scale(...)`, `opacity`) sobre 3 gradientes radiais OKLCH (`--ambient-halo-1/2/3`, zero `filter: blur()`, zero JS `rAF`). | Órbita contínua de `16s` + pulso fisiológico de `7,4s` refratando atrás da `FloatingTabBar` e dos modais Liquid Glass (`Claro` e `Escuro`); camada isolada com `contain: strict`; oculto enquanto o `ScannerScreen` usa a câmera; pausa automática sob `prefers-reduced-motion: reduce` e opacidade suavizada sob `prefers-reduced-transparency: reduce`. | Concluída (`T-1506`) |

---

## 4. Verificação de Qualidade por Onda

Toda onda implementada só pode ser marcada como `[x]` no [CHECKLIST.md](../CHECKLIST.md) após passar por:
1. `pnpm check` (`svelte-check`) com **0 erros e 0 avisos**.
2. `pnpm build` mantendo JS inicial **`< 65 KB` gzip** e CSS enxuto.
3. Playwright E2E mobile (`iphone-14` `390×844` + `android-compact` `360×800`) **`2/2` aprovado** com **0 overflow horizontal**.
4. `@axe-core/playwright` **WCAG 2.2 AA** com **0 violações críticas ou sérias** nos modos Claro e Escuro.
5. **Portão de Auto-Auditoria Pré-Entrega** ([AGENTS.md](../AGENTS.md) §3): zero `Lucide`, zero React/Framer, zero emojis, zero violação de Gestalt e `prefers-reduced-motion` respeitado.
