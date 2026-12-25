# GrandFit — Design System (`DESIGN.md`)

> **Direção Visual Aprovada:** **Cobalto & Giz · Apple Glass iOS**  
> **Iconografia Aprovada:** **Phosphor Duotone (`ph:*-duotone`) + Fill (`ph:*-fill`)** — especificação completa em [ICONS.md](../ICONS.md)  
> **Tema Padrão:** Automático do sistema (`prefers-color-scheme`) com alternância manual persistida (`[data-theme="light" | "dark"]`)  
> **Referência Funcional:** [docs/funcionalidades.md](./funcionalidades.md) · **Arquitetura:** [docs/system-design.md](./system-design.md)

---

## 1. Atmosfera & Filosofia Visual

O **GrandFit** combina a precisão editorial da paleta **Cobalto & Giz** com a fisicalidade óptica do **Apple Glass iOS (Liquid Glass / iOS HIG)**:

- **Clareza, Deferência e Profundidade (Apple HIG):** o conteúdo nutricional (calorias, macros e refeições) vive em uma camada limpa, nítida e de altíssimo contraste; os controles de navegação, sheets, cabeçalho colapsável e HUD do scanner flutuam **acima** do conteúdo como lâminas de vidro translúcido com borda especular.
- **Vidro inteligente (e rápido em celulares antigos):** o efeito *Liquid Glass* (`backdrop-filter: blur(18px) saturate(180%)`) é aplicado **exclusivamente em camadas flutuantes/chrome** (Tab Bar flutuante, Sticky Header, Bottom Sheets, pílulas de ação e controles da câmera) — **nunca** em dezenas de itens de lista rolando simultaneamente. O resultado entrega 100% do visual Apple iOS mantendo **60 fps** em celulares mais modestos.
- **Zero estética de "vibe coding / template de IA":** sem fundos roxos neon atrás do vidro, sem cards idênticos empilhados, sem emojis na UI, sem badges pastel decorativos e sem barras "arco-íris". A hierarquia funciona primeiro em escala de cinza (tipografia tabular + espaço negativo) e recebe um único acento autoral em **Azul Cobalto**.

---

## 2. Sistema de Cores (OKLCH — Claro & Escuro)

Regra de proporção **60–30–10** (60% superfície limpa, 30% vidro/estrutura hairline, 10% Cobalto + sinais de macro contidos). Todos os pares texto/fundo atendem **WCAG AA ≥ 4.5:1** e **APCA |Lc| ≥ 60**.

### 2.1 Tokens Semânticos (Tailwind CSS v4 `@theme` + CSS Variables)

