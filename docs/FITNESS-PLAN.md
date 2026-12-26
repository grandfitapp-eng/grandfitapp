# GrandFit — Plano Completo do Módulo de Treino Fitness (`docs/FITNESS-PLAN.md`)

> **Status:** Proposta para aprovação do usuário (zero alteração em `frontend/` ou `backend/` até aprovação explícita)  
> **Identidade Visual Preservada:** **Verde Vivo & Limão · Apple Liquid Glass iOS** ([DESIGN.md](./DESIGN.md)), fundo orbital `06 · Halos Orbitais`, modais Pop-up Variante 1 (`26px`, `blur(12px)`), ícones da **família ilustrada do GrandFit** ([ICONS.md](../ICONS.md)).  
> **Skills Aplicadas no Desenho:** `information-architecture`, `navigation-patterns`, `gestalt-ui-organisation`, `laws-of-ux`, `progressive-disclosure`, `user-flow-diagram`, `apple-design`, `ios-hig-design`, `liquid-glass-design`, `better-writing`, `better-ui`, `better-interface`, `empty-state`, `ui-density`, `system-design`, `postgresql-table-design`, `supabase-postgres-best-practices`, `api-and-interface-design`, `web-perf`, `pwa-development`, `animation-performance`.

---

## 1. Arquitetura de Informação — Como Organizar Alimentação × Treino

O maior risco ao juntar **Diário Alimentar** e **Treino de Musculação/Fitness** no mesmo app é criar um Frankenstein confuso, misturando listas de comida com séries/cargas ou escondendo o treino atrás de 3 toques.

Seguindo **Apple HIG (`tab-bars.md`)**, **Gestalt (*Common Region* / *One card, one subject*)** e **Lei de Fitts/Hick (`laws-of-ux`)**, avaliamos 3 modelos:

| Opção | Estrutura de Navegação | Prós | Contras | Veredito |
| :--- | :--- | :--- | :--- | :---: |
| **Opção A *(Recomendada)*** | **Tab Bar Liquid Glass com 4 abas puras:** `Diário · Treino · Progresso · Perfil` | 1 toque para abrir Alimentação ou Treino na academia (mão suada, descanso de 60s); respeita Apple HIG (3–5 abas raiz de 1 palavra); zero mistura de domínios; `Diário` continua focado 100% em comida/calorias/água e recebe o gasto do treino automaticamente. | Altera a trava atual de 3 → 4 abas na Tab Bar (requer sua aprovação explícita). | **Melhor UX (Apple Fitness + MacroFactor)** |
| **Opção B** | **Mantém 3 abas (`Diário · Progresso · Perfil`)** + Segmented Control no topo de `Hoje`: `Alimentação \| Treino` | Preserva 3 abas na barra inferior. | Exige 1 toque extra toda vez para alternar; mistura dois modos mentais diferentes dentro da mesma aba; esconde Biblioteca/Fichas atrás do dia. | Alternativa viável se quiser manter estritamente 3 abas |
| **Opção C** | **Mantém 3 abas** + módulo Treino aberto apenas pelo card `Exercício` no rodapé do `Diário` | Nenhuma mudança no chrome global. | Exige rolar o `Diário` inteiro até o fim antes de treinar; ruim para quem treina 4–6×/semana. | Não recomendada para módulo completo |

### Ponte Automática Alimentação ↔ Treino (Sem Duplicidade)
- **No `Diário` (Alimentação):** nada vira planilha de academia. O bloco `Exercício` no rodapé continua enxuto e **recebe automaticamente** cada treino concluído na aba `Treino` (ex.: `Treino A · Peito & Tríceps · 310 kcal`), alimentando o anel calórico caso `"Somar exercícios à meta diária"` esteja ligado. O botão `+ Treino` no `Diário` continua funcionando para registrar cardio avulso (caminhada, corrida, bike) ou saltar direto para o treino do dia.
- **Na aba `Treino`:** 100% dedicada à rotina física (Iniciar treino de hoje em 1 toque, Minhas Fichas, Biblioteca de Exercícios com animações, Histórico de sessões).
- **Na aba `Progresso`:** ganha uma 4ª sub-visão limpa no Segmented Control existente: **`Calorias | Peso | Força | Nutrientes`** — mantendo todas as métricas de evolução no mesmo lar conceitual (*Gestalt Common Region*).
- **Na aba `Perfil`:** ganha em `Metas e rotina` o item **`Equipamentos e treino`** (academia completa, só halteres em casa, sem equipamentos, unidade `kg/lb`, tempo padrão de descanso).

