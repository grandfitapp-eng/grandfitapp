# GrandFit — System Design

> **Referência funcional:** [docs/funcionalidades.md](./funcionalidades.md) (`F01`–`F35`)  
> **Identidade visual & UI:** [docs/DESIGN.md](./DESIGN.md) (Direção **Verde Vivo & Limão**)  
> **Stack:** Svelte 5 + Vite + Tailwind CSS v4 + PWA (`frontend/`) · Rust + Axum + Tokio + SQLx + PostgreSQL 17 + Meilisearch (`backend/`)

---

## 1. Requisitos, Restrições & Estimativa de Capacidade

### 1.1 Requisitos Funcionais (Escopo F01–F35)
- **Fase 1 — MVP (26 funções):** Diário alimentar (`F01`–`F05`), busca tolerante a acentos/typos com base TACO/TBCA + cache Open Food Facts (`F07`–`F11`), scanner EAN na câmera (`F13`–`F16`), alimentos próprios (`F17`), água e exercícios (`F20`–`F23`), onboarding e metas TMB/TDEE + peso (`F24`–`F27`), gráficos leves em SVG (`F29`), Auth JWT (`F32`), Offline-First `IndexedDB` (`F33`), PWA (`F34`) e Tema Claro/Escuro (`F35`).
- **Fase 2 — Evolução (9 funções):** Cópia/duplicação/undo (`F06`), reporte comunitário (`F12`), receitas compostas (`F18`), combos/refeições salvas (`F19`), medidas corporais (`F28`), streak (`F30`), insights (`F31`), exportação/exclusão LGPD (`F35`).

### 1.2 Requisitos Não-Funcionais (SLAs & Restrições)
| Métrica | Meta | Justificativa |
| :--- | :--- | :--- |
| **Bundle inicial JS (gzip)** | `< 65 KB` | Fluidez em celulares Android antigos / 3G–4G |
| **Latência de busca (p95)** | `< 80 ms` (Meilisearch `< 25 ms`) | Sensação instantânea ao digitar alimentos |
| **Leitura local no diário (p95)** | `< 16 ms` (`IndexedDB` local-first) | Abertura e lançamento sem espera de rede |
| **Lookup EAN em cache (p95)** | `< 60 ms` (OFF fallback `< 900 ms`) | Scanner ágil no supermercado |
| **Disponibilidade da API** | `99.9%` (~8,7 h/ano) | Operação contínua + offline-first absorve quedas |
| **Consistência** | Forte no Postgres; eventual com idempotência no sync offline | Nunca duplicar lançamentos em retries de 4G |

### 1.3 Estimativa de Capacidade (*Back-of-the-Envelope*)
Cenário inicial planejado para **50.000 usuários ativos diários (DAU)** (escala facilmente para 500k+ verticalmente no Rust + Postgres):
- **QPS médio:** `50.000 DAU × 25 ações/dia ÷ 86.400 s ≈ 15 QPS` (pico 5× no almoço/jantar: **~75–120 QPS**). Uma única instância Axum/Tokio (2 vCPU, 1 GB RAM) sustenta > 5.000 QPS com folga.
- **Armazenamento de alimentos:** ~5.000 itens TACO/TBCA + ~250.000 produtos cacheados do Open Food Facts + comunidade ≈ `255k × 1,5 KB ≈ 380 MB` no Postgres e `~180 MB` de RAM no Meilisearch.
- **Diário alimentar (1 ano a 50k DAU):** `50.000 × 8 itens/dia × 365 × 200 B ≈ 29 GB/ano` — cabe confortavelmente em PostgreSQL single-node com índices compostos e particionamento anual futuro se passar de 100M linhas.

---

## 2. Arquitetura de Alto Nível

