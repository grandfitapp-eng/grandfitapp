# GrandFit — Especificação de Funcionalidades (F01–F37)

> **Status:** Aprovado  
> **Escopo:** Base oficial para o **System Design** (Arquitetura, Banco PostgreSQL, Meilisearch, API Rust, PWA Offline-First e Design System Mobile).

---

## Resumo por Fase
- **Fase 1 — MVP (26 funções):** núcleo diário completo (diário, macros, busca TACO/TBCA + Open Food Facts, scanner EAN, água, exercícios, TMB/TDEE, peso, alimentos próprios, offline-first, PWA e tema claro/escuro).
- **Fase 2 — Evolução (9 funções):** produtividade avançada e retenção (receitas compostas, combos/refeições salvas, cópia de refeições, medidas corporais, selo/reporte comunitário, relatórios mensais/insights e exportação LGPD).
- **Evolução — Treino (2 funções):** biblioteca com demonstrações próprias, fichas, treino ao vivo e gerador de treinos.

---

## 1. Diário Alimentar & Lançamento Rápido

| ID | Funcionalidade | Fase | Detalhes-chave |
| :--- | :--- | :---: | :--- |
| **F01** | Resumo diário de calorias | MVP | `Meta − Consumido + Exercício = Restante`, anel visual e aviso suave ao exceder a meta. |
| **F02** | Macronutrientes em tempo real | MVP | Proteínas, Carboidratos e Gorduras (g e %), além de fibras e sódio na visão expandida. |
| **F03** | Refeições organizadas por período | MVP | Café da Manhã, Almoço, Jantar e Lanches com subtotal por refeição; suporte a criar, renomear, apagar, trazer de volta e mudar a ordem das refeições (segurar e arrastar ou setas em `Organizar`), com e sem internet. A apagada continua nos dias que têm alimentos nela. |
| **F04** | Navegação por datas | MVP | Troca rápida Ontem / Hoje / Amanhã + seletor de calendário semanal para lançar ou revisar dias anteriores. |
| **F05** | Porções flexíveis e medidas caseiras | MVP | Gramas/ml + medidas brasileiras (colher de sopa, concha, fatia, unidade, xícara) com recálculo instantâneo. |
| **F06** | Ações rápidas de produtividade | Fase 2 | Copiar refeição de outro dia, duplicar item, editar quantidade em 1 toque e desfazer exclusão (*undo toast*). |

---

## 2. Busca Ultrarrápida & Base de Alimentos Brasileira

| ID | Funcionalidade | Fase | Detalhes-chave |
| :--- | :--- | :---: | :--- |
| **F07** | Busca instantânea tolerante a erros e acentos | MVP | Powered by **Meilisearch**: `"acai"` → `"Açaí"`, `"pao frances"` → `"Pão francês"` em < 50ms. |
| **F08** | Base brasileira nativa (TACO + TBCA) | MVP | Alimentos in natura e preparações brasileiras pré-importadas no PostgreSQL e indexadas no Meilisearch. |
| **F09** | Cache híbrido sob demanda (Open Food Facts) | MVP | Produtos industrializados consultados sob demanda pelo backend Rust, normalizados e persistidos no Postgres + Meilisearch. |
| **F10** | Filtros e ordenação inteligente | MVP | Abas: Todos, In Natura, Industrializados, Meus Alimentos, Favoritos e Recentes; ranking com boost por frequência do usuário. |
| **F11** | Recentes e Favoritos em 1 toque | MVP | Acesso imediato aos alimentos mais consumidos no dia a dia, disponíveis também offline via `IndexedDB`. |
| **F12** | Selo de confiabilidade e reporte | Fase 2 | Badge diferenciando dado oficial (TACO/TBCA) de comunidade + fluxo para reportar tabela nutricional divergente. |

---

## 3. Scanner de Código de Barras (iOS & Android Web)

| ID | Funcionalidade | Fase | Detalhes-chave |
| :--- | :--- | :---: | :--- |
| **F13** | Leitura pela câmera em tempo real | MVP | Suporte a EAN-13, EAN-8 e UPC via `BarcodeDetector` nativo com polyfill `zxing-wasm` em Web Worker (carregado sob demanda). |
| **F14** | Controles práticos na câmera | MVP | Lanterna/flash (quando suportado), entrada manual do código EAN (fallback para câmeras antigas) e feedback visual/vibração. |
| **F15** | Fluxo pós-leitura em 2 toques | MVP | Card nutricional imediato do produto escaneado, ajuste de porção e envio direto para a refeição. |
| **F16** | Cadastro guiado de produto não encontrado | MVP | Quando o EAN não existe localmente nem no Open Food Facts, abre cadastro rápido já com o código preenchido. |

---

## 4. Alimentos Próprios, Receitas & Combos

| ID | Funcionalidade | Fase | Detalhes-chave |
| :--- | :--- | :---: | :--- |
| **F17** | Criar alimento personalizado | MVP | Nome, marca, EAN opcional, porção base, kcal, macros, fibras e sódio; privado ou compartilhado com a comunidade. |
| **F18** | Criador de receitas por porção | Fase 2 | Soma ingredientes e divide pelo rendimento (ex.: *"Bolo de banana fit — 8 fatias"*), gerando nutrição por porção. |
| **F19** | Refeições salvas / Combos | Fase 2 | Agrupa combinações recorrentes (ex.: *"Café padrão"*) para registrar múltiplos itens em 1 toque. |

---