---

## 2. Mapa de Telas & Fluxo Linear Único

```text
Tab Bar Liquid Glass (4 abas puras: Diário · Treino · Progresso · Perfil)
├── 01 · Diário (Alimentação, Água & resumo automático do treino concluído)
├── 10 · Treino (Hub)
│   ├── Card Hero "Treino de hoje" → 1 CTA primário: "Iniciar treino"
│   ├── Acesso rápido: "Biblioteca de exercícios" (topo direito, ícone + rótulo limpo)
│   ├── Minhas fichas (ex.: Treino A · Peito & Tríceps, Treino B · Costas & Bíceps, Casa Sem Equipamento)
│   └── Histórico recente (últimos treinos concluídos com volume e duração)
│
├── 11 · Biblioteca de Exercícios (com animações em loop)
│   ├── Busca PT-BR tolerante a acento e apelidos ("supino", "agacho", "puxada")
│   ├── Filtros combináveis: Músculo × Equipamento (Sem equipamento | Halteres | Barra | Máquinas | Polia | Elástico)
│   ├── Lista com miniatura animada (WebP) + grupo muscular + equipamento
│   └── 11b · Pop-up Detalhe do Exercício (animação grande + pausa/velocidade + Mapa Muscular SVG + Passo a passo + Erros comuns + "Adicionar à ficha")
│
├── 12 · Execução de Treino ao Vivo (Active Workout — Tela dedicada, Tab Bar oculta)
│   ├── Topo: Minimizar / Nome do Treino + Cronômetro / CTA único "Finalizar"
│   ├── Banner flutuante Liquid Glass do Timer de Descanso (-15s | 01:15 | +15s | Pular)
│   ├── Cards por exercício (toque na miniatura abre animação instantânea sem sair do treino!)
│   │   └── Tabela tátil de séries: Série (Normal/Aquec./Drop/Falha) | Anterior | kg | Reps | ✓
│   ├── Ações contextuais por exercício: Substituir (máquina ocupada!) | Calculadora de anilhas | Nota técnica
│   └── 14 · Resumo Pós-Treino (Duração, Volume total kg, PRs batidos, Calorias lançadas no Diário + Compartilhar no Jornal)
│
├── 13 · Montar / Editar Ficha (Treino Completo)
│   ├── Criar do zero OU importar modelos prontos PT-BR (Casa sem equipamentos, Halteres, ABC, Upper/Lower, PPL)
│   ├── Adicionar exercícios da Biblioteca, reordenar, configurar séries/reps/descanso e superséries (Bi-set)
│   └── 1 CTA primário: "Salvar ficha"
│
├── 05 · Progresso → Calorias | Peso | Força (Volume semanal, 1RM estimado, PRs) | Nutrientes
└── 06 · Perfil → Equipamentos disponíveis, descanso padrão, som/vibração do timer
```

---

## 3. Catálogo de Funcionalidades (`W01`–`W32` — 32 Funções)

### Bloco 1 — MVP Profissional de Treino (20 Funcionalidades)

