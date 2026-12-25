# GrandFit — Plano Mestre de Implementação (`docs/PLAN.md`)

> **Status:** Pronto para aprovação e início da execução  
> **Contratos Travados:** [AGENTS.md](../AGENTS.md) · [docs/DESIGN.md](./DESIGN.md) · [ICONS.md](../ICONS.md) · [docs/funcionalidades.md](./funcionalidades.md) · [docs/system-design.md](./system-design.md) · `grandfit.pen`  
> **Rastreamento Obrigatório:** [CHECKLIST.md](../CHECKLIST.md)

---

## 1. Estratégia de Construção

Vamos construir o **GrandFit** em **fases incrementais testáveis** priorizando as **26 funções do MVP (Fases 1 a 7)** antes das **9 funções de evolução (Fase 8)**, seguindo rigorosamente:
- **Design & Fluxo 100% travados** conforme `grandfit.pen` e [AGENTS.md](../AGENTS.md) (nenhuma tela, botão ou fluxo será alterado sem autorização explícita).
- **68 skills obrigatórias** consultadas por domínio antes de criar ou editar código.
- **Portões de verificação reais** ao fim de cada fase (`cargo clippy -- -D warnings`, `cargo test`, `pnpm check`, orçamento de bundle `< 65 KB` gzip, Playwright mobile + axe-core WCAG AA).
- **Atualização obrigatória do [CHECKLIST.md](../CHECKLIST.md)** a cada entrega concluída.

---

## 2. Estrutura do Repositório

```text
grand-fit/
├── AGENTS.md                   # Regras obrigatórias (Skills + Trava Design/Fluxo + Checklist)
├── CLAUDE.md                   # Ponteiro obrigatório para AGENTS.md
├── CHECKLIST.md                # Checklist mestre [x]/[ ] de tarefas e issues
├── ICONS.md                    # Spec travada da família ilustrada do GrandFit
├── compose.yaml                # Postgres 17 + Meilisearch v1.13 + API Rust
├── compose.override.yaml       # Override local de desenvolvimento
├── .env.example                # Variáveis de ambiente documentadas (sem segredos)
├── docs/
│   ├── funcionalidades.md      # 35 funções aprovadas (F01–F35)
│   ├── system-design.md        # Arquitetura, DDL 14 tabelas, API, Offline Sync
│   ├── DESIGN.md               # Design System Verde Vivo & Limão · Apple Glass iOS
│   └── PLAN.md                 # Este plano mestre
├── backend/                    # Monólito Modular Rust (Axum + Tokio + SQLx)
│   ├── Cargo.toml
│   ├── Dockerfile              # Multi-stage enxuto (non-root)
│   ├── migrations/             # Migrações SQLx (0001_initial_schema.sql, ...)
│   ├── data/                   # Seed TACO/TBCA + medidas caseiras + catálogo MET
│   └── src/
│       ├── main.rs
│       ├── app.rs              # Router Axum + middlewares + estado compartilhado
│       ├── config.rs           # Config tipada via env
│       ├── error.rs            # AppError + envelope JSON unificado
│       ├── idempotency.rs      # Motor atômico Idempotency-Key
│       └── modules/
│           ├── auth/           # Register, Login, Refresh rotation, Argon2id, JWT
│           ├── profile/        # Biométricos, TMB/TDEE Mifflin-St Jeor, metas
│           ├── foods/          # Busca Meilisearch + fallback pg_trgm, favoritos, custom
│           ├── off_client/     # Open Food Facts cache-aside (Semaphore + timeout 3s)
│           ├── search_indexer/ # Worker search_index_outbox -> Meilisearch
│           ├── diary/          # Refeições, snapshot nutricional, soft delete
│           ├── water/          # Hidratação diária
│           ├── exercises/      # Catálogo MET + lançamento manual
│           ├── weights/        # Peso, média móvel 7d, IMC
│           ├── analytics/      # Resumos agregados 7d / 30d / 90d
│           └── sync/           # Batch offline idempotente
└── frontend/                   # PWA Svelte 5 + Vite + Tailwind CSS v4
    ├── package.json
    ├── vite.config.ts          # Tailwind v4 + vite-plugin-pwa (Workbox)
    ├── index.html              # viewport-fit=cover + anti-FOUC tema Claro/Escuro
    ├── e2e/                    # Testes Playwright Mobile (iOS 390px + Android 360px)
    └── src/
        ├── styles/tokens.css   # Tokens OKLCH Claro/Escuro + Apple Liquid Glass + safe areas
        ├── lib/
        │   ├── api/            # Cliente HTTP tipado + refresh automático
        │   ├── db/             # IndexedDB local-first + sync_outbox + UUIDv7
        │   ├── state/          # Stores reativos Svelte 5 Runes (.svelte.ts)
        │   ├── scanner/        # Lazy dynamic import: BarcodeDetector + zxing-wasm Worker
        │   ├── icons/          # SVGs inline da família ilustrada do GrandFit (ICONS.md)
        │   └── components/     # FloatingTabBar, GlassModalSheet, MealSummaryRow, SVG Charts...
        └── routes/             # Telas travadas: Diário, Buscar, Scanner, Progresso, Perfil, Cadastrar
```