```mermaid
flowchart TB
    subgraph Client["PWA Mobile — iOS & Android (Svelte 5 + Vite)"]
        UI["Telas Mobile (Verde Vivo & Limão)"]
        IDB["IndexedDB (Cache + Outbox Sync)"]
        SW["Service Worker (Workbox)"]
        SCAN["Scanner Worker (BarcodeDetector / zxing-wasm lazy)"]
        UI <--> IDB
        UI --> SCAN
        UI <--> SW
    end

    CDN["Edge / Reverse Proxy (Caddy ou Cloudflare — TLS, Brotli, Rate Limit)"]

    subgraph Backend["Backend Monólito Modular (Rust · Axum + Tokio)"]
        API["HTTP API /api/v1 (Auth, Diary, Foods, Sync, Metrics)"]
        SYNCW["Indexer Task (Postgres → Meilisearch Outbox)"]
        OFFC["Open Food Facts Client (Timeout 3s + Semaphore + Validation)"]
    end

    PG[("PostgreSQL 17 (Fonte da Verdade · SQLx)")]
    MEILI[("Meilisearch (Busca Instantânea PT-BR)")]
    OFF["Open Food Facts API (Externo · Não Confiável)"]

    Client -->|"HTTPS + JWT + Idempotency-Key"| CDN
    CDN --> API
    API <--> PG
    API -->|"Busca full-text"| MEILI
    API -->|"EAN miss (cache-aside)"| OFFC
    OFFC -->|"Fetch sanitizado"| OFF
    PG -->|"Outbox eventos"| SYNCW
    SYNCW -->|"Upsert docs"| MEILI
```

### Por que Monólito Modular em Rust (e não Microsserviços)?
- **Baixíssima latência e custo de VPS:** um único binário Rust (~20–40 MB RAM em repouso) elimina overhead de rede entre serviços e simplifica transações ACID.
- **Fronteiras limpas por módulo (`backend/src/modules/`):** `auth`, `users`, `foods`, `diary`, `hydration`, `exercises`, `weights`, `sync`, `off_client` — fácil de extrair workers no futuro se algum gargalo isolado surgir.

---

## 3. Modelagem do Banco de Dados (PostgreSQL 17)

Aplicando `postgresql-table-design`, `supabase-postgres-best-practices` e `security-best-practices`:
- **IDs públicos opacos:** `UUID` (`gen_random_uuid()` / UUIDv7 na aplicação) em todas as entidades expostas via API — evita enumeração de recursos.
- **Tipos estritos:** `TEXT` com `CHECK (length(col) <= n)` (nunca `VARCHAR`), `TIMESTAMPTZ` (nunca `TIMESTAMP`), `NUMERIC(8,2)` para gramas/calorias/macros exatos (evita erro de ponto flutuante), `DATE` para dia civil do diário no fuso do usuário.
- **Índices explícitos em TODAS as Foreign Keys** (PostgreSQL não indexa FKs automaticamente).
- **`UNIQUE NULLS NOT DISTINCT`** onde unicidade com `NULL` for desejada, ou índice parcial `WHERE barcode IS NOT NULL` para códigos EAN únicos.

### 3.1 Entidades Principais (DDL Base)

