# GrandFit — Especificação de Iconografia (`ICONS.md`)

> **Família aprovada em 2026-12-25: ilustrados do GrandFit.** Desenhados do zero para o app, no estilo "Comida Real" das refeições, com a paleta Verde Vivo & Limão. Valem no site e no Android. Só mudam com permissão do usuário.
> **Ícone do app:** o G do GrandFit segurando um halter, em branco sobre o degradê do verde ao limão (`frontend/public/favicon.svg`).

---

## 1. Regras de Construção
- **Onde ficam:** `frontend/src/lib/icons/paths.ts`. Depois de mudar: `python3 scripts/android_visual.py`. Ícone do app: `python3 scripts/icones_app.py`.
- **Quadro:** 32 por 32, com folga de 3 a 4 em volta. Vistos de frente.
- **Construção:** formas cheias e planas; traço só em hastes, setas e braços, de 1,8 a 4, com pontas redondas.
- **Tons:** a forma principal em verde `g` e a segunda em limão `l` ou verde vivo `v`. Azul, ciano, laranja, âmbar e vermelho só quando a cor é do assunto (água, corrida, fogo, prêmio, curtir). Branco só em brilho ou detalhe interno.
- **Leitura:** a forma principal tem contraste mínimo de 3:1 com o fundo; limão nunca carrega o sentido sozinho.
- **Uma cor só (`mono` no site, `umaCor` no Android):** sobre botão colorido e no que ainda não foi alcançado.
- **Sinais:** mais, menos, fechar, confirmar, setas, tocar e pausar são simples, de uma cor só (Phosphor Bold e Fill, licença MIT), para não disputar atenção.
- **Aba ativa:** o mesmo desenho sobre a cápsula `--accent-soft`, com o nome em `--accent`.
- **Refeições:** container neutro `--bg-well`, com o prato em cores naturais.
- **Proibido:** emoji, Lucide, degradê dentro de ícone e desenho de outra família no meio desta.

---

## 2. Mapa Oficial

| Função | Ícones | Tamanho |
| :--- | :--- | :---: |
| **Abas Dieta, Treino, Corpo, Comunidade e Perfil** | `fork-knife`, `barbell`, `person-arms-spread`, `users-three`, `user` | `21px` |
| **Refeições** | `meal-breakfast`, `meal-lunch`, `meal-snacks`, `meal-dinner`, `meal-custom` | `20–38px` |
| **Água, atividade, dias seguidos** | `drop`, `person-simple-run`, `fire` | `14–20px` |
| **Marcos e recordes** | `trophy`, `medal` | `11–20px` |
| **Gerador e treino em andamento** | `lightning`, `timer`, `sparkle`, `arrows-clockwise` | `13–19px` |
| **Ferramentas do treino** | `arrows-left-right`, `calculator`, `note-pencil`, `link-simple`, `sliders-horizontal`, `list-bullets` | `14–19px` |
| **Busca e leitor** | `magnifying-glass`, `barcode`, `clock-counter-clockwise`, `flashlight`, `keyboard` | `14–20px` |
| **Calendário, lembretes, tema, instalar** | `calendar-dots`, `bell`, `moon-stars`, `device-mobile` | `17–20px` |
| **Comunidade** | `camera`, `chat-circle`, `heart`, `heart-fill` | `16–19px` |
| **Conta e segurança** | `envelope-simple`, `lock-key`, `shield-check`, `check-circle`, `cloud-check`, `cloud-slash` | `14–20px` |
| **Escolha e favorito** | `square`, `check-square`, `star`, `star-fill` | `12–22px` |
| **Ações** | `copy`, `download-simple`, `flag`, `trash` | `13–19px` |
| **Sinais** | `plus-bold`, `minus-bold`, `x-bold`, `check-bold`, `caret-*-bold`, `arrow-left-bold`, `dots-three-bold`, `play-fill`, `pause-fill` | `11–18px` |

---

## 3. Decisões Travadas
- **2026-12-25:** entre cinco famílias mostradas em prévia (dois tons, degradê, linha, placas e ilustrados), o usuário escolheu a dos ilustrados e o G com halter para o ícone do app. Antes, o app usava Phosphor Duotone.
- **Site e Android** desenham do mesmo arquivo, sem pacote de ícones.