| Token Semântico | Modo Claro (Cobalto & Giz) | Modo Escuro (Ardósia & Vidro) | Papel Funcional |
| :--- | :--- | :--- | :--- |
| `--bg-canvas` | `oklch(0.976 0.004 252)` | `oklch(0.138 0.010 262)` | Fundo base da tela atrás dos halos orbitais |
| `--ambient-halo-1` | `oklch(0.555 0.205 262 / 0.21)` | `oklch(0.635 0.185 262 / 0.34)` | Halo orbital principal (Cobalto) para refração no Liquid Glass |
| `--ambient-halo-2` | `oklch(0.565 0.155 276 / 0.16)` | `oklch(0.625 0.155 276 / 0.25)` | Halo orbital secundário (Índigo frio) |
| `--ambient-halo-3` | `oklch(0.655 0.128 224 / 0.17)` | `oklch(0.735 0.125 224 / 0.24)` | Halo orbital terciário (Celeste / Hidratação) |
| `--bg-surface` | `oklch(0.996 0.002 250)` | `oklch(0.192 0.012 260)` | Superfície elevada sólida (grupos iOS e blocos de dados) |
| `--bg-well` | `oklch(0.938 0.006 252)` | `oklch(0.248 0.014 260)` | Trilhos de progresso, inputs e fundos rebaixados |
| `--glass-bg` | `oklch(0.99 0.004 250 / 0.72)` | `oklch(0.22 0.014 260 / 0.68)` | Lâmina principal de vidro (Tab Bar, Header, Bottom Sheet) |
| `--glass-bg-strong` | `oklch(0.99 0.004 250 / 0.86)` | `oklch(0.20 0.014 260 / 0.84)` | Vidro denso para sheets sobre texto denso |
| `--glass-border` | `oklch(1 0 0 / 0.75)` | `oklch(1 0 0 / 0.14)` | Borda especular do vidro (reflexo óptico superior) |
| `--glass-stroke` | `oklch(0.18 0.015 260 / 0.08)` | `oklch(0 0 0 / 0.35)` | Contorno externo sutil para recorte nítido |
| `--ink-primary` | `oklch(0.175 0.014 258)` | `oklch(0.955 0.004 250)` | Texto principal e números grandes de calorias |
| `--ink-secondary` | `oklch(0.465 0.014 256)` | `oklch(0.715 0.012 255)` | Subtítulos, descrições de alimentos e rótulos |
| `--ink-tertiary` | `oklch(0.60 0.010 255)` | `oklch(0.55 0.012 256)` | Placeholders, unidades e divisores suaves |
| `--line-hairline` | `oklch(0.895 0.007 252)` | `oklch(0.275 0.014 260)` | Separadores finos entre linhas de refeição (0.5px–1px) |
| `--accent` | `oklch(0.505 0.215 262)` | `oklch(0.695 0.175 258)` | **Azul Cobalto** — CTA principal, barra calórica, aba ativa |
| `--on-accent` | `oklch(0.99 0.004 262)` | `oklch(0.14 0.02 260)` | Texto/ícone sobre fundo Cobalto |
| `--accent-soft` | `oklch(0.935 0.032 260)` | `oklch(0.28 0.055 260)` | Pílula ativa sutil e estado pressionado |
| `--macro-protein` | `oklch(0.505 0.215 262)` | `oklch(0.695 0.175 258)` | Proteína (Cobalto da marca — principal alavanca nutricional) |
| `--macro-carb` | `oklch(0.45 0.024 252)` | `oklch(0.77 0.018 250)` | Carboidrato (Aço grafite — neutro calmo sem poluir) |
| `--macro-fat` | `oklch(0.635 0.12 72)` | `oklch(0.77 0.115 76)` | Gordura (Ocre mineral contido) |
| `--signal-water` | `oklch(0.565 0.13 230)` | `oklch(0.745 0.12 228)` | Hidratação (Azul gelo) |
| `--signal-water-soft` | `#E2F3FB` | `#152B38` | Fundo suave do ícone de água |
| `--signal-exercise` | `oklch(0.54 0.135 168)` | `oklch(0.735 0.13 166)` | Exercício / energia gasta (Verde mineral contido) |
| `--signal-fire` | `#D25B28` | `#F08758` | Chama de streak (âmbar-terracota contido) |
| `--signal-over` | `oklch(0.57 0.175 24)` | `oklch(0.71 0.16 24)` | Meta excedida / ação destrutiva (Coral sério sem alarmismo) |
| `--meal-amber` / `-soft` | `#C47A1C` / `#FDF1DF` | `#E5A94C` / `#2E2517` | Badge tonal do Café da manhã (`ph:coffee-duotone`) |
| `--meal-green` / `-soft` | `#188B65` / `#E3F6EE` | `#44C598` / `#162E27` | Badge tonal de Lanches (`ph:cookie-duotone`) |
| `--meal-indigo` / `-soft` | `#4B558A` / `#EBEEF8` | `#9AA5DC` / `#22263C` | Badge tonal do Jantar (`ph:moon-stars-duotone`) |