```sql
-- Extensões
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- 1. Usuários & Sessões (F24, F32, F35)
CREATE TABLE users (
    id                UUID PRIMARY KEY,
    email             TEXT NOT NULL CHECK (length(email) <= 254),
    password_hash     TEXT NOT NULL, -- Argon2id
    display_name      TEXT NOT NULL CHECK (length(display_name) <= 80),
    timezone          TEXT NOT NULL DEFAULT 'America/Sao_Paulo',
    theme_preference  TEXT NOT NULL DEFAULT 'system' CHECK (theme_preference IN ('system','light','dark')),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at        TIMESTAMPTZ
);
CREATE UNIQUE INDEX users_email_lower_uidx ON users (LOWER(email)) WHERE deleted_at IS NULL;

CREATE TABLE refresh_tokens (
    id                UUID PRIMARY KEY,
    user_id           UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    family_id         UUID NOT NULL, -- Detecção de reuso/roubo de token
    token_hash        TEXT NOT NULL UNIQUE, -- SHA-256 do refresh token
    expires_at        TIMESTAMPTZ NOT NULL,
    revoked_at        TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX refresh_tokens_user_idx ON refresh_tokens (user_id);
CREATE INDEX refresh_tokens_family_idx ON refresh_tokens (family_id);

-- 2. Perfil Biométrico & Metas (F24, F25, F26, F23)
CREATE TABLE user_profiles (
    user_id               UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    sex                   TEXT NOT NULL CHECK (sex IN ('male','female')),
    birth_date            DATE NOT NULL,
    height_cm             NUMERIC(5,1) NOT NULL CHECK (height_cm BETWEEN 100 AND 250),
    activity_level        TEXT NOT NULL CHECK (activity_level IN ('sedentary','light','moderate','active','very_active')),
    goal_type             TEXT NOT NULL CHECK (goal_type IN ('lose','maintain','gain')),
    target_weight_kg      NUMERIC(5,2) CHECK (target_weight_kg BETWEEN 30 AND 300),
    daily_kcal_target     INTEGER NOT NULL CHECK (daily_kcal_target BETWEEN 1000 AND 8000),
    protein_g_target      NUMERIC(6,1) NOT NULL CHECK (protein_g_target >= 0),
    carbs_g_target        NUMERIC(6,1) NOT NULL CHECK (carbs_g_target >= 0),
    fat_g_target          NUMERIC(6,1) NOT NULL CHECK (fat_g_target >= 0),
    water_ml_target       INTEGER NOT NULL DEFAULT 2500 CHECK (water_ml_target BETWEEN 500 AND 10000),
    add_exercise_to_goal  BOOLEAN NOT NULL DEFAULT false,
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 3. Catálogo Unificado de Alimentos (F08, F09, F12, F16, F17)
CREATE TABLE foods (
    id                 UUID PRIMARY KEY,
    source             TEXT NOT NULL CHECK (source IN ('taco','tbca','openfoodfacts','community','private')),
    external_id        TEXT, -- Código TACO/TBCA ou OFF id
    barcode            TEXT CHECK (barcode ~ '^[0-9]{8,14}$'),
    name               TEXT NOT NULL CHECK (length(name) <= 160),
    brand              TEXT CHECK (length(brand) <= 100),
    category           TEXT CHECK (length(category) <= 80),
    -- Valores normalizados SEMPRE por 100g ou 100ml (evita drift de cálculo)
    base_unit          TEXT NOT NULL DEFAULT 'g' CHECK (base_unit IN ('g','ml')),
    kcal_per_100       NUMERIC(7,2) NOT NULL CHECK (kcal_per_100 >= 0),
    protein_per_100    NUMERIC(6,2) NOT NULL CHECK (protein_per_100 >= 0),
    carbs_per_100      NUMERIC(6,2) NOT NULL CHECK (carbs_per_100 >= 0),
    fat_per_100        NUMERIC(6,2) NOT NULL CHECK (fat_per_100 >= 0),
    fiber_per_100      NUMERIC(6,2) NOT NULL DEFAULT 0 CHECK (fiber_per_100 >= 0),
    sodium_mg_per_100  NUMERIC(7,2) NOT NULL DEFAULT 0 CHECK (sodium_mg_per_100 >= 0),
    is_verified        BOOLEAN NOT NULL DEFAULT false,
    created_by         UUID REFERENCES users(id) ON DELETE SET NULL,
    popularity_score   INTEGER NOT NULL DEFAULT 0,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX foods_barcode_public_uidx ON foods (barcode) WHERE barcode IS NOT NULL AND source <> 'private';
CREATE INDEX foods_created_by_idx ON foods (created_by) WHERE created_by IS NOT NULL;
CREATE INDEX foods_source_idx ON foods (source);
CREATE INDEX foods_name_trgm_idx ON foods USING GIN (name gin_trgm_ops); -- Fallback caso Meilisearch indisponível

-- 4. Medidas Caseiras Brasileiras & Porções (F05)
CREATE TABLE food_servings (
    id              UUID PRIMARY KEY,
    food_id         UUID NOT NULL REFERENCES foods(id) ON DELETE CASCADE,
    label           TEXT NOT NULL CHECK (length(label) <= 60), -- ex: '1 colher de sopa', '1 unidade média', '1 fatia'
    amount_in_base  NUMERIC(7,2) NOT NULL CHECK (amount_in_base > 0), -- gramas ou ml equivalentes
    is_default      BOOLEAN NOT NULL DEFAULT false
);
CREATE INDEX food_servings_food_idx ON food_servings (food_id);

-- 5. Favoritos & Frequência Pessoal (F10, F11)
CREATE TABLE user_food_preferences (
    user_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    food_id        UUID NOT NULL REFERENCES foods(id) ON DELETE CASCADE,
    is_favorite    BOOLEAN NOT NULL DEFAULT false,
    use_count      INTEGER NOT NULL DEFAULT 0,
    last_used_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, food_id)
);
CREATE INDEX user_food_prefs_recent_idx ON user_food_preferences (user_id, last_used_at DESC);

-- 6. Refeições Customizáveis & Diário Alimentar (F01, F02, F03, F04, F05)
CREATE TABLE user_meal_slots (
    id          UUID PRIMARY KEY,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name        TEXT NOT NULL CHECK (length(name) <= 40), -- Café da manhã, Almoço, Jantar, Lanches...
    sort_order  SMALLINT NOT NULL DEFAULT 0,
    is_archived BOOLEAN NOT NULL DEFAULT false
);
CREATE INDEX user_meal_slots_user_idx ON user_meal_slots (user_id, sort_order);

CREATE TABLE diary_entries (
    id                UUID PRIMARY KEY,
    user_id           UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    log_date          DATE NOT NULL,
    meal_slot_id      UUID NOT NULL REFERENCES user_meal_slots(id) ON DELETE RESTRICT,
    food_id           UUID REFERENCES foods(id) ON DELETE SET NULL,
    -- Snapshot nutricional congelado no momento do registro (alterar o alimento depois não corrompe o histórico!)
    food_name_snap    TEXT NOT NULL CHECK (length(food_name_snap) <= 160),
    serving_label     TEXT NOT NULL CHECK (length(serving_label) <= 60),
    quantity          NUMERIC(7,2) NOT NULL CHECK (quantity > 0),
    grams_total       NUMERIC(7,2) NOT NULL CHECK (grams_total > 0),
    kcal              NUMERIC(7,2) NOT NULL CHECK (kcal >= 0),
    protein_g         NUMERIC(6,2) NOT NULL CHECK (protein_g >= 0),
    carbs_g           NUMERIC(6,2) NOT NULL CHECK (carbs_g >= 0),
    fat_g             NUMERIC(6,2) NOT NULL CHECK (fat_g >= 0),
    fiber_g           NUMERIC(6,2) NOT NULL DEFAULT 0,
    sodium_mg         NUMERIC(7,2) NOT NULL DEFAULT 0,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at        TIMESTAMPTZ -- Soft delete permite Undo (F06) e sync offline limpo
);
CREATE INDEX diary_entries_user_date_idx ON diary_entries (user_id, log_date) WHERE deleted_at IS NULL;
CREATE INDEX diary_entries_meal_slot_idx ON diary_entries (meal_slot_id);
CREATE INDEX diary_entries_food_idx ON diary_entries (food_id) WHERE food_id IS NOT NULL;

-- 7. Hidratação, Exercícios & Peso (F20, F21, F22, F27, F28)
CREATE TABLE water_logs (
    id          UUID PRIMARY KEY,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    log_date    DATE NOT NULL,
    amount_ml   INTEGER NOT NULL CHECK (amount_ml BETWEEN -5000 AND 5000),
    logged_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX water_logs_user_date_idx ON water_logs (user_id, log_date);

CREATE TABLE exercise_logs (
    id            UUID PRIMARY KEY,
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    log_date      DATE NOT NULL,
    activity_name TEXT NOT NULL CHECK (length(activity_name) <= 80),
    met_value     NUMERIC(4,2),
    duration_min  SMALLINT CHECK (duration_min BETWEEN 1 AND 1440),
    kcal_burned   INTEGER NOT NULL CHECK (kcal_burned BETWEEN 1 AND 6000),
    source        TEXT NOT NULL DEFAULT 'met' CHECK (source IN ('met','manual')),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at    TIMESTAMPTZ
);
CREATE INDEX exercise_logs_user_date_idx ON exercise_logs (user_id, log_date) WHERE deleted_at IS NULL;

CREATE TABLE weight_logs (
    id            UUID PRIMARY KEY,
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    log_date      DATE NOT NULL,
    weight_kg     NUMERIC(5,2) NOT NULL CHECK (weight_kg BETWEEN 25 AND 350),
    waist_cm      NUMERIC(5,1), -- Fase 2 (F28)
    body_fat_pct  NUMERIC(4,1), -- Fase 2 (F28)
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id, log_date)
);
CREATE INDEX weight_logs_user_date_desc_idx ON weight_logs (user_id, log_date DESC);

-- 8. Receitas & Combos — Fase 2 (F18, F19)
CREATE TABLE user_recipes (
    id             UUID PRIMARY KEY,
    user_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind           TEXT NOT NULL CHECK (kind IN ('recipe','combo')),
    name           TEXT NOT NULL CHECK (length(name) <= 120),
    servings_yield NUMERIC(5,2) NOT NULL DEFAULT 1 CHECK (servings_yield > 0),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX user_recipes_user_idx ON user_recipes (user_id);

CREATE TABLE user_recipe_items (
    id          UUID PRIMARY KEY,
    recipe_id   UUID NOT NULL REFERENCES user_recipes(id) ON DELETE CASCADE,
    food_id     UUID NOT NULL REFERENCES foods(id) ON DELETE RESTRICT,
    grams_total NUMERIC(7,2) NOT NULL CHECK (grams_total > 0)
);
CREATE INDEX user_recipe_items_recipe_idx ON user_recipe_items (recipe_id);
CREATE INDEX user_recipe_items_food_idx ON user_recipe_items (food_id);

-- 9. Idempotência & Outbox de Indexação (Sync Offline + Meilisearch)
CREATE TABLE idempotency_keys (
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    key           TEXT NOT NULL CHECK (length(key) <= 128),
    request_hash  TEXT NOT NULL,
    state         TEXT NOT NULL CHECK (state IN ('in_progress','succeeded')),
    status_code   SMALLINT,
    response_body JSONB,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at    TIMESTAMPTZ NOT NULL DEFAULT (now() + INTERVAL '14 days'),
    PRIMARY KEY (user_id, key)
);

CREATE TABLE search_index_outbox (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    food_id     UUID NOT NULL,
    operation   TEXT NOT NULL CHECK (operation IN ('upsert','delete')),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    processed_at TIMESTAMPTZ
);
CREATE INDEX search_outbox_pending_idx ON search_index_outbox (id) WHERE processed_at IS NULL;
```

