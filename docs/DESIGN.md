# GrandFit — Design System (`DESIGN.md`)

> **Direção Visual Aprovada:** **Verde Vivo & Limão · Apple Glass iOS** (aprovada em 2026-12-25; antes, Cobalto & Giz)  
> **Iconografia Aprovada:** **Família ilustrada do GrandFit** — especificação completa em [ICONS.md](../ICONS.md)  
> **Tema Padrão:** Automático do sistema (`prefers-color-scheme`) com alternância manual persistida (`[data-theme="light" | "dark"]`)  
> **Referência Funcional:** [docs/funcionalidades.md](./funcionalidades.md) · **Arquitetura:** [docs/system-design.md](./system-design.md)

---

## 1. Atmosfera & Filosofia Visual

O **GrandFit** combina a precisão editorial da paleta **Verde Vivo & Limão** com a fisicalidade óptica do **Apple Glass iOS (Liquid Glass / iOS HIG)**:

- **Clareza, Deferência e Profundidade (Apple HIG):** o conteúdo nutricional (calorias, macros e refeições) vive em uma camada limpa, nítida e de altíssimo contraste; os controles de navegação, sheets, cabeçalho colapsável e HUD do scanner flutuam **acima** do conteúdo como lâminas de vidro translúcido com borda especular.
- **Vidro inteligente (e rápido em celulares antigos):** o efeito *Liquid Glass* (`backdrop-filter: blur(18px) saturate(180%)`) é aplicado **exclusivamente em camadas flutuantes/chrome** (Tab Bar flutuante, Sticky Header, Bottom Sheets, pílulas de ação e controles da câmera) — **nunca** em dezenas de itens de lista rolando simultaneamente. O resultado entrega 100% do visual Apple iOS mantendo **60 fps** em celulares mais modestos.
- **Zero estética de "vibe coding / template de IA":** sem fundos roxos neon atrás do vidro, sem cards idênticos empilhados, sem emojis na UI, sem badges pastel decorativos e sem barras "arco-íris". A hierarquia funciona primeiro em escala de cinza (tipografia tabular + espaço negativo) e recebe um único acento autoral em **verde vivo**.

---

## 2. Sistema de Cores (OKLCH — Claro & Escuro)

Regra de proporção **60–30–10** (60% superfície limpa, 30% vidro/estrutura hairline, 10% verde vivo + sinais de macro contidos). Todos os pares texto/fundo atendem **WCAG AA ≥ 4.5:1** e **APCA |Lc| ≥ 60**.

### 2.1 Tokens Semânticos (Tailwind CSS v4 `@theme` + CSS Variables)