### 2.2 Receita CSS do Material *Apple Liquid Glass*
```css
.glass-surface {
  background: var(--glass-bg);
  -webkit-backdrop-filter: blur(18px) saturate(180%);
  backdrop-filter: blur(18px) saturate(180%);
  border: 1px solid var(--glass-stroke);
  box-shadow:
    inset 0 1px 0 0 var(--glass-border),
    0 8px 28px -8px oklch(0.18 0.02 260 / 0.12);
}

/* Degradação limpa para acessibilidade (Reduzir Transparência) */
@media (prefers-reduced-transparency: reduce) {
  .glass-surface {
    background: var(--bg-surface);
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
}
```
> **Regra de performance:** nunca animar o raio de `backdrop-filter` (`blur()`) durante transições; animar apenas `transform` e `opacity` do elemento de vidro.

---

## 3. Tipografia & Ritmo Numérico

Seguindo `ios-hig-design` e `web-typography`:
- **Pilha nativa de altíssima velocidade (0 KB de download extra + sensação nativa real no iPhone):**
  ```css
  --font-sans: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Plus Jakarta Sans", system-ui, sans-serif;
  ```
  - No iOS/macOS renderiza **SF Pro** nativamente (com optical sizing Display vs Text!); em Android/Linux pode carregar `Plus Jakarta Sans` (WOFF2 subset Latin `< 28 KB`, `font-display: swap`) para evitar fallback genérico Roboto.
- **Números tabulares obrigatórios:** toda caloria, macro, peso, água e horário usa `font-variant-numeric: tabular-nums` para zero "pulo" horizontal durante cálculos em tempo real.

| Nível | Tamanho | Peso | Line-height | Tracking | Uso |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Hero Kcal** | `40px` (`2.5rem`) | `700` | `1.0` | `-0.04em` | Valor principal de calorias restantes/consumidas |
| **Large Title (iOS)** | `30px` (`1.875rem`) | `700` | `1.12` | `-0.03em` | Título principal da aba (colapsa para `17px` no scroll) |
| **Section Title** | `17px` (`1.0625rem`) | `600` | `1.25` | `-0.015em` | Cabeçalho de refeição, sheets e grupos |
| **Body / List Row** | `16px` (`1rem`) | `500` / `400` | `1.4` | `-0.01em` | Nome do alimento, inputs (≥16px evita auto-zoom no iOS Safari!) |
| **Subheadline** | `13.5px` | `400` | `1.35` | `0` | Marca, porção e resumo de itens da refeição |
| **Caption / Tab** | `11px` | `600` | `1.2` | `0.01em` | Rótulos da Tab Bar e unidades auxiliares |

---

## 4. Geometria, Safe Areas & Componentes Apple Glass

### 4.1 Safe Areas Mobile (iOS + Android Edge-to-Edge)
- `<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />`
- Variáveis padronizadas no shell (`safe-area-handling`):
  ```css
  :root {
    --sat: var(--safe-area-inset-top, env(safe-area-inset-top, 0px));
    --sab: var(--safe-area-inset-bottom, env(safe-area-inset-bottom, 0px));
    --sal: var(--safe-area-inset-left, env(safe-area-inset-left, 0px));
    --sar: var(--safe-area-inset-right, env(safe-area-inset-right, 0px));
  }
  ```
- **Alvo de toque mínimo:** `44 × 44 px` em TODOS os botões, abas, chips `+250ml` e linhas de alimento.
- **Container responsivo:** `100%` fluido no celular (margem lateral `16px`–`20px`, `min-height: 100dvh`); no desktop exibe centralizado em moldura limpa `max-w-[430px]` para visualização fiel mobile-first.

### 4.2 Raio de Curvatura (Concentricidade Apple)
- **Floating Glass Tab Bar:** pílula completa (`9999px`) flutuando `12px + var(--sab)` acima da base.
- **Bottom Sheets (iOS Modal):** `28px` nos cantos superiores + grabber central (`36 × 5 px`).
- **Painéis Agrupados (iOS Inset Grouped List):** `22px` externos, com botões/chips internos em `14px` (raios concêntricos).
- **Botões Primários / Inputs:** `14px` (altura `48px`–`50px`).

