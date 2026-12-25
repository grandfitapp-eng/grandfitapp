# GrandFit

Nutrição e treino em português, no navegador do celular: diário de refeições, código de barras, água, peso, fichas, treino ao vivo e gerador de treinos. Funciona sem internet e sincroniza com a conta.

- **App:** Svelte 5, Vite e Tailwind CSS, instalável como PWA.
- **Servidor:** Rust (Axum e SQLx) com PostgreSQL 17.
- **Verificação:** a rotina [Esteira](.github/workflows/esteira.yml) compila, testa e confere acessibilidade a cada envio.

## Dados de terceiros

- Alimentos industrializados: [Open Food Facts](https://world.openfoodfacts.org), sob a licença [ODbL](https://opendatacommons.org/licenses/odbl/1-0/).
- Alimentos comuns: valores com base na [TACO](https://www.nepa.unicamp.br/taco/) (NEPA/UNICAMP).
- Lista de exercícios: [free-exercise-db](https://github.com/yuhonas/free-exercise-db), em domínio público. Textos em português e animações são próprios.
- Ícones: [Phosphor](https://phosphoricons.com), licença MIT.

As orientações do app são gerais e não substituem o acompanhamento de um profissional de saúde.
