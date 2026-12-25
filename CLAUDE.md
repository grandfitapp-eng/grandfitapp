# GrandFit

Leia e siga obrigatoriamente **ao pé da letra** todas as regras de [AGENTS.md](./AGENTS.md), em especial:
1. **Protocolo Obrigatório do [CHECKLIST.md](./CHECKLIST.md):** ler antes de iniciar, marcar `[x]` ao finalizar tarefas/issues e reportar ao usuário em toda entrega.
2. **Trava Inegociável de Design, Iconografia, Gestalt & Fluxo:** proibido alterar visual, paleta, ícones (`ICONS.md`), Tab Bar (3 abas puras) ou fluxo de ações sem permissão explícita. Respeitar estritamente **Gestalt (*One card, one subject*, divulgação progressiva interna, zero card órfão)**, **Arquitetura de Informação**, **1 único CTA primário por visão** e **microcopy humano PT-BR** (zero abreviação dev tipo `×5`).
3. **Execução "Ao Pé da Risca" de TODAS as Skills (proibido ler e ignorar):** consultar os `SKILL.md` relevantes em `.agents/skills/` antes de criar/alterar qualquer arquivo **e** auditar a entrega contra os checklists e anti-padrões de cada skill antes de concluir.
4. **Modo `"iniciar esteira"`:** quando acionado pelo usuário, construir continuamente tudo o que depende do agente até finalizar o plano inteiro (`docs/PLAN.md` + `CHECKLIST.md`), validando cada fase sem pausas desnecessárias.
5. **No computador só se escreve código:** compilar, testar e checar é na Esteira do GitHub (`AGENTS.md`, seção 4.1). No GitHub, usar **somente a conta do GrandFit (`grandfitapp-eng`)**, por `grandfit-gh`.
6. **Perguntas sempre via Modal (`ask_question`):** qualquer dúvida ou decisão ao usuário deve abrir o modal interativo explicando claramente o porquê da decisão e o que cada opção fará (segredos/senhas usam `request_secret`).