| ID | Função | Descrição Objetiva |
| :---: | :--- | :--- |
| **W01** | **Catálogo PT-BR completo (`600–800+` exercícios)** | Exercícios traduzidos e revisados em PT-BR com apelidos reais de academia brasileira (`supino`, `puxada frente`, `stiff`, `agachamento búlgaro`, `elevação pélvica`). |
| **W02** | **Filtro por Equipamento real** | `Sem equipamento (Peso corporal)`, `Halteres`, `Barra`, `Máquinas`, `Polia / Cabo`, `Kettlebell`, `Elástico / Mini-band`, `Banco / Barra fixa`. |
| **W03** | **Filtro por Grupo Muscular** | `Peito`, `Costas`, `Quadríceps`, `Posterior & Glúteos`, `Ombros`, `Bíceps`, `Tríceps`, `Core / Abdômen`, `Panturrilha`, `Cardio & Mobilidade`. |
| **W04** | **Demonstração animada (WebP / GIF loop)** | Animação em loop suave ensinando a execução do movimento, com controle de pausar e respeito automático a `prefers-reduced-motion`. |
| **W05** | **Mapa Muscular SVG (Cobalto & Celeste)** | Silhueta limpa frente/costas destacando músculos primários (Cobalto) e secundários (Celeste) recrutados no exercício. |
| **W06** | **Guia Técnico em PT-BR** | Passo a passo numerado (3–5 passos curtos), dica de respiração/postura e 2–3 erros comuns a evitar. |
| **W07** | **Exercícios personalizados do usuário** | Cadastrar exercício próprio (nome, grupo muscular, equipamento, notas) disponível em todas as fichas e no histórico. |
| **W08** | **Fichas prontas por perfil (Templates BR)** | 6 rotinas prontas em 1 toque: *Casa Sem Equipamentos (Full Body)*, *Só Halteres (A/B)*, *Iniciante Academia (Full Body)*, *Hipertrofia ABC*, *Upper/Lower 4×* e *Push/Pull/Legs 6×*. |
| **W09** | **Criador & Editor de Fichas Completas** | Montar treinos personalizados (ex.: `Treino A · Peito & Tríceps`), definir séries-alvo, faixa de reps (`8–12`), descanso padrão e reordenar exercícios. |
| **W10** | **Duplicar & organizar fichas por dias da semana** | Associar fichas aos dias (`Seg / Qua / Sex`) para o app sugerir automaticamente o **"Treino de hoje"** no topo da aba `Treino`. |
| **W11** | **Execução de Treino ao Vivo (Active Workout)** | Tela limpa e ergonômica (alvos `>= 44px`, teclado numérico `decimal`) com cronômetro real e persistência instantânea a cada série concluída. |
| **W12** | **Coluna "Anterior" (Sobrecarga Progressiva)** | Mostra lado a lado quanto você levantou na última sessão daquele exercício (`24 kg × 10`), facilitando progredir carga com segurança. |
| **W13** | **Timer de Descanso Automático Liquid Glass** | Dispara ao marcar `✓` na série (`60s` / `90s` / `120s` configurável por exercício) com controles `-15s / +15s / Pular`, vibração tátil e alerta sonoro opcional. |
| **W14** | **Tipos de Série (`Normal`, `Aquecimento`, `Drop`, `Falha`)** | Tag discreta na coluna da série; séries de aquecimento não distorcem volume efetivo nem PRs. |
| **W15** | **Substituir Exercício na Hora (Máquina Ocupada)** | 1 toque no menu do exercício sugere substitutos imediatos do mesmo grupo muscular (com filtro de equipamento). |
| **W16** | **Salvar Treino Completo + Detecção de PRs** | Ao finalizar, calcula duração, volume total (`kg`), séries válidas e destaca novos Recordes Pessoais (maior carga, maior 1RM estimado Epley, maior volume). |
| **W17** | **Integração Automática Treino → Diário Alimentar** | Registra automaticamente o gasto calórico estimado (MET ajustado por peso + duração efetiva) em `exercise_logs` vinculado à sessão (editável ou desativável). |
| **W18** | **Treino Livre (Sem Ficha Prévia)** | Iniciar sessão em branco e ir adicionando exercícios conforme treina, com opção ao final de **"Salvar como nova ficha"**. |
| **W19** | **100% Offline-First na Academia** | Sessão ativa, séries, cargas e animações dos exercícios das suas fichas funcionam sem sinal (subsolo de academia) em `IndexedDB` + fila idempotente `sync_outbox`. |
| **W20** | **Histórico de Treinos + Repetir Sessão** | Calendário/lista de treinos realizados com visualização detalhada de cada série e botão `Repetir treino`. |

### Bloco 2 — Evolução Pro (12 Funcionalidades · Fase 2)

