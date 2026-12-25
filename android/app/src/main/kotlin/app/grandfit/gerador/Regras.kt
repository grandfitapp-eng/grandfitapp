package app.grandfit.gerador

/*
 * As mesmas regras de `frontend/src/lib/workout-generator/rules.ts` (docs/GERADOR-TREINOS-PLAN.md, seção 5).
 * A igualdade é conferida com `treinos_gerados.json`, criado pelo código do app do navegador.
 */
const val VERSAO_DAS_REGRAS = 1

enum class Parte(val id: String, val nome: String, val trabalha: String, val serve: String) {
    Peito("chest", "Peito", "o peito", "Empurrar: uma porta, um carrinho, o próprio corpo do chão."),
    Costas("back", "Costas", "as costas", "Puxar e carregar. Ajuda a sustentar a postura."),
    Ombros("shoulders", "Ombros", "os ombros", "Levantar e alcançar coisas acima da cabeça."),
    Biceps("biceps", "Bíceps", "o bíceps", "Dobrar o braço e trazer peso para perto."),
    Triceps("triceps", "Tríceps", "o tríceps", "Esticar o braço. Ajuda em tudo que é empurrar."),
    Antebracos("forearms", "Antebraços", "os antebraços", "Segurar firme: sacola, barra, ferramenta."),
    Abdomen("core", "Abdômen", "o abdômen", "Manter o tronco firme quando você se move ou carrega peso."),
    Quadriceps("quads", "Quadríceps", "a frente da coxa", "Frente da coxa: levantar da cadeira e subir escada."),
    Posterior("hamstrings", "Posterior de coxa", "a parte de trás da coxa", "Parte de trás da coxa: abaixar para pegar algo e correr."),
    Gluteos("glutes", "Glúteos", "os glúteos", "Impulso do quadril para subir, caminhar e correr."),
    Panturrilha("calves", "Panturrilha", "a panturrilha", "Impulso do pé em cada passo e estabilidade do tornozelo.");

    companion object {
        fun de(id: String): Parte? = entries.firstOrNull { it.id == id }
    }
}

enum class Equipamento(val id: String, val nome: String) {
    Corpo("bodyweight", "Peso do corpo"),
    Halteres("dumbbell", "Halteres"),
    Barra("barbell", "Barra"),
    Maquinas("machine", "Máquinas"),
    Polia("cable", "Polia"),
    Kettlebell("kettlebell", "Kettlebell"),
    Elastico("band", "Elástico"),
    Outros("other", "Outros acessórios"),
}

/** Na ordem da tela. A estrutura de academia já inclui os demais. */
enum class Apoio(val id: String, val nome: String) {
    Academia("gym", "Estrutura de academia"),
    Banco("bench", "Banco"),
    BancoInclinado("incline_bench", "Banco que inclina"),
    BarraFixa("pullup_bar", "Barra fixa"),
    Paralelas("dip_bars", "Barras paralelas"),
    Ancora("anchor", "Onde prender o elástico"),
}

/** [porParte]: exercícios por parte em uma sessão. */
enum class Nivel(val id: String, val nome: String, val detalhe: String, val porParte: Int) {
    Iniciante("beginner", "Iniciante", "Estou começando ou voltando agora", 3),
    Intermediario("intermediate", "Intermediário", "Treino com frequência há mais de 6 meses", 4),
    Avancado("advanced", "Avançado", "Treino há mais de 2 anos e domino os movimentos", 5),
}

enum class Foco(val id: String, val nome: String, val curto: String) {
    Saude("health", "Saúde e disposição", "cuidar da saúde e ter mais disposição"),
    Massa("muscle", "Ganhar massa muscular", "ganhar massa muscular"),
    Forca("strength", "Ganhar força", "ganhar força"),
}

val TEMPOS = listOf(20, 30, 45, 60)

/** Quem tem um apoio também tem os da lista. */
fun apoiosQueTem(marcados: Collection<Apoio>): Set<String> = marcados.flatMap { a ->
    when (a) {
        Apoio.BancoInclinado -> listOf(a, Apoio.Banco)
        Apoio.Academia -> Apoio.entries
        else -> listOf(a)
    }
}.mapTo(HashSet()) { it.id }

/** Partes grandes primeiro: elas entram antes quando o tempo é curto. */
val PRIORIDADE = listOf(
    Parte.Quadriceps, Parte.Costas, Parte.Peito, Parte.Posterior, Parte.Gluteos, Parte.Ombros,
    Parte.Triceps, Parte.Biceps, Parte.Abdomen, Parte.Panturrilha, Parte.Antebracos,
)

/** Partes sugeridas quando passam a semana sem exercício. As pequenas trabalham junto com estas. */
val EQUILIBRIO = PRIORIDADE - setOf(Parte.Triceps, Parte.Biceps, Parte.Panturrilha, Parte.Antebracos)