### 4.3 Componentes-Chave
1. **Floating Liquid Glass Tab Bar (Navegação Inferior Pura — 5 abas aprovadas em 2026-12-25):**
   - Pílula flutuante única centralizada em **vidro translúcido** (`height: 58px`, `border-radius: 9999px`) contendo 5 abas com ícone + rótulo curto: **Dieta**, **Treino**, **Corpo**, **Comunidade**, **Perfil** — sem aba fixa `Buscar` nem botão solto de scanner na barra inferior.
   - O botão discreto **`Buscar`** (`ph:magnifying-glass-duotone`) e o **`Calendário mensal`** (`ph:calendar-dots-duotone`) ficam no canto superior direito da `Dieta`; o **Scanner de código de barras** segue integrado na borda direita da barra de busca da tela de **Buscar & Adicionar**.
   - A aba **`Treino`** (`ph:barbell-duotone` / `ph:barbell-fill`) concentra fichas, biblioteca animada WebP, execução ao vivo e sincroniza automaticamente o gasto calórico na `Dieta`. A força (1RM) e o volume ficam na **`Evolução`** da própria aba.
   - **Chave `Hoje | Evolução`** (`Dieta` e `Treino`): Segmented Control sobre `--bg-well`. O período `7 | 30 | 90 dias` usa a versão discreta (`--bg-surface` + `--accent-soft`), para as duas fileiras não parecerem a mesma coisa.
2. **Faixa Semanal + Hero Calórico com Anel Óptico & Telemetria:**
   - Faixa de dias da semana (`Seg`–`Dom`) com indicador de aderência por dia.
   - Anel óptico fino de calorias (`restantes` no centro) ladeado por `Consumido`, `Meta` e `Exercício`, acompanhado dos 3 medidores de macro (`Proteína`, `Carbo`, `Gordura`) com % e gramas.
3. **Refeições Limpas (`02 · Minimalismo Apple Health`) + Pop-up / Modal Apple Glass da Refeição:**
   - Na `Dieta`, quando a refeição está **vazia**, exibe uma única linha limpa com ícone `#07 Comida Real` + título + botão `+` (zero texto repetitivo `"Toque para registrar"` e zero `0 kcal` morto). Assim que há alimentos lançados, expande para 2 linhas com resumo curto + calorias reais + botão `+` — **nunca** lista corrida inline de alimentos truncada.
   - Tocar na refeição abre um **Pop-up / Modal Apple Glass** organizado com os itens adicionados (porção, kcal, edição) e **uma única ação primária clara (`+ Adicionar alimento`)**, que abre o fluxo unificado de busca + scanner.
   - **Ordem livre:** segurar uma refeição (`320 ms`) e arrastar muda a ordem na própria `Dieta`. A janela `Organizar refeições` (`ph:list-bullets-duotone` no título da seção) repete o gesto e oferece setas para quem não arrasta, apagar com `Desfazer`, `Trazer de volta` e `Nova refeição`.
   - **Refeição apagada:** some de todos os dias, menos dos que têm alimentos nela, para o total do dia não mudar. Sempre resta ao menos uma refeição.
4. **Gráficos Profissionais (Data Visualization Real — Zero Gráfico Genérico de IA):**
   - Curva de tendência de peso (SVG suave + área degradê + linha tracejada da meta + eixo Y + ponto anotado).
   - Colunas finas de aderência calórica com linha de referência de meta (`2.000 kcal`) e valores diretos acima das barras.
   - Barra empilhada proporcional 100% para distribuição de macros.
5. **Visor de Scanner em Tela Cheia:**
   - Feed da câmera edge-to-edge com mira minimalista e controles inferiores em **vidro escuro translúcido** (**Lanterna** e **Digitar código**).