---

## 3. Fases de Execução & Entregáveis

### Fase 1 — Infraestrutura, Monorepo & Banco de Dados (`T-101`–`T-107`)
- **Objetivo:** ambiente reproduzível em 1 comando (`docker compose up -d`) com PostgreSQL 17, Meilisearch v1.13, migrações SQLx rodando e base TACO/TBCA + exercícios MET carregada e indexada.
- **Skills obrigatórias:** `docker-compose-patterns`, `postgresql-table-design`, `supabase-postgres-best-practices`, `database-migrations`, `rust-best-practices`.
- **Portão de saída:** Postgres e Meilisearch `healthy`, `GET /health/ready` retornando `200`, índice `foods_br` respondendo `"acai"` → `"Açaí"` em `< 30 ms`.

### Fase 2 — Backend Rust Core: Auth, Perfil & Catálogo de Alimentos (`T-201`–`T-208`)
- **Objetivo:** fechar o núcleo de contas (`F32`), cálculo TMB/TDEE (`F23`–`F26`) e busca/EAN de alimentos (`F07`–`F11`, `F15`–`F17`).
- **Skills obrigatórias:** `rust-best-practices`, `rust-async-patterns`, `api-and-interface-design`, `security-best-practices`, `rust-testing`.
- **Portão de saída:** testes de integração Rust cobrindo rotação/revogação de refresh token, cálculo TMB/TDEE, isolamento multi-tenant na busca e cache-aside do Open Food Facts; `cargo clippy --all-targets -- -D warnings` limpo.

### Fase 3 — Backend Rust Operacional: Diário, Água, Exercícios, Peso, Analytics & Sync (`T-301`–`T-307`)
- **Objetivo:** entregar 100% das rotas operacionais do MVP (`F01`–`F05`, `F20`–`F22`, `F27`, `F29`, `F33`) com snapshot nutricional imutável e `Idempotency-Key` atômico no Postgres.
- **Skills obrigatórias:** `rust-best-practices`, `rust-async-patterns`, `rust-testing`, `postgresql-table-design`, `api-and-interface-design`.
- **Portão de saída:** `POST /api/v1/sync/batch` testado sob retries concorrentes com garantia de zero duplicatas (`409`/`422`/replay exato) e todos os testes do backend passando.

### Fase 4 — Frontend PWA Shell, Tokens OKLCH, Ícones & IndexedDB (`T-401`–`T-407`)
- **Objetivo:** montar a base ultraleve em Svelte 5 + Tailwind v4 com visual **Verde Vivo & Limão · Apple Liquid Glass**, kit de ícones inline da **família ilustrada do GrandFit**, safe areas reais e armazenamento local-first no `IndexedDB`.
- **Skills obrigatórias:** `svelte5-best-practices`, `svelte-core-bestpractices`, `svelte-code-writer`, `tailwind-4-docs`, `tailwind-design-system`, `design-tokens`, `oklch-skill`, `safe-area-handling`, `pwa-development`, `apple-design`, `liquid-glass-design`, `emil-design-eng`, `animation-performance`.
- **Portão de saída:** app shell carregando em `< 16 ms` do IndexedDB, alternância Claro/Escuro sem flash, Manifesto PWA instalável e bundle base bem abaixo do teto de `65 KB` gzip.