| Token Semântico | Modo Claro (Verde Vivo & Limão) | Modo Escuro (Mata & Vidro) | Papel Funcional |
| :--- | :--- | :--- | :--- |
| `--bg-canvas` | `oklch(0.976 0.005 160)` | `oklch(0.138 0.012 165)` | Fundo base da tela atrás dos halos orbitais |
| `--ambient-halo-1` | `oklch(0.8 0.22 143 / 0.2)` | `oklch(0.7 0.2 146 / 0.3)` | Halo orbital principal (verde) |
| `--ambient-halo-2` | `oklch(0.858 0.216 126 / 0.2)` | `oklch(0.8 0.2 126 / 0.18)` | Halo orbital secundário (limão) |
| `--ambient-halo-3` | `oklch(0.76 0.138 180 / 0.15)` | `oklch(0.7 0.124 185 / 0.2)` | Halo orbital terciário (turquesa) |
| `--bg-surface` | `oklch(0.996 0.002 160)` | `oklch(0.192 0.014 165)` | Superfície elevada sólida (grupos iOS e blocos de dados) |
| `--bg-well` | `oklch(0.932 0.008 160)` | `oklch(0.25 0.016 165)` | Trilhos de progresso, campos e fundos rebaixados |
| `--bg-stage` | `oklch(0.932 0.008 160)` | `oklch(0.42 0.018 165)` | Fundo das demonstrações dos exercícios; mais claro no escuro para a bermuda, o cabelo e as anilhas pretas aparecerem |
| `--glass-bg` | `oklch(0.99 0.004 160 / 0.8)` | `oklch(0.22 0.014 165 / 0.78)` | Lâmina principal de vidro (Tab Bar, Header, Bottom Sheet) |
| `--glass-bg-strong` | `oklch(0.992 0.003 160 / 0.94)` | `oklch(0.195 0.013 165 / 0.93)` | Vidro denso para sheets sobre texto denso |
| `--glass-border` | `oklch(1 0 0 / 0.8)` | `oklch(1 0 0 / 0.14)` | Borda especular do vidro |
| `--glass-stroke` | `oklch(0.18 0.015 165 / 0.09)` | `oklch(1 0 0 / 0.1)` | Contorno externo sutil |
| `--ink-primary` | `oklch(0.175 0.016 165)` | `oklch(0.955 0.004 165)` | Texto principal e números grandes |
| `--ink-secondary` | `oklch(0.45 0.018 160)` | `oklch(0.74 0.014 165)` | Subtítulos, descrições e rótulos |
| `--ink-tertiary` | `oklch(0.482 0.014 160)` | `oklch(0.665 0.014 165)` | Placeholders, unidades e divisores suaves |
| `--line-hairline` | `oklch(0.895 0.008 160)` | `oklch(0.287 0.016 165)` | Separadores finos entre linhas |
| `--accent` | `oklch(0.475 0.132 150)` | `oklch(0.83 0.22 146)` | **Verde da marca em texto, ícone, linha e aba ativa.** Nunca é fundo de botão no modo claro |
| `--accent-fill` | `oklch(0.81 0.215 147)` | `oklch(0.83 0.22 146)` | **Verde vivo: fundo de botão principal e de item escolhido**, sempre com `--on-accent` por cima |
| `--on-accent` | `oklch(0.17 0.04 150)` | `oklch(0.17 0.04 150)` | Texto e ícone sobre `--accent-fill` (escuro nos dois modos; branco não dá leitura) |
| `--accent-soft` | `oklch(0.94 0.06 148)` | `oklch(0.29 0.06 150)` | Cápsula da aba ativa e fundo suave de ícone |
| `--toggle-on` | `oklch(0.6 0.166 150)` | `oklch(0.6 0.166 150)` | Trilho da chave ligada (botão branco por cima) |
| `--ring-1` | `oklch(0.58 0.154 152)` | `oklch(0.76 0.2 152)` | Início do degradê da marca (anel de calorias e linhas de evolução) |
| `--ring-2` | `oklch(0.67 0.2 145)` | `oklch(0.84 0.22 143)` | Meio do degradê |
| `--ring-3` | `oklch(0.75 0.202 130)` | `oklch(0.88 0.22 126)` | Fim do degradê (limão) |
| `--macro-protein` | `oklch(0.475 0.132 150)` | `oklch(0.83 0.22 146)` | Proteína |
| `--macro-carb` | `oklch(0.51 0.132 246)` | `oklch(0.72 0.154 246)` | Carboidrato (azul) |
| `--macro-fat` | `oklch(0.53 0.114 105)` | `oklch(0.88 0.19 108)` | Gordura (limão queimado) |
| `--signal-water` | `oklch(0.49 0.086 210)` | `oklch(0.78 0.13 205)` | Hidratação (ciano) |
| `--signal-water-soft` | `oklch(0.948 0.024 205)` | `oklch(0.25 0.045 210)` | Fundo suave da água |
| `--signal-exercise` | `oklch(0.51 0.132 246)` | `oklch(0.72 0.154 246)` | Exercício e energia gasta (azul) |
| `--signal-exercise-soft` | `oklch(0.945 0.03 238)` | `oklch(0.28 0.05 245)` | Fundo suave do exercício |
| `--signal-success` | `oklch(0.475 0.132 150)` | `oklch(0.83 0.22 146)` | Concluído, na meta, conquistado e verificado (verde) |
| `--signal-success-soft` | `oklch(0.94 0.06 148)` | `oklch(0.29 0.06 150)` | Fundo suave de concluído |
| `--signal-fire` | `oklch(0.49 0.145 40)` | `oklch(0.74 0.135 45)` | Chama de dias seguidos |
| `--signal-over` | `oklch(0.49 0.18 24)` | `oklch(0.71 0.16 24)` | Meta excedida e ação destrutiva |
| `--meal-breakfast` | `oklch(0.538 0.13 68)` | `oklch(0.78 0.125 76)` | Café da manhã, favorito e atenção (âmbar) |
| `--meal-lunch` | `oklch(0.475 0.132 150)` | `oklch(0.83 0.22 146)` | Almoço |
| `--meal-snacks` | `oklch(0.5 0.086 195)` | `oklch(0.78 0.13 195)` | Lanches (verde-água) |
| `--meal-dinner` | `oklch(0.47 0.095 274)` | `oklch(0.74 0.095 274)` | Jantar (índigo) |
| `--muscle-primary` | `oklch(0.56 0.185 148)` | `oklch(0.79 0.235 146)` | Músculo principal no mapa: **o mesmo verde das demonstrações dos exercícios** |
| `--muscle-support` | `oklch(0.655 0.095 158)` | `oklch(0.56 0.085 155)` | Músculo de apoio no mapa |