| ID | Função | Descrição Objetiva |
| :---: | :--- | :--- |
| **W21** | **Sub-aba `Progresso > Força`** | Gráficos SVG puros (zero libs pesadas): evolução de 1RM/carga por exercício, volume semanal (séries válidas por grupo muscular com faixa ideal `10–20 séries/sem`). |
| **W22** | **Superséries / Bi-sets / Tri-sets** | Agrupar 2 ou 3 exercícios com barra conectora visual (Gestalt *Connectedness*) e timer disparando só ao fim do bloco. |
| **W23** | **Calculadora de Anilhas na Barra** | Informe a carga total (ex.: `80 kg`, barra `20 kg`) e veja visualmente quais anilhas colocar de cada lado (`20 + 10 kg`). |
| **W24** | **RPE / RIR (Esforço Percebido) opcional** | Campo progressivo discreto (`RPE 6–10` ou `RIR 0–4`) desativado por padrão para não poluir iniciantes. |
| **W25** | **Notas fixadas por exercício** | Lembrar altura do banco (`Banco furo 4`, `Polia posição 12`) exibidas sutilmente acima das séries toda vez que o exercício aparecer. |
| **W26** | **Exercícios por Tempo / Isometria & Distância** | Suporte nativo para `Prancha` (`mm:ss`), `Corda`, `Corrida/Bike` (`km + min`) e `Peso corporal + carga extra` (`Barra fixa +10 kg`). |
| **W27** | **Sugestão Inteligente de Sobrecarga** | Se você bateu o topo da faixa de reps em todas as séries válidas na sessão anterior, sugere discretamente `+2 kg` ou `+1 rep`. |
| **W28** | **Minimizar Treino Ativo (Pílula Flutuante)** | Consultar o `Diário` ou o `Perfil` sem perder o treino em andamento: uma cápsula discreta acima da Tab Bar mostra `Treino A · 28:14` e retorna em 1 toque. |
| **W29** | **Compartilhar Resumo do Treino no Jornal/Comunidade** | Card editorial limpo (duração, volume, PRs) enviável em 1 toque para `Meu Jornal` (privado por padrão). |
| **W30** | **Pré-cache Offline da Ficha ("Baixar animações")** | Botão opcional em cada ficha que guarda as animações WebP dos exercícios daquela rotina no Cache Storage do PWA (`< 1 MB` por ficha). |
| **W31** | **Favoritos & Equipamentos do Meu Perfil** | Filtrar automaticamente a biblioteca pelo que você tem em casa/academia (`Tenho: Halteres + Banco`). |
| **W32** | **Exportação LGPD ampliada** | Incluir fichas, sessões, séries e PRs no `JSON`/`CSV` de exportação da conta (`F35`). |

---

## 4. Estratégia Técnica de GIFs / Animações (Licença, VPS & Performance)

### 4.1 Comparativo Real de Fontes Pesquisadas

| Estratégia | Cobertura | Licença & Risco | Tamanho em Disco (800 ex.) | Recomendação |
| :--- | :--- | :--- | :---: | :---: |
| **1. `free-exercise-db` + Pipeline WebP Animado Local *(Recomendada MVP)*** | **800+ exercícios** (Máquinas, Halteres, Barra, Polia, Peso Corporal, Elástico, Kettlebell) | Metadados **The Unlicense (Domínio Público)**; imagens 2-quadros (`0.jpg`/`1.jpg`) convertidas via `ffmpeg/cwebp` em loops **WebP animado** `320×320` + fallback **Mapa Muscular SVG** próprio. *(Atenção: ao comercializar em escala, auditar/substituir fotos upstream por mídia própria ou licenciada.)* | **`~35–48 MB`** total (cabe com folga gigante no limite `< 3 GB` da VPS!) | **Ideal para lançar rápido, 100% grátis, sem limite de API e offline na academia** |
| **2. ExerciseDB / AscendAPI (GIFs 3D fluídos)** | **1.300+ exercícios** em GIF/WebP 3D super fluidos | Tier gratuito limitado a uso **não-comercial** + rate limit; uso comercial exige plano pago (RapidAPI / licença). | Via CDN sob demanda (ou cache autorizado) | **Plug-and-play no mesmo `media_url`** se você quiser contratar licença comercial para GIFs 3D depois |
| **3. `wger` (Open Source)** | ~400+ exercícios + SVGs anatômicos limpos | **CC-BY-SA 3.0** (exige atribuição + share-alike nos dados derivados). | `~25 MB` | Excelente referência para o **Mapa Muscular SVG** |

### 4.1.1 Atualização de 2026-12-24 — demonstrações próprias em 3D (decisão do usuário)

- **Só animações próprias, por etapas.** As fotos do `free-exercise-db` ficam em cada exercício até a animação dele estar conferida. Pacotes de terceiros foram descartados (licença, estilo misto ou desenho gerado por IA).
- **Origem:** corpo, esqueleto e pesos do MakeHuman (**CC0**), aparelhos modelados por código e movimentos escritos em `scripts/exercise_motion/moves*.py` (um arquivo por etapa ou grupo muscular). Sem crédito obrigatório e sem restrição de uso comercial.
- **Identidade:** boneco neutro com bermuda, fundo transparente (temas claro e escuro), músculo principal no azul do GrandFit e auxiliares em azul claro (trocado em 4.1.2). Os músculos vêm do próprio catálogo.
- **Como refazer:** ver 4.1.2.
- **Endereço novo a cada versão** (`{slug}-motion-{resumo}.webp`): o app guarda a mídia por 30 dias pelo endereço.

