# GrandFit — Especificação de Iconografia (`ICONS.md`)

> **Família Aprovada:**
> - **Refeições (Diário, Seletor e Modal):** **#07 Comida Real (Flat-Craft)** via `MealIcon.svelte` (`viewBox="0 0 32 32"`, formas geométricas planas autorais sem emojis nem IDs duplicados) — escolhido pelo usuário em 2026-12-16 para trazer calor humano e conexão imediata com alimentação real.
> - **Navegação, Utilidades & Ações:** **Phosphor Duotone (`ph:*-duotone`) + Phosphor Fill (`ph:*-fill`)** (Direção #05 — Editorial Orgânico), harmonizando com **Cobalto & Giz · Apple Liquid Glass iOS**.

---

## 1. Regras de Construção & Hierarquia
- **ViewBox padrão:** `0 0 256 256` (geometria vetorial oficial Phosphor).
- **Camadas Duotone:**
  - Camada base translúcida (`opacity: 0.2`) trazendo volume e calor humano sem poluir.
  - Camada principal sólida (`fill="currentColor"`, `opacity: 1.0`) com terminais arredondados e peso óptico calmo.
- **Estados na Tab Bar (Apple HIG):**
  - **Aba ativa:** variante **Fill** (`ph:*-fill`) em `--accent` (`#1954EE` claro / `#5C8FFF` escuro) sobre cápsula `--accent-soft`.
  - **Aba inativa:** variante **Duotone** (`ph:*-duotone`) em `--ink-secondary` (`#586278` claro / `#97A2B8` escuro).
- **Tiles de Refeição (`#07 Comida Real · Flat-Craft` — `MealIcon.svelte`, `viewBox="0 0 32 32"`):**
  - Container neutro limpo (`w-10 h-10 rounded-[13px]`, `background: var(--bg-well)` + hairline sutil) destacando as cores naturais de comida tanto no Claro quanto no Escuro (substituindo os quadrados escuros monocromáticos anteriores).
  - **Café da manhã (`breakfast`):** caneca de cerâmica creme quente (`#EAE0CF` / `#C9B79B`) com café espresso (`#7C441B`), pires suave e vapor âmbar (`#E29A3F`).
  - **Almoço (`lunch`):** tigela cobalto (`#2F6DF2`) com arroz (`#F8FAFC` / `#CBD5E1`), proteína grelhada (`#E89B4A`), folha verde (`#2DBE83`) e tomate (`#E05A47`).
  - **Lanches (`snacks`):** maçã fresca (`#E6534E`), folha verde (`#2DB97E`), cabinho madeira (`#8A5A32`) e brilho sutil no topo esquerdo.
  - **Jantar (`dinner`):** tigela índigo (`#5856B8`) com caldo dourado (`#F2B050`), detalhe cremoso e vapor lilás (`#9D9AF2`).
  - **Refeição personalizada (`custom`):** bowl terracota (`#D9822B`) com folhas e grãos.
  - **Regra técnica (`draw-icons`):** zero `<defs>`, `<mask>`, `<clipPath>` ou `<filter>` com IDs repetíveis; 100% inline SVG leve (`< 0,6 KB` gzip).

---

## 2. Mapa Oficial de Metáforas

| Função na UI | Ícone Phosphor (Padrão) | Ícone Ativo / Alternativo | Tamanho |
| :--- | :--- | :--- | :---: |
| **Aba Diário** | `ph:calendar-blank-duotone` | `ph:calendar-blank-fill` | `20px` |
| **Aba Treino** | `ph:barbell-duotone` | `ph:barbell-fill` | `20px` |
| **Aba Progresso** | `ph:chart-line-up-duotone` | `ph:chart-line-up-fill` | `20px` |
| **Aba Perfil** | `ph:user-duotone` | `ph:user-fill` | `20px` |
| **Treino / Execução** | `ph:timer-duotone`, `ph:play-fill`, `ph:pause-fill` | `ph:lightning-duotone`, `ph:arrows-clockwise-duotone` | `16–20px` |
| **Fichas / Ferramentas** | `ph:list-bullets-duotone`, `ph:arrows-left-right-duotone`, `ph:calculator-duotone` | `ph:note-pencil-duotone`, `ph:link-simple-duotone`, `ph:caret-up-bold` | `16–18px` |
| **Busca (Topo Diário)** | `ph:magnifying-glass-duotone` | `ph:magnifying-glass-fill` | `19px` |
| **Calendário Mensal** | `ph:calendar-dots-duotone` | — | `19px` |
| **Multi-seleção** | `ph:square-duotone` | `ph:check-square-duotone` | `20px` |
| **Histórico de busca** | `ph:clock-counter-clockwise-duotone` | — | `15px` |
| **Lembretes / Marcos** | `ph:bell-duotone`, `ph:trophy-duotone` | `ph:medal-duotone` | `18px` |
| **Comunidade / Álbum** | `ph:users-three-duotone`, `ph:images-duotone`, `ph:camera-duotone` | `ph:heart-fill`, `ph:chat-circle-duotone` | `18px` |
| **Instalar PWA** | `ph:device-mobile-duotone` | — | `18px` |
| **Café da manhã** | `MealIcon` (`breakfast` · Comida Real) | — | `30px` (`20px` seletor) |
| **Almoço** | `MealIcon` (`lunch` · Comida Real) | — | `30px` (`20px` seletor) |
| **Lanches** | `MealIcon` (`snacks` · Comida Real) | — | `30px` (`20px` seletor) |
| **Jantar** | `MealIcon` (`dinner` · Comida Real) | — | `30px` (`20px` seletor) |
| **Refeição custom** | `MealIcon` (`custom` · Comida Real) | — | `30px` (`20px` seletor) |
| **Scanner EAN** | `ph:barcode-duotone` | — | `20px` |
| **Hidratação** | `ph:drop-duotone` | — | `19px` |
| **Streak / Fogo** | `ph:fire-duotone` | — | `16px` |
| **Sync Offline** | `ph:cloud-check-duotone` | — | `16px` |
| **Lanterna (Scanner)** | `ph:flashlight-duotone` | — | `19px` |
| **Digitar EAN** | `ph:keyboard-duotone` | — | `17px` |
| **Renomear refeição** | `ph:note-pencil-duotone` | — | `15–16px` |
| **Organizar refeições** | `ph:list-bullets-duotone`, `ph:caret-up-bold`, `ph:caret-down-bold`, `ph:trash-duotone` | — | `14–17px` |
| **Editar porção** | `ph:sliders-horizontal-duotone` | — | `16px` |
| **Autenticação & Segurança** | `ph:envelope-simple-duotone`, `ph:lock-key-duotone` | `ph:check-circle-duotone` | `18–20px` |
| **Ações estruturais** | `ph:plus-bold`, `ph:x-bold`, `ph:caret-right-bold` | — | `14–16px` |

---

## 3. Decisões Travadas
- **Por que `Phosphor Duotone` em vez de `Lucide`?** Lucide usa traço fino monocromático uniforme que dá cara genérica de template web/IA; Phosphor Duotone combina traço humano calmo com preenchimento interno de 20% que harmoniza com superfícies *Apple Liquid Glass* tanto no Claro quanto no Escuro.
- **No Frontend Svelte 5:** renderizar como componentes SVG inline (`currentColor`) leves sem carregar pacotes gigantes de ícones inteiros no bundle.