> **Decisão crítica de domínio:** `diary_entries` guarda o **snapshot nutricional** (`kcal`, `protein_g`, `carbs_g`, `fat_g`, `food_name_snap`). Se a tabela de um produto mudar no futuro, os dias anteriores do usuário permanecem 100% íntegros.

---

## 4. Arquitetura de Busca (Meilisearch + Fallback PostgreSQL)

### 4.1 Índice `foods_br` no Meilisearch
- **Campos pesquisáveis (por ordem de peso):** `["name", "brand", "barcode", "category"]`
- **Campos filtráveis:** `["source", "is_verified", "created_by", "barcode"]`
- **Campos ordenáveis:** `["popularity_score", "kcal_per_100"]`
- **Regras de ranking:** `["words", "typo", "proximity", "attribute", "sort", "exactness", "popularity_score:desc"]`
- **Tolerância a typos & PT-BR:** Meilisearch normaliza acentos nativamente (`acai` → `Açaí`, `feijao` → `Feijão`, `pao frances` → `Pão francês`) e suporta sinônimos brasileiros customizados (`"aipim" ↔ "mandioca" ↔ "macaxeira"`, `"mexerica" ↔ "tangerina" ↔ "bergamota"`, `"frango" ↔ "peito de frango"`).
- **Segurança multi-tenant na busca:** a API Rust SEMPRE injeta o filtro server-side `(source != 'private' OR created_by = '<user_id>')` — nunca confia em filtros vindos do cliente.