### 4.1.2 Atualização de 2026-12-25 — demonstrações refeitas em alta definição (decisão do usuário)

- **Estilo escolhido por prévia:** atleta com pele, cabelo, bermuda e tênis; músculo principal no **verde do GrandFit** e apoio em verde claro; **corpo inteiro com uma janela de perto** que segue o músculo.
- **Músculos:** o contorno de cada um vem do **BodyParts3D** (© The Database Center for Life Science, **CC BY 4.0**), encaixado no nosso corpo por `anatomia.py`. O crédito aparece no fim da ficha do exercício, nos dois apps. Reto do abdome, grande dorsal e eretores não existem nessa medição e são desenhados.
- **Corpo, pele, olhos, cabelo e tênis:** MakeHuman (**CC0**). As peças usadas ficam no lançamento `boneco-1` do repositório.
- **Posturas:** as mesmas de antes (`moves*.py`), já conferidas. O estúdio (`estudio.py`) cuida de corpo, luz, câmera e janela; `entrega.py` monta os arquivos.
- **Onde é feito:** no GitHub, pelo ramo `demonstracoes` (`.github/workflows/demonstracoes.yml`). O que desenhar está em `tarefa.json`; os artefatos baixados entram nos dois apps com `python3 scripts/exercise_motion/publish.py ENTREGAS PACOTE`, e o pacote vira um lançamento `midias-AAAAMMDD`.
- **Tamanhos:** animação e imagem parada `1080×720`; miniatura `216×144`, só com o corpo e sem sombra.

### 4.2 Decisão de Engenharia: Arquitetura de Mídia Plugável + Orçamento `< 65 KB`
1. **WebP Animado em vez de GIF bruto:**
   - GIF bruto (`480×480`): `1,5 MB–4 MB` por exercício (`~2 GB` para 800 exercícios — mata o disco da VPS e o 4G do usuário!).
   - **WebP Animado** (`320×320`, `q=72`, loop suave 2–4 quadros ou micro-loop): **`35–60 KB`** por exercício (**30× a 60× menor**), suportado nativamente em iOS Safari 14+ e Android Chrome, renderizado em `<img>` com `loading="lazy" decoding="async"` (zero bloqueio de main thread, zero `autoplay` bloqueado pelo iOS!).
2. **Orçamento do Bundle JS Inicial (`< 65 KB` gzip preservado!):**
   - Bundle atual: **`58,93 KB` gzip**.
   - Todo o módulo `Treino` (`WorkoutHubScreen`, `ExerciseLibraryScreen`, `ActiveWorkoutScreen`, `RoutineEditorScreen`, `PlateCalculatorSheet`) será **100% lazy-loaded via `import()`**, adicionando **`< 0,5 KB` gzip** ao bundle inicial (apenas o botão da 4ª aba na `FloatingTabBar` + estado mínimo de treino ativo).
3. **Cache PWA Inteligente (Workbox):**
   - Rota dedicada `/media/exercises/*` com estratégia `CacheFirst` (`maxEntries: 150`, `maxAgeSeconds: 30 dias`), + pré-cache automático dos exercícios salvos nas fichas do usuário.
4. **Acessibilidade de Movimento:**
   - Sob `prefers-reduced-motion: reduce`, exibe o quadro estático (`poster_url`) com botões manuais `Posição inicial | Posição final` — zero movimento forçado.

---

## 5. System Design — Banco PostgreSQL & API Rust

### 5.1 Migração SQLx `0004_workouts_and_exercises.sql` (3NF + Índices em todas as FKs)

Seguindo `postgresql-table-design` e `supabase-postgres-best-practices` (`TEXT` + `CHECK`, `TIMESTAMPTZ`, `NUMERIC`, UUIDv7, `pg_trgm` para busca sem Meilisearch, zero `varchar`/`serial`):