6. **Iconografia Humana (Phosphor Duotone + Fill — [ICONS.md](../ICONS.md)):**
   - Zero ícones wireframe finos/genéricos (`Lucide`). Todos os ícones de produto usam **Phosphor Duotone** (camada base `0.2` + contorno/corpo sólido arredondado) e **Phosphor Fill** na aba ativa da Tab Bar.
   - Refeições recebem badges tonais suaves (*Soft Tinted*) para reconhecimento instantâneo sem poluição visual.

---

## 5. Movimento & Microinterações (60 fps)

Seguindo `animation-performance` e `top-design`:
- **Propriedades permitidas:** exclusivamente `transform` e `opacity` (nunca `transition: all`, nunca animar `height`, `padding` ou `backdrop-filter`).
- **Fundo Ambiental Travado (`06 · Halos Orbitais · Refração Glass`):** `AmbientBackdrop.svelte` posicionado em camada fixa (`z-index: 0`, `contain: strict`, `pointer-events: none`) com 3 halos radiais OKLCH girando suavemente (`16s linear`) e respirando (`7.4s cubic-bezier(0.37, 0, 0.63, 1)`) via `transform`/`opacity` puros (sem `filter: blur()`), otimizado para refratar através da Tab Bar Liquid Glass e dos modais centrais, omitido durante o Scanner de câmera e estático sob `prefers-reduced-motion: reduce`.
- **Curva padrão Apple Spring-like:** `cubic-bezier(0.22, 1, 0.36, 1)` (`220ms`–`280ms` para sheets/aberturas; `140ms` para feedback de toque `scale(0.97)`).
- **Respeito obrigatório:** `@media (prefers-reduced-motion: reduce)` zera deslocamentos mantendo feedback instantâneo.
- **Undo em vez de modais de confirmação irritantes:** ao apagar um alimento do diário, exibe um toast flutuante em vidro acima da Tab Bar (`"Removido do almoço"` + botão `"Desfazer"` por 5s).

---

## 6. Arquitetura de Telas (Mapa UX — Zero Telas Emboladas)

Cada tela tem **1 objetivo principal óbvio** (Heurística #8 de Nielsen + Lei #1 de Krug):

| Tela | Objetivo Principal | Blocos Máximos Visíveis |
| :--- | :--- | :--- |
| **1. Dieta (Home)** | Saber quanto resta comer hoje e lançar em 2 toques | `Hoje`: seletor de data → Resumo kcal + 3 macros → Lista de refeições → Água. `Evolução`: período → calorias → nutrientes |
| **2. Buscar Alimentos** | Achar ou criar alimento em < 3s | Campo de busca glass (com atalho scanner) → Pílulas de filtro (Todos, TACO, Favoritos, Recentes, Meus) → Lista limpa com `+` rápido → Botão criar alimento |
| **3. Scanner EAN** | Ler código de barras e lançar produto | Câmera edge-to-edge → Mira limpa → Controles glass (Lanterna / Digitar) → Sheet do produto ou cadastro rápido |
| **4. Corpo** | Ver o resultado da Dieta e do Treino | Período → Peso atual com curva e `Registrar peso` → IMC e Meta → Histórico de pesagens → Marcos |
| **Primeira configuração** | Montar o plano da pessoa | Passo X de Y → uma pergunta por tela (sobre você, corpo com IMC, objetivo, peso desejado, rotina, treinos, experiência, equipamentos) → `Seu plano está pronto` com meta diária e IMC → 1 CTA `Continuar`, no fim `Salvar e começar` |
| **Sem conta** | Mostrar o valor antes do cadastro | Barra só com `Treino` e `Perfil`. `Perfil`: um convite único com o que a conta libera → `Simular IMC e calorias`, `Tema`, `Privacidade e dados` |
| **5. Perfil & Metas** | Calibrar TMB/TDEE, preferências e tema | Resumo de meta ativa → Calculadora TMB/TDEE (Mifflin-St Jeor) → Toggle exercício na meta + Tema Claro/Escuro/Auto → Conta & Sync Offline |