### 4.2 Fluxo de Cache-Aside com Open Food Facts (F09, F15, F16)
1. Usuário escaneia código `7891000100103`.
2. `GET /api/v1/foods/barcode/7891000100103` busca primeiro no PostgreSQL (`foods_barcode_public_uidx` — `< 5 ms`).
3. **Cache miss:** o backend adquire uma permissão de um `tokio::sync::Semaphore` (máx. 10 requests simultâneas ao OFF) e chama a API v2 do Open Food Facts com timeout rígido de **3 segundos** e `User-Agent` oficial do GrandFit.
4. **Validação estrita de fonte externa (não confiável):** verifica tipos numéricos, rejeita valores absurdos (`kcal > 950/100g` ou negativos), higieniza strings, extrai porção padrão e faz `INSERT ... ON CONFLICT (barcode) DO NOTHING` no Postgres + enfileira no `search_index_outbox` para o Meilisearch.
5. Se não existir no OFF, retorna `404` com `{ code: "BARCODE_NOT_FOUND" }` → frontend abre imediatamente o fluxo guiado de cadastro (`F16`) já com o código EAN preenchido.

---

## 5. Contratos da API REST (`/api/v1`)

Seguindo `api-and-interface-design` e `security-best-practices`:
- **Envelope de erro único em toda API:**
  ```json
  {
    "error": {
      "code": "VALIDATION_ERROR",
      "message": "Informe uma quantidade maior que zero.",
      "details": { "field": "gramsTotal" }
    }
  }
  ```