```sql
-- 1. Catálogo de Exercícios (globais + personalizados do usuário)
CREATE TABLE workout_exercises (
    id                 UUID PRIMARY KEY,
    owner_user_id      UUID REFERENCES users(id) ON DELETE CASCADE, -- NULL = catálogo oficial
    slug               TEXT UNIQUE,
    name_pt            TEXT NOT NULL CHECK (length(name_pt) <= 120),
    search_text        TEXT NOT NULL, -- normalizado sem acento + aliases BR para pg_trgm
    muscle_group       TEXT NOT NULL CHECK (muscle_group IN (
                         'chest','back','quads','hamstrings','glutes','shoulders',
                         'biceps','triceps','forearms','core','calves','cardio','mobility'
                       )),
    primary_muscles    TEXT[] NOT NULL DEFAULT '{}',
    secondary_muscles  TEXT[] NOT NULL DEFAULT '{}',
    equipment          TEXT NOT NULL CHECK (equipment IN (
                         'bodyweight','dumbbell','barbell','machine','cable',
                         'kettlebell','band','bench','other'
                       )),
    tracking_mode      TEXT NOT NULL DEFAULT 'weight_reps' CHECK (tracking_mode IN (
                         'weight_reps','bodyweight_reps','assisted_reps','duration','distance_duration'
                       )),
    level              TEXT NOT NULL DEFAULT 'intermediate' CHECK (level IN ('beginner','intermediate','advanced')),
    met_value          NUMERIC(4,2) NOT NULL DEFAULT 5.00 CHECK (met_value BETWEEN 1.5 AND 18.0),
    instructions_pt    TEXT[] NOT NULL DEFAULT '{}',
    common_mistakes_pt TEXT[] NOT NULL DEFAULT '{}',
    media_kind         TEXT NOT NULL DEFAULT 'svg' CHECK (media_kind IN ('webp','gif','video','svg')),
    media_url          TEXT,
    poster_url         TEXT,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX workout_exercises_owner_idx ON workout_exercises (owner_user_id);
CREATE INDEX workout_exercises_filter_idx ON workout_exercises (muscle_group, equipment);
CREATE INDEX workout_exercises_search_trgm_idx ON workout_exercises USING GIN (search_text gin_trgm_ops);

-- 2. Fichas / Rotinas Salvas pelo Usuário
CREATE TABLE workout_routines (
    id               UUID PRIMARY KEY,
    user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name             TEXT NOT NULL CHECK (length(name) <= 100),
    description      TEXT CHECK (description IS NULL OR length(description) <= 280),
    weekdays         SMALLINT[] NOT NULL DEFAULT '{}', -- 0=Dom..6=Sáb
    position         SMALLINT NOT NULL DEFAULT 0,
    is_archived      BOOLEAN NOT NULL DEFAULT FALSE,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at       TIMESTAMPTZ
);
CREATE INDEX workout_routines_user_idx ON workout_routines (user_id, position) WHERE deleted_at IS NULL;

-- 3. Exercícios dentro de uma Ficha (suporta superséries via superset_group)
CREATE TABLE workout_routine_exercises (
    id                UUID PRIMARY KEY,
    routine_id        UUID NOT NULL REFERENCES workout_routines(id) ON DELETE CASCADE,
    exercise_id       UUID NOT NULL REFERENCES workout_exercises(id) ON DELETE RESTRICT,
    position          SMALLINT NOT NULL,
    target_sets       SMALLINT NOT NULL DEFAULT 3 CHECK (target_sets BETWEEN 1 AND 20),
    target_reps_min   SMALLINT CHECK (target_reps_min IS NULL OR target_reps_min BETWEEN 1 AND 200),
    target_reps_max   SMALLINT CHECK (target_reps_max IS NULL OR target_reps_max BETWEEN 1 AND 200),
    rest_seconds      SMALLINT NOT NULL DEFAULT 90 CHECK (rest_seconds BETWEEN 0 AND 600),
    superset_group    SMALLINT,
    pinned_note       TEXT CHECK (pinned_note IS NULL OR length(pinned_note) <= 240)
);
CREATE INDEX workout_routine_ex_routine_idx ON workout_routine_exercises (routine_id, position);
CREATE INDEX workout_routine_ex_exercise_idx ON workout_routine_exercises (exercise_id);

-- 4. Sessões de Treino Realizadas (vinculadas ao Diário via exercise_log_id)
CREATE TABLE workout_sessions (
    id                UUID PRIMARY KEY,
    user_id           UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    routine_id        UUID REFERENCES workout_routines(id) ON DELETE SET NULL,
    exercise_log_id   UUID REFERENCES exercise_logs(id) ON DELETE SET NULL,
    title             TEXT NOT NULL CHECK (length(title) <= 120),
    log_date          DATE NOT NULL,
    started_at        TIMESTAMPTZ NOT NULL,
    finished_at       TIMESTAMPTZ,
    duration_sec      INTEGER CHECK (duration_sec IS NULL OR duration_sec BETWEEN 1 AND 43200),
    total_volume_kg   NUMERIC(10,2) NOT NULL DEFAULT 0,
    total_sets        SMALLINT NOT NULL DEFAULT 0,
    kcal_burned       INTEGER NOT NULL DEFAULT 0 CHECK (kcal_burned BETWEEN 0 AND 6000),
    notes             TEXT CHECK (notes IS NULL OR length(notes) <= 500),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at        TIMESTAMPTZ
);
CREATE INDEX workout_sessions_user_date_idx ON workout_sessions (user_id, log_date DESC) WHERE deleted_at IS NULL;
CREATE INDEX workout_sessions_routine_idx ON workout_sessions (routine_id);
CREATE INDEX workout_sessions_exlog_idx ON workout_sessions (exercise_log_id);

-- 5. Exercícios executados na Sessão + Séries Individuais
CREATE TABLE workout_session_exercises (
    id             UUID PRIMARY KEY,
    session_id     UUID NOT NULL REFERENCES workout_sessions(id) ON DELETE CASCADE,
    exercise_id    UUID NOT NULL REFERENCES workout_exercises(id) ON DELETE RESTRICT,
    position       SMALLINT NOT NULL,
    superset_group SMALLINT,
    rest_seconds   SMALLINT NOT NULL DEFAULT 90,
    notes          TEXT CHECK (notes IS NULL OR length(notes) <= 240)
);
CREATE INDEX workout_session_ex_session_idx ON workout_session_exercises (session_id, position);
CREATE INDEX workout_session_ex_exercise_idx ON workout_session_exercises (exercise_id);

CREATE TABLE workout_sets (
    id                  UUID PRIMARY KEY,
    session_exercise_id UUID NOT NULL REFERENCES workout_session_exercises(id) ON DELETE CASCADE,
    set_number          SMALLINT NOT NULL CHECK (set_number BETWEEN 1 AND 50),
    set_type            TEXT NOT NULL DEFAULT 'working' CHECK (set_type IN ('working','warmup','drop','failure')),
    weight_kg           NUMERIC(6,2) CHECK (weight_kg IS NULL OR weight_kg BETWEEN 0 AND 1000),
    reps                SMALLINT CHECK (reps IS NULL OR reps BETWEEN 0 AND 500),
    duration_sec        INTEGER CHECK (duration_sec IS NULL OR duration_sec BETWEEN 0 AND 43200),
    distance_m          NUMERIC(8,2) CHECK (distance_m IS NULL OR distance_m BETWEEN 0 AND 200000),
    rpe                 NUMERIC(3,1) CHECK (rpe IS NULL OR rpe BETWEEN 5.0 AND 10.0),
    est_1rm_kg          NUMERIC(6,2),
    is_pr               BOOLEAN NOT NULL DEFAULT FALSE,
    completed_at        TIMESTAMPTZ
);
CREATE INDEX workout_sets_session_ex_idx ON workout_sets (session_exercise_id, set_number);

-- 6. Materialização rápida de Recordes Pessoais (PRs) e última carga ("Anterior")
CREATE TABLE user_exercise_stats (
    user_id            UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    exercise_id        UUID NOT NULL REFERENCES workout_exercises(id) ON DELETE CASCADE,
    best_weight_kg     NUMERIC(6,2),
    best_1rm_kg        NUMERIC(6,2),
    best_set_volume_kg NUMERIC(8,2),
    last_session_sets  JSONB NOT NULL DEFAULT '[]', -- snapshot leve da última sessão para coluna "Anterior" em O(1)
    pinned_note        TEXT CHECK (pinned_note IS NULL OR length(pinned_note) <= 240),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, exercise_id)
);
```