> **Fonte da verdade:** `frontend/src/styles/tokens.css`. Depois de mudar uma cor: `python3 scripts/android_visual.py` (leva para o Android) e `python3 scripts/contraste.py` (confere a leitura de todos os pares; a Esteira reprova se faltar contraste). Ícones instaláveis: `python3 scripts/icones_app.py`.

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
   - O botão discreto **`Buscar`** (`magnifying-glass`) e o **`Calendário mensal`** (`calendar-dots`) ficam no canto superior direito da `Dieta`; o **Scanner de código de barras** segue integrado na borda direita da barra de busca da tela de **Buscar & Adicionar**.
   - A aba **`Treino`** (`barbell`) concentra fichas, biblioteca animada WebP, execução ao vivo e sincroniza automaticamente o gasto calórico na `Dieta`. A força (1RM) e o volume ficam na **`Evolução`** da própria aba.
   - **Chave `Hoje | Evolução`** (`Dieta` e `Treino`): Segmented Control sobre `--bg-well`. O período `7 | 30 | 90 dias` usa a versão discreta (`--bg-surface` + `--accent-soft`), para as duas fileiras não parecerem a mesma coisa.
2. **Faixa Semanal + Hero Calórico com Anel Óptico & Telemetria:**
   - Faixa de dias da semana (`Seg`–`Dom`) com indicador de aderência por dia.
   - Anel óptico fino de calorias (`restantes` no centro) ladeado por `Consumido`, `Meta` e `Exercício`, acompanhado dos 3 medidores de macro (`Proteína`, `Carbo`, `Gordura`) com % e gramas.
3. **Refeições Limpas (`02 · Minimalismo Apple Health`) + Pop-up / Modal Apple Glass da Refeição:**
   - Na `Dieta`, quando a refeição está **vazia**, exibe uma única linha limpa com ícone `#07 Comida Real` + título + botão `+` (zero texto repetitivo `"Toque para registrar"` e zero `0 kcal` morto). Assim que há alimentos lançados, expande para 2 linhas com resumo curto + calorias reais + botão `+` — **nunca** lista corrida inline de alimentos truncada.
   - Tocar na refeição abre um **Pop-up / Modal Apple Glass** organizado com os itens adicionados (porção, kcal, edição) e **uma única ação primária clara (`+ Adicionar alimento`)**, que abre o fluxo unificado de busca + scanner.
   - **Ordem livre:** segurar uma refeição (`320 ms`) e arrastar muda a ordem na própria `Dieta`. A janela `Organizar refeições` (`list-bullets` no título da seção) repete o gesto e oferece setas para quem não arrasta, apagar com `Desfazer`, `Trazer de volta` e `Nova refeição`.
   - **Refeição apagada:** some de todos os dias, menos dos que têm alimentos nela, para o total do dia não mudar. Sempre resta ao menos uma refeição.
4. **Gráficos Profissionais (Data Visualization Real — Zero Gráfico Genérico de IA):**
   - Curva de tendência de peso (SVG suave + área degradê + linha tracejada da meta + eixo Y + ponto anotado).
   - Colunas finas de aderência calórica com linha de referência de meta (`2.000 kcal`) e valores diretos acima das barras.
   - Barra empilhada proporcional 100% para distribuição de macros.
5. **Visor de Scanner em Tela Cheia:**
   - Feed da câmera edge-to-edge com mira minimalista e controles inferiores em **vidro escuro translúcido** (**Lanterna** e **Digitar código**).
6. **Iconografia Humana (família ilustrada do GrandFit — [ICONS.md](../ICONS.md)):**
   - Zero ícones wireframe finos/genéricos (`Lucide`). Todos os ícones de produto são desenhos próprios, cheios e planos, em verde e limão, com outra cor só quando ela é do assunto (água, fogo, prêmio).
   - Refeições ficam sobre fundo neutro (`--bg-well`), com o prato em cores naturais.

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