- **Autenticação:** `Authorization: Bearer <JWT 15 min>` + cookie `HttpOnly; SameSite=Lax; Path=/api/v1/auth` com Refresh Token de 30 dias (rotacionado a cada uso; reuso de token revogado invalida toda a `family_id`, exceto a repetição em até 60 s enquanto o token novo não foi usado, para respostas perdidas na rede). Flag `COOKIE_SECURE=true` em produção TLS.
- **Idempotência obrigatória em mutações:** toda criação/sync envia `Idempotency-Key` (UUID gerado **uma vez** na intenção do cliente no IndexedDB). Inserido atomicamente via `PRIMARY KEY (user_id, key)`; payload divergente com mesma chave retorna `422 IDEMPOTENCY_KEY_REUSED`; requisição concorrente em andamento retorna `409 Conflict`.

### 5.1 Mapa de Endpoints

| Domínio | Método & Rota | Função |
| :--- | :--- | :--- |
| **Saúde** | `GET /health/live` · `GET /health/ready` | Liveness do processo e readiness (Postgres + Meilisearch) |
| **Auth** | `POST /api/v1/auth/register`, `/login`, `/refresh`, `/logout` | Conta, JWT 15m + Refresh rotativo (`F32`) |
| **Perfil** | `GET /api/v1/profile`, `PATCH /api/v1/profile` | Dados biométricos, cálculo TMB/TDEE e metas (`F24`–`F26`, `F23`) |
| **Alimentos** | `GET /api/v1/foods/search?q=&filter=&page=&pageSize=` | Busca Meilisearch + boost pessoal (`F07`, `F10`) |
| **Alimentos** | `GET /api/v1/foods/barcode/:ean` | Lookup local + cache-aside Open Food Facts (`F09`, `F15`) |
| **Alimentos** | `GET /api/v1/foods/recent`, `/favorites` | Recentes e favoritos para cache offline (`F11`) |
| **Alimentos** | `POST /api/v1/foods` · `POST /api/v1/foods/:id/favorite` | Cadastro de alimento próprio/comunidade e favoritar (`F16`, `F17`) |
| **Diário** | `GET /api/v1/diary?date=YYYY-MM-DD` | Dia completo: resumo kcal/macros, refeições, água e exercícios (`F01`–`F04`) |
| **Diário** | `POST /api/v1/diary/entries` · `PATCH /:id` · `DELETE /:id` | Lançar, ajustar porção e remover (soft delete + undo) (`F05`, `F06`) |
| **Água** | `POST /api/v1/water` | Registrar incremento rápido (`+200`, `+300`, `+500 ml`) (`F20`) |
| **Exercícios** | `GET /api/v1/exercises/catalog` · `POST /api/v1/exercises` · `DELETE /:id` | Biblioteca MET + lançamento manual (`F21`, `F22`) |
| **Peso** | `GET /api/v1/weights?days=90` · `PUT /api/v1/weights/:date` | Histórico, média móvel 7d e IMC (`F27`, `F28`) |
| **Progresso** | `GET /api/v1/analytics/summary?range=7d\|30d` | Dados agregados leves para gráficos SVG (`F29`–`F31`) |
| **Sync** | `POST /api/v1/sync/batch` | Drena fila offline do `IndexedDB` de forma idempotente (`F33`) |
| **LGPD** | `GET /api/v1/account/export` · `DELETE /api/v1/account` | Exportação JSON/CSV e exclusão definitiva (`F35`) |

---

## 6. Arquitetura Offline-First (PWA + IndexedDB)

O diário do GrandFit opera em modo **Local-First**:
1. **Leitura instantânea:** ao abrir o app, a UI renderiza imediatamente do `IndexedDB` (`diary_days`, `foods_cache`, `profile`, `weights`) em `< 16 ms`, sem esperar rede.
2. **Escrita otimista com Outbox:** ao adicionar um alimento, água ou peso:
   - Gera `id` (UUIDv7) e `idempotencyKey` no cliente.
   - Salva localmente no `IndexedDB` e atualiza os Svelte 5 Runes instantaneamente.
   - Enfileira a mutação em `sync_outbox` (`status: 'pending'`).