### 5.2 Contrato de API Rust (`backend/src/modules/workouts.rs`)
- `GET /api/v1/workouts/exercises?q=&muscle=&equipment=&page=1&pageSize=30` — busca instantânea `pg_trgm` + filtros + estatísticas `"Anterior"` do usuário.
- `GET /api/v1/workouts/exercises/:id` — detalhe completo (animação, instruções, erros comuns, histórico de cargas do usuário).
- `POST /api/v1/workouts/exercises` — criar exercício personalizado (`Idempotency-Key`).
- `GET/POST/PATCH/DELETE /api/v1/workouts/routines` — CRUD de fichas + endpoint `POST /api/v1/workouts/routines/templates/:slug` (clonar ficha pronta BR).
- `GET/POST/PATCH/DELETE /api/v1/workouts/sessions` — CRUD + `POST /api/v1/workouts/sessions/:id/finish` (transacional: fecha sessão, recalcula `total_volume_kg`, marca `is_pr`, atualiza `user_exercise_stats` e cria/atualiza o registro correspondente em `exercise_logs` no Diário!).
- `GET /api/v1/workouts/analytics?range=30d|90d&exerciseId=` — volume semanal por grupo muscular, frequência e curva de 1RM para `Progresso > Força`.
- `POST /api/v1/sync/batch` — estendido com mutações idempotentes `workout_routine.*` e `workout_session.save`.