### Fase 5 — Frontend Telas Core MVP (`01`–`07` Fiel ao `grandfit.pen`) (`T-501`–`T-509`)
- **Objetivo:** implementar todas as telas e modais travados no `grandfit.pen`, conectados de ponta a ponta à camada local-first + API Rust:
  - `01 · Diário` (Hero anel + 3 macros, Refeições limpas com `+` direto, blocos `Água +250 ml` e `Exercício + Treino`).
  - `02 · Modal da Refeição` (pop-up Glass com edição de porção/medidas caseiras e **1 único CTA `+ Adicionar alimento`**).
  - `03 · Buscar & Adicionar` (seletor `Almoço ⌄`, busca com **`Escanear` integrado**, filtros e rodapé **`Não encontrou? + Criar alimento`**).
  - `05 · Progresso & Gráficos` (`+ Registrar peso`, Segmented `7 dias | 30 dias | 90 dias`, 3 gráficos SVG leves).
  - `06 · Perfil & Metas` (`Meta diária` + `Editar`, grupos `Metas e rotina` e `App e dados`).
  - `07 · Cadastrar` (`Cancelar | Cadastrar | [Almoço ⌄]`, scan inline no código de barras, **1 único CTA `Salvar e adicionar`**).
  - Onboarding guiado + Login/Cadastro (`F24`, `F32`) e Sheet de edição de porção (`F05`).
- **Skills obrigatórias:** todas as skills de UI/UX/IA/Apple HIG/Svelte 5 travadas em [AGENTS.md](../AGENTS.md).
- **Portão de saída:** fluxo completo funcionando no navegador mobile (390×844 e 360×800) nos modos Claro e Escuro com fidelidade total ao `grandfit.pen`.

### Fase 6 — Scanner de Código de Barras & Sincronização Offline Real (`T-601`–`T-605`)
- **Objetivo:** ativar leitura real pela câmera (`BarcodeDetector` nativo + `zxing-wasm` lazy em Web Worker para iOS Safari), controles `Lanterna | Digitar código` na zona do polegar, porção inline + **1 único CTA (`+ Adicionar ao almoço`)**, cadastro guiado quando não encontrado (`F16`) e drenagem real da fila offline `sync_outbox` (`F33`).
- **Skills obrigatórias:** `pwa-development`, `web-perf`, `mobile-ux-optimizer`, `apple-design`.
- **Portão de saída:** scanner só carrega WASM ao abrir câmera, libera câmera imediatamente ao fechar, e lançamentos feitos offline sincronizam ao reconectar sem duplicar itens.

### Fase 7 — Qualidade, Segurança, Performance & E2E Mobile (`T-701`–`T-706`)
- **Objetivo:** endurecer o MVP para produção real em celulares antigos iOS e Android.
- **Skills obrigatórias:** `web-perf`, `performance-optimization`, `accessibility`, `web-quality-audit`, `design-review`, `rust-review`, `security-best-practices`, `playwright-best-practices`, `docker-build-strategies`.
- **Portão de saída:**
  - JS inicial `< 65 KB` gzip (`pnpm build`).
  - Zero violações críticas/sérias no `axe-core` (WCAG 2.2 AA Claro/Escuro) e alvos `>= 44px`.
  - Suíte E2E Playwright mobile + `cargo test` + `cargo clippy -- -D warnings` 100% verdes.
  - Dockerfiles multi-stage de produção validados.

### Fase 8 — Evolução Pós-MVP (9 Funções da Fase 2: `T-801`–`T-807`)
- **Objetivo:** entregar produtividade avançada e retenção sem inflar o app: cópia de refeição/duplicação (`F06`), selo e reporte comunitário (`F12`), receitas por porção (`F18`), combos 1 toque (`F19`), medidas corporais (`F28`), streak/insights reais (`F30`–`F31`) e exportação/exclusão LGPD (`F35`).

---

## 4. Riscos Técnicos & Mitigações Previstas

| Risco | Mitigação no Plano |
| :--- | :--- |
| **Bundle pesado no iOS/Android antigo** | Zero libs de gráfico (SVG puro), ícones próprios inline, `zxing-wasm` via `dynamic import()` em Web Worker apenas ao tocar em `Escanear`. |
| **Fonte TACO/TBCA com dados inconsistentes (`ISS-002`)** | Script de normalização + validação estrita (`kcal <= 950/100g`, valores não-negativos) antes de gerar o seed SQL/JSON. |
| **Duplicação de registros no 4G instável** | `Idempotency-Key` gerado uma vez no `IndexedDB` + `PRIMARY KEY (user_id, key)` atômico no PostgreSQL. |
| **Queda ou lentidão do Open Food Facts** | Cache-aside no Postgres + `Semaphore(10)` + timeout 3s + fallback imediato para `07 · Cadastrar` com código preenchido. |
| **Desvio visual ou regressão de fluxo por futuros agentes** | Trava inegociável em [AGENTS.md](../AGENTS.md) + revisão obrigatória contra `grandfit.pen` e [CHECKLIST.md](../CHECKLIST.md). |