/** Vagas de cada parte, em ordem. Cada vaga aceita qualquer um dos movimentos listados. */
val RECEITAS: Map<Parte, List<List<String>>> = mapOf(
    Parte.Peito to listOf(
        listOf("horizontal_push"),
        listOf("incline_push"),
        listOf("chest_fly"),
        listOf("horizontal_push", "incline_push", "decline_push", "chest_pullover"),
    ),
    Parte.Costas to listOf(
        listOf("vertical_pull"),
        listOf("row"),
        listOf("row", "vertical_pull", "lat_isolation"),
        listOf("back_extension", "shrug", "scapular"),
    ),
    Parte.Ombros to listOf(listOf("overhead_push"), listOf("lateral_raise"), listOf("rear_delt"), listOf("front_raise")),
    Parte.Biceps to listOf(listOf("curl"), listOf("hammer_curl", "reverse_curl"), listOf("supported_curl")),
    Parte.Triceps to listOf(
        listOf("triceps_pushdown", "triceps_press"),
        listOf("overhead_extension"),
        listOf("kickback_triceps", "lying_extension"),
    ),
    Parte.Antebracos to listOf(listOf("wrist_flexion"), listOf("wrist_extension"), listOf("grip")),
    Parte.Abdomen to listOf(listOf("anti_movement"), listOf("trunk_flexion"), listOf("rotation"), listOf("leg_raise")),
    Parte.Quadriceps to listOf(listOf("squat"), listOf("lunge"), listOf("knee_extension"), listOf("adduction")),
    Parte.Posterior to listOf(listOf("hip_hinge"), listOf("knee_flexion"), listOf("hip_hinge", "knee_flexion")),
    Parte.Gluteos to listOf(listOf("hip_extension"), listOf("step_up"), listOf("abduction"), listOf("kickback_glute")),
    Parte.Panturrilha to listOf(listOf("calf_standing"), listOf("calf_seated")),
)

/** Com 7 partes ou mais, o treino vira corpo inteiro e segue esta ordem, cortada pelo tempo. */
const val CORPO_INTEIRO_DESDE = 7
val CORPO_INTEIRO = listOf(
    Parte.Quadriceps to listOf("squat", "lunge"),
    Parte.Peito to listOf("horizontal_push", "incline_push", "decline_push"),
    Parte.Costas to listOf("row", "vertical_pull"),
    Parte.Posterior to listOf("hip_hinge", "knee_flexion"),
    Parte.Ombros to listOf("overhead_push", "lateral_raise"),
    Parte.Abdomen to listOf("anti_movement", "trunk_flexion"),
    Parte.Panturrilha to listOf("calf_standing", "calf_seated"),
    Parte.Gluteos to listOf("hip_extension", "step_up"),
    Parte.Triceps to listOf("triceps_pushdown", "triceps_press", "overhead_extension"),
    Parte.Biceps to listOf("curl", "hammer_curl"),
    Parte.Antebracos to listOf("wrist_flexion", "grip"),
    Parte.Costas to listOf("vertical_pull", "lat_isolation"),
)

const val MAXIMO_DE_EXERCICIOS = 8
const val POPULARIDADE_DE_DESTAQUE = 100

/** O sorteio escolhe entre os que ficam até esta distância do melhor. */
const val DISTANCIA_DO_SORTEIO = 15
const val TAMANHO_DO_SORTEIO = 5

/** Em exercício por tempo, as repetições são segundos. */
data class Dose(val series: Int, val repsMin: Int, val repsMax: Int, val descanso: Int)

const val AQUECIMENTO = 300
const val POR_REPETICAO = 4
const val TROCA_GRANDE = 90
const val TROCA_ISOLADO = 60

/** O treino pode passar até 10% do tempo pedido. */
const val TOLERANCIA = 1.1

/** Partes que combinam quando sobra tempo. */
val COMBINA = mapOf(
    Parte.Peito to listOf(Parte.Triceps, Parte.Ombros),
    Parte.Costas to listOf(Parte.Biceps, Parte.Antebracos),
    Parte.Ombros to listOf(Parte.Triceps, Parte.Peito),
    Parte.Biceps to listOf(Parte.Costas, Parte.Triceps),
    Parte.Triceps to listOf(Parte.Peito, Parte.Biceps),
    Parte.Antebracos to listOf(Parte.Biceps, Parte.Costas),
    Parte.Abdomen to listOf(Parte.Quadriceps, Parte.Gluteos),
    Parte.Quadriceps to listOf(Parte.Gluteos, Parte.Posterior),
    Parte.Posterior to listOf(Parte.Quadriceps, Parte.Gluteos),
    Parte.Gluteos to listOf(Parte.Quadriceps, Parte.Posterior),
    Parte.Panturrilha to listOf(Parte.Quadriceps, Parte.Posterior),
)

val ATALHOS = listOf(
    "Corpo inteiro" to listOf(
        Parte.Quadriceps, Parte.Peito, Parte.Costas, Parte.Posterior, Parte.Ombros, Parte.Abdomen, Parte.Panturrilha,
    ),
    "Parte de cima" to listOf(Parte.Peito, Parte.Costas, Parte.Ombros, Parte.Biceps, Parte.Triceps),
    "Pernas e glúteos" to listOf(Parte.Quadriceps, Parte.Posterior, Parte.Gluteos, Parte.Panturrilha),
)