---

## 6. Plano Executivo em Fases (Pronto para `"iniciar esteira"`)

| Fase | Escopo | Entregáveis & Portões de Qualidade |
| :--- | :--- | :--- |
| **Fase 16** | **Base de Exercícios PT-BR + Pipeline WebP Animado + Backend Rust** | Script reprodutível de importação/tradução PT-BR (`600–800` exercícios cobrindo Sem Equipamento, Halteres, Barra, Máquinas, Polia, Kettlebell, Elástico) + geração de WebP animados (`~35–48 MB` total); migração `0004_workouts_and_exercises.sql`; módulo `workouts.rs` completo + testes Rust (`cargo clippy -- -D warnings`, `cargo test` 100%). |
| **Fase 17** | **Navegação + Aba `Treino` + Biblioteca Animada + Fichas Completas** | Atualização da navegação aprovada (`FloatingTabBar` 4 abas se Opção A aprovada); `WorkoutHubScreen` (lazy); `ExerciseLibraryScreen` com filtros músculo × equipamento, player WebP animado com pausa, Mapa Muscular SVG e detalhe técnico; `RoutineEditorScreen` + 6 fichas prontas BR; IndexedDB local-first. |
| **Fase 18** | **Execução ao Vivo + Timer de Descanso + Ponte Diário & Força** | `ActiveWorkoutScreen` offline-first com cronômetro persistente, tabela ergonômica com coluna `"Anterior"`, tipos de série, timer de descanso Liquid Glass com vibração, substituição rápida de exercício, calculadora de anilhas, resumo pós-treino com PRs, lançamento automático de calorias no `Diário` e sub-aba `Força` em `Progresso`. |
| **Fase 19** | **Auditoria Completa, E2E Mobile & Deploy VPS** | `svelte-autofixer`, `svelte-check` (`0`), bundle JS inicial **`< 65 KB` gzip**, Playwright E2E mobile (`iphone-14` + `android-compact`) + `@axe-core/playwright` WCAG 2.2 AA (`0` violações Claro/Escuro), checagem de disco na VPS (`< 3 GB` totais) e deploy coordenado na janela do ERP. |

---

## 7. Portão de Auto-Auditoria do Plano (`AGENTS.md` §3)
- **Gestalt & IA:** separação limpa Alimentação (`Diário`) × Musculação (`Treino`) com sincronização automática de calorias — zero card órfão, zero lista mista.
- **Hierarquia & Fluxo:** máximo de **1 CTA primário preenchido** por tela (`Iniciar treino`, `Finalizar`, `Salvar ficha`); zero botões duplicados; zero jargão em inglês na UI PT-BR.
- **Performance & VPS:** WebP animado lazy (`~45 KB` cada vs. `2–4 MB` GIF bruto), `CacheFirst` no Service Worker para uso offline na academia, módulo inteiro em chunks lazy mantendo bundle inicial `< 65 KB` gzip.
- **Acessibilidade:** alvos `>= 44×44 px` (crucial para uso com mão suada na academia!), `tabular-nums` em cargas/reps/timers, pausa de animações sob `prefers-reduced-motion` e contraste WCAG 2.2 AA Claro/Escuro.