## 5. Hidratação & Exercícios

| ID | Funcionalidade | Fase | Detalhes-chave |
| :--- | :--- | :---: | :--- |
| **F20** | Contador de água diário | MVP | Meta automática sugerida por peso (35 ml/kg) ou personalizada + atalhos `+200 ml`, `+300 ml`, `+500 ml`. |
| **F21** | Biblioteca de exercícios por MET | MVP | Atividades comuns (musculação, caminhada, corrida, bike, futebol, natação, HIIT) calculando kcal por peso × duração. |
| **F22** | Lançamento manual de calorias gastas | MVP | Entrada direta para valores medidos por smartwatch, pulseira fitness ou equipamento de academia. |
| **F23** | Somar exercícios à meta diária (toggle) | MVP | Preferência do usuário para decidir se calorias queimadas aumentam ou não o saldo calórico do dia. |

---

## 6. Perfil, Metas (TMB/TDEE) & Peso

| ID | Funcionalidade | Fase | Detalhes-chave |
| :--- | :--- | :---: | :--- |
| **F24** | Primeira configuração em passos | MVP | Nome, nascimento, sexo biológico, altura e peso com IMC, objetivo, peso desejado, rotina do dia, dias de treino, experiência, tempo e equipamentos. Guarda o rascunho e pode ficar para depois. Sem conta, a simulação mostra IMC e calorias sem guardar nada. |
| **F25** | Cálculo automático de TMB e TDEE | MVP | Fórmula Mifflin-St Jeor com déficit/superávit seguro e meta de proteína baseada em g/kg corporal. |
| **F26** | Personalização manual de metas | MVP | Ajuste livre de calorias e macros (em gramas ou %) para dietas prescritas ou protocolos específicos. |
| **F27** | Acompanhamento de peso com média móvel e IMC | MVP | Registro periódico, tendência suavizada (média móvel de 7 dias), IMC e progresso rumo ao peso-alvo. |
| **F28** | Medidas corporais opcionais | Fase 2 | Cintura, quadril, braço e % de gordura para acompanhar evolução além da balança. |

---

## 7. Progresso & Engajamento

| ID | Funcionalidade | Fase | Detalhes-chave |
| :--- | :--- | :---: | :--- |
| **F29** | Gráficos leves em SVG puro | MVP | Aderência calórica semanal/mensal, média de macros e curva de peso sem bibliotecas pesadas de charting. |
| **F30** | Sequência de consistência (*Streak*) | Fase 2 | Contador limpo de dias seguidos com registro alimentar e visão semanal de constância. |
| **F31** | Insights práticos do dia | Fase 2 | Distribuição calórica por refeição e avisos úteis acionáveis (ex.: *"Faltam 28 g de proteína para sua meta"*). |

---

## 8. Conta, PWA, Offline-First & Privacidade

| ID | Funcionalidade | Fase | Detalhes-chave |
| :--- | :--- | :---: | :--- |
| **F32** | Autenticação E-mail + Senha (JWT) | MVP | JWT de curta duração + Refresh Token seguro, recuperação de senha. Sem conta, ficam livres os treinos e a simulação. |
| **F33** | Modo Offline-First (`IndexedDB` + fila de sync) | MVP | Registrar refeições, água, peso e buscar recentes/favoritos offline, com sincronização automática ao reconectar. |
| **F34** | PWA completo (iOS + Android) | MVP | Manifest instalável, modo `standalone`, `env(safe-area-inset-*)` (notch/Dynamic Island) e atualização limpa do Service Worker. |
| **F35** | Tema Claro/Escuro (OKLCH) & LGPD | MVP (Tema) / Fase 2 (Export) | Alternância instantânea Claro/Escuro sem flash + exportação de dados (JSON/CSV) e exclusão definitiva da conta. |

---

## 9. Treino

| ID | Funcionalidade | Fase | Detalhes-chave |
| :--- | :--- | :---: | :--- |
| **F36** | Biblioteca, fichas e execução de treino | Evolução | 901 exercícios com texto em português e demonstração 3D própria, fichas prontas e pessoais, treino ao vivo com séries, descanso e histórico, com e sem internet. A biblioteca filtra por parte do corpo, inclusive antebraços, e por equipamento, inclusive acessórios. |
| **F37** | Gerador de treinos | Evolução | A pessoa escolhe os músculos, o equipamento, a experiência, o objetivo e o tempo. O app monta o treino por regras, explica o que ele trabalha, permite trocar exercícios, começar na hora ou salvar como ficha. Lembra as respostas da pessoa, que também podem ser mudadas em `Perfil`, usa os treinos dos últimos 28 dias, avisa quando a mesma parte foi treinada hoje ou ontem e sugere as partes grandes que ficaram 7 dias sem exercício. Traz avisos de segurança e não substitui a orientação de um profissional. Regras em `docs/GERADOR-TREINOS-PLAN.md`. |

---

## Diretrizes de Voz & Microcopy (pt-BR)
- **Tom:** direto, amigável e sem julgamento (nunca culpar o usuário ao passar da meta; usar linguagem acolhedora e acionável).
- **CTAs específicos no imperativo:** `"Adicionar ao almoço"`, `"Escanear código"`, `"Registrar peso"`, `"Salvar alimento"` (evitar `"OK"` ou `"Enviar"`).
- **Erros acionáveis:** sempre explicar o que aconteceu e o próximo passo (ex.: *"Câmera indisponível. Digite o código de barras manualmente."*).