3. **Sincronização resiliente:**
   - Se online, dispara envio imediato (`POST /api/v1/sync/batch`).
   - Se offline ou falhar (4G na academia/mercado), retenta automaticamente nos eventos `online`, `visibilitychange` e backoff exponencial — com **garantia de zero duplicatas** graças ao `Idempotency-Key` no Postgres.
4. **Estratégias Workbox (`vite-plugin-pwa`):**
   - App Shell (HTML, JS, CSS, fontes subsetted): **Precache (Cache First)**.
   - Binário `zxing-wasm` do scanner: **Cache First sob demanda** (só baixa na primeira vez que o usuário abre o scanner; zero custo no carregamento inicial!).
   - Rotas `/api/v1/*`: **Network First** com fallback controlado pelo store `IndexedDB` (evita cache HTTP stale misturado com dados autenticados).

---

## 7. Pipeline do Scanner de Código de Barras (iOS + Android)

```mermaid
flowchart LR
    OPEN["Usuário toca em Escanear"] --> LAZY["Dynamic import() do módulo scanner"]
    LAZY --> CAM["getUserMedia(facingMode: environment, 720p)"]
    CAM --> DET{"BarcodeDetector nativo?"}
    DET -->|Sim - Android Chrome| NATIVE["BarcodeDetector (EAN-13/8, UPC)"]
    DET -->|Não - iOS Safari| WASM["Web Worker + zxing-wasm"]
    NATIVE --> DEBOUNCE["Confirma 2 leituras iguais (evita falso positivo)"]
    WASM --> DEBOUNCE
    DEBOUNCE --> LOOKUP["1. Cache IndexedDB → 2. API /foods/barcode/:ean"]
    LOOKUP -->|Encontrado| SHEET["Bottom Sheet nutricional (2 toques para salvar)"]
    LOOKUP -->|Não encontrado| CREATE["Formulário rápido com EAN pré-preenchido (F16)"]
```

- **Proteção para celulares antigos:** captura limitada a `1280×720` @ `10 fps` de análise (não 60 fps), ROI centralizada no visor de leitura, liberação imediata de todas as `MediaStreamTrack` ao fechar o modal para zerar consumo de bateria e RAM.
- **Fallback sempre visível:** botão de **Digitar código** e **Lanterna** (`applyConstraints({ advanced: [{ torch: true }] })` quando suportado).

---

## 8. Infraestrutura, Docker, Observabilidade & Escala

### 8.1 Compose Canônico (`compose.yaml` + `compose.override.yaml`)
Seguindo `docker-compose-patterns`:
- Serviços com tags fixas (nunca `latest`): `postgres:17-alpine`, `getmeili/meilisearch:v1.13`, `api` (imagem multi-stage Rust slim/distroless com sidecar de healthcheck se distroless).
- `healthcheck` obrigatório (`pg_isready`, `/health` do Meilisearch) e `depends_on: condition: service_healthy`.
- Volumes nomeados (`pg_data`, `meili_data`) e segredos exclusivamente via `.env` (ignorado no Git).

### 8.2 Segurança, Observabilidade & Deploy
- **Rate Limiting:** Token bucket por IP nas rotas de auth (`10 req/min`) e por `user_id` na API geral (`120 req/min`), retornando `429` + `Retry-After`.
- **Observabilidade:** `tracing` em JSON estruturado no Rust (correlação por `x-request-id`), métricas Prometheus (`/metrics` interno: latência p50/p95, taxa de cache hit/miss no Open Food Facts, tamanho da fila `search_index_outbox`).
- **Backups & DR:** `pg_dump` diário automatizado + WAL archiving (RPO ≤ 1 h, RTO ≤ 15 min); Meilisearch é 100% reconstruível a partir do PostgreSQL (`foods` é a fonte da verdade).
- **Caminho de escala futura:** 1) Vertical no Postgres/Rust (cobre até ~200k+ DAU) → 2) Read replica do Postgres para analytics/relatórios → 3) Redis cache-aside para top-1000 alimentos mais buscados → 4) Particionamento por `RANGE (log_date)` em `diary_entries` acima de 100M linhas.
