package app.grandfit.dados

import java.time.DayOfWeek
import java.time.LocalDate
import java.time.Period
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.roundToInt
import kotlin.math.roundToLong

/* As mesmas contas do servidor e do app do navegador, conferidas com `plan_cases.json`. */

const val IDADE_MINIMA = 14
const val IDADE_MAXIMA = 100

data class Metas(
    val tmb: Int,
    val tdee: Int,
    val kcal: Int,
    val proteina: Int,
    val carbo: Int,
    val gordura: Int,
    val agua: Int,
)

/** `Math.round` do navegador: meio sempre sobe. */
fun arredondar(valor: Double): Int = valor.roundToLong().toInt()

fun umaCasa(valor: Double): Double = (valor * 10).roundToLong() / 10.0

fun calcularMetas(sexo: String, idade: Int, alturaCm: Double, pesoKg: Double, atividade: String, objetivo: String): Metas {
    val mulher = sexo == "female"
    val base = 10 * pesoKg + 6.25 * alturaCm - 5 * idade.coerceIn(IDADE_MINIMA, IDADE_MAXIMA)
    val tmb = max(arredondar(if (mulher) base - 161 else base + 5), 1000)
    val fator = when (atividade) {
        "sedentary" -> 1.2
        "light" -> 1.375
        "active" -> 1.725
        "very_active" -> 1.9
        else -> 1.55
    }
    val tdee = max(arredondar(tmb * fator), 1200)
    val kcal = when (objetivo) {
        "lose" -> max(tdee - 410, if (mulher) 1200 else 1500)
        "gain" -> min(tdee + 300, 6000)
        else -> tdee
    }
    val porQuilo = when (objetivo) {
        "lose" -> 1.9
        "gain" -> 1.8
        else -> 1.6
    }
    val proteina = arredondar((pesoKg * porQuilo).coerceIn(60.0, 260.0))
    val gordura = arredondar((kcal * 0.28 / 9).coerceIn(35.0, 140.0))
    val carbo = arredondar(max(kcal - proteina * 4 - gordura * 9, 160) / 4.0)
    val agua = (arredondar(pesoKg * 35 / 50) * 50).coerceIn(1500, 5000)
    return Metas(tmb, tdee, kcal, proteina, carbo, gordura, agua)
}

fun Perfil.recalculado(hoje: LocalDate = LocalDate.now()): Perfil {
    val anos = idadeEm(birthDate, hoje)
    val m = calcularMetas(sex, anos, heightCm, currentWeightKg, activityLevel, goalType)
    return copy(
        age = anos,
        tmb = m.tmb,
        tdee = m.tdee,
        dailyKcalTarget = m.kcal,
        proteinGTarget = m.proteina.toDouble(),
        carbsGTarget = m.carbo.toDouble(),
        fatGTarget = m.gordura.toDouble(),
        waterMlTarget = m.agua,
    )
}

fun idadeEm(nascimento: String, hoje: LocalDate = LocalDate.now()): Int =
    Period.between(LocalDate.parse(nascimento), hoje).years

data class Escolha(val valor: String, val titulo: String, val detalhe: String)

val ROTINAS = listOf(
    Escolha("seated", "Quase sempre sentado", "Escritório, estudo, direção"),
    Escolha("standing", "Boa parte em pé", "Loja, sala de aula, casa"),
    Escolha("moving", "Em movimento", "Entregas, limpeza, garçom"),
    Escolha("heavy", "Trabalho pesado", "Obra, mudança, roça"),
)

val OBJETIVOS = listOf(
    Escolha("lose", "Perder peso", "Um pouco menos de calorias do que você gasta"),
    Escolha("maintain", "Manter o peso", "As calorias que você gasta por dia"),
    Escolha("gain", "Ganhar massa", "Um pouco mais de calorias, com proteína suficiente"),
)

private val NIVEIS = listOf("sedentary", "light", "moderate", "active", "very_active")

/** Junta a rotina do dia e os treinos no nível de atividade usado no cálculo. */
fun atividadeDe(rotina: String, treinosPorSemana: Int): String {
    val base = ROTINAS.indexOfFirst { it.valor == rotina }.coerceAtLeast(0)
    val treino = if (treinosPorSemana >= 5) 2 else if (treinosPorSemana >= 2) 1 else 0
    return NIVEIS[min(base + treino, 4)]
}

fun imcDe(alturaCm: Double, pesoKg: Double): Double = umaCasa(pesoKg / (alturaCm / 100).pow(2))

enum class Tom { Agua, Bom, Atencao, Acima }

/** [ate]: onde a faixa termina. A última não termina. */
data class FaixaImc(val nome: String, val ate: Double, val tom: Tom)

/** Faixas da OMS para adultos e do Ministério da Saúde a partir dos 60 anos. Antes dos 18, não há faixa fixa. */
fun faixasImc(idade: Int): List<FaixaImc>? = when {
    idade < 18 -> null
    idade >= 60 -> listOf(
        FaixaImc("Abaixo do peso", 22.1, Tom.Agua),
        FaixaImc("Peso adequado", 27.0, Tom.Bom),
        FaixaImc("Acima do peso", Double.POSITIVE_INFINITY, Tom.Atencao),
    )
    else -> listOf(
        FaixaImc("Abaixo do peso", 18.5, Tom.Agua),
        FaixaImc("Peso adequado", 25.0, Tom.Bom),
        FaixaImc("Sobrepeso", 30.0, Tom.Atencao),
        FaixaImc("Obesidade", Double.POSITIVE_INFINITY, Tom.Acima),
    )
}

/** Faixa de peso adequada para a altura, em kg. */
fun pesosAdequados(alturaCm: Double, idade: Int): ClosedFloatingPointRange<Double>? {
    val faixas = faixasImc(idade) ?: return null
    val quadrado = (alturaCm / 100).pow(2)
    val menor = kotlin.math.ceil(faixas[0].ate * quadrado * 10) / 10
    val maior = kotlin.math.floor((faixas[1].ate - 0.1) * quadrado * 10) / 10
    return menor..maior
}

/** Por que perder peso não está disponível para esta pessoa. */
fun impedeEmagrecer(idade: Int, alturaCm: Double, pesoKg: Double): String? {
    if (idade < 18) return "Antes dos 18 anos, perder peso precisa de acompanhamento de um profissional de saúde."
    val adequado = pesosAdequados(alturaCm, idade)
    if (adequado != null && pesoKg <= adequado.start) {
        return "Seu peso já está no limite ou abaixo da faixa adequada para a sua altura."
    }
    return null
}

fun problemaDoPesoDesejado(objetivo: String, idade: Int, alturaCm: Double, pesoKg: Double, desejado: Double?): String? {
    if (objetivo == "maintain") return null
    if (desejado == null || desejado !in 30.0..300.0) return "Informe um peso entre 30 e 300 kg."
    if (objetivo == "gain") {
        return if (desejado > pesoKg) null else "Para ganhar massa, escolha um peso maior que o atual."
    }
    if (desejado >= pesoKg) return "Para perder peso, escolha um peso menor que o atual."
    val adequado = pesosAdequados(alturaCm, idade)
    if (adequado != null && desejado < adequado.start) {
        return "Para a sua altura, escolha a partir de ${numero(adequado.start)} kg."
    }
    return null
}

/** Quilos por semana na diferença entre o gasto e a meta (cerca de 7.700 kcal por quilo). */
fun quilosPorSemana(tdee: Int, kcal: Int): Double = abs(tdee - kcal) * 7 / 7700.0

fun tempoAte(quilos: Double, porSemana: Double): String? {
    if (porSemana < 0.05 || quilos <= 0) return null
    val semanas = max(1, arredondar(quilos / porSemana))
    if (semanas < 9) return if (semanas == 1) "cerca de 1 semana" else "cerca de $semanas semanas"
    return "cerca de ${arredondar(semanas / 4.345)} meses"
}

/* Diário ----------------------------------------------------------------------------------------- */

val REFEICOES_INICIAIS = listOf(
    Refeicao("slot-breakfast", "breakfast", "Café da manhã", 1),
    Refeicao("slot-lunch", "lunch", "Almoço", 2),
    Refeicao("slot-snacks", "snacks", "Lanches", 3),
    Refeicao("slot-dinner", "dinner", "Jantar", 4),
)

/** Só nome, ordem e se foi apagada: vale para todos os dias. */
fun List<Refeicao>.semAlimentos(): List<Refeicao> =
    map { Refeicao(it.id, it.slug, it.name, it.sortOrder, it.isArchived) }

/** Aplica nomes, ordem e apagadas de hoje às refeições de um dia guardado neste aparelho. */
fun comOrdem(guardadas: List<Refeicao>, ordem: List<Refeicao>): List<Refeicao> {
    val sobra = guardadas.toMutableList()
    fun tirar(quem: (Refeicao) -> Boolean) = sobra.firstOrNull(quem)?.also { sobra.remove(it) }
    val postas = ordem.map { meta ->
        // Depois de entrar na conta, as refeições padrão mudam de identificador, mas não de tipo.
        val dia = tirar { it.id == meta.id } ?: tirar { it.slug == meta.slug && it.slug != "custom" }
        (dia ?: meta).copy(
            id = meta.id,
            slug = meta.slug,
            name = meta.name,
            sortOrder = meta.sortOrder,
            isArchived = meta.isArchived,
            entries = dia?.entries.orEmpty().map { if (it.mealSlotId == meta.id) it else it.copy(mealSlotId = meta.id) },
        )
    }
    return postas + sobra.filter { it.entries.isNotEmpty() }
}

/** [ids] é a nova ordem das que estão na tela. As apagadas ficam no lugar em que estavam. */
fun reordenadas(refeicoes: List<Refeicao>, ids: List<String>): List<Refeicao> {
    val proximas = ArrayDeque(ids.mapNotNull { id -> refeicoes.firstOrNull { it.id == id } })
    return refeicoes
        .map { if (it.id in ids) proximas.removeFirst() else it }
        .mapIndexed { i, m -> m.copy(sortOrder = i + 1) }
}

fun <T> List<T>.movido(de: Int, para: Int): List<T> = toMutableList().apply { add(para, removeAt(de)) }

fun semanaDe(dia: LocalDate, registrados: Set<String> = emptySet()): List<DiaSemana> {
    val segunda = dia.with(DayOfWeek.MONDAY)
    return (0L..6L).map { segunda.plusDays(it) }.map {
        DiaSemana(it.toString(), LETRAS[it.casa], it.dayOfMonth, it.toString() in registrados)
    }
}

fun sequencia(registrados: Set<String>, dia: LocalDate): Int {
    var cursor = if (dia.toString() in registrados) dia else dia.minusDays(1)
    var dias = 0
    while (cursor.toString() in registrados) {
        dias += 1
        cursor = cursor.minusDays(1)
    }
    return dias
}

/** Refaz as somas do dia depois de qualquer mudança feita no aparelho. */
fun Diario.somado(perfil: Perfil): Diario {
    val refeicoes = meals.map { m ->
        m.copy(
            totalKcal = arredondar(m.entries.sumOf { it.kcal }).toDouble(),
            totalProteinG = umaCasa(m.entries.sumOf { it.proteinG }),
            totalCarbsG = umaCasa(m.entries.sumOf { it.carbsG }),
            totalFatG = umaCasa(m.entries.sumOf { it.fatG }),
        )
    }
    val itens = meals.flatMap { it.entries }
    val consumidas = itens.sumOf { it.kcal }
    val proteina = itens.sumOf { it.proteinG }
    val gastas = exercises.sumOf { it.kcalBurned }
    val fimDeSemana = LocalDate.parse(date).dayOfWeek >= DayOfWeek.SATURDAY
    val meta = if (fimDeSemana) perfil.weekendKcalTarget ?: perfil.dailyKcalTarget else perfil.dailyKcalTarget
    val efetiva = if (perfil.addExerciseToGoal) meta + gastas else meta
    val restam = arredondar(efetiva - consumidas)
    val parteProteina = if (perfil.proteinGTarget > 0) proteina / perfil.proteinGTarget else 0.0
    return copy(
        dailyKcalTarget = meta,
        effectiveKcalTarget = efetiva,
        consumedKcal = arredondar(consumidas).toDouble(),
        exerciseKcal = gastas,
        remainingKcal = restam.toDouble(),
        addExerciseToGoal = perfil.addExerciseToGoal,
        proteinG = umaCasa(proteina),
        proteinTargetG = perfil.proteinGTarget,
        carbsG = umaCasa(itens.sumOf { it.carbsG }),
        carbsTargetG = perfil.carbsGTarget,
        fatG = umaCasa(itens.sumOf { it.fatG }),
        fatTargetG = perfil.fatGTarget,
        fiberG = umaCasa(itens.sumOf { it.fiberG }),
        sodiumMg = arredondar(itens.sumOf { it.sodiumMg }).toDouble(),
        waterTargetMl = perfil.waterMlTarget,
        meals = refeicoes,
        insight = when {
            consumidas <= 0 -> null
            parteProteina >= 0.9 && restam >= 0 ->
                "Excelente ritmo: proteína perto da meta dentro das calorias do dia."
            parteProteina < 0.55 && consumidas > meta * 0.5 -> {
                val faltam = max(10, arredondar(perfil.proteinGTarget - proteina))
                "Faltam $faltam g de proteína hoje — boa hora para uma opção proteica."
            }
            waterMl < perfil.waterMlTarget * 0.45 ->
                "Hidratação abaixo da metade da meta. Que tal registrar um copo de água?"
            restam < -120 -> "Você passou um pouco da meta hoje — tudo bem, retome o ritmo amanhã."
            else -> null
        },
    )
}

/** Nutrientes de [gramas] de um alimento. */
fun Alimento.porcao(id: String, refeicaoId: String, gramas: Double, medida: String, quantidade: Double): ItemRefeicao {
    val parte = gramas / 100
    return ItemRefeicao(
        id = id,
        mealSlotId = refeicaoId,
        foodId = this.id.takeUnless { soDoAparelho },
        foodName = name,
        servingLabel = medida,
        quantity = quantidade,
        gramsTotal = gramas,
        kcal = umaCasa(kcalPer100 * parte),
        proteinG = umaCasa(proteinPer100 * parte),
        carbsG = umaCasa(carbsPer100 * parte),
        fatG = umaCasa(fatPer100 * parte),
        fiberG = umaCasa(fiberPer100 * parte),
        sodiumMg = umaCasa(sodiumMgPer100 * parte),
    )
}

fun ItemRefeicao.comPorcao(medida: String, quantidade: Double, gramas: Double): ItemRefeicao {
    val escala = gramas / max(gramsTotal, 0.01)
    return copy(
        servingLabel = medida,
        quantity = quantidade,
        gramsTotal = gramas,
        kcal = umaCasa(kcal * escala),
        proteinG = umaCasa(proteinG * escala),
        carbsG = umaCasa(carbsG * escala),
        fatG = umaCasa(fatG * escala),
        fiberG = umaCasa(fiberG * escala),
        sodiumMg = umaCasa(sodiumMg * escala),
    )
}

/* Força ------------------------------------------------------------------------------------------ */

/** Carga máxima estimada para uma repetição (Epley). */
fun umaRepeticao(pesoKg: Double?, repeticoes: Int?): Double? {
    if (pesoKg == null || repeticoes == null || pesoKg <= 0 || repeticoes <= 0) return null
    val estimada = if (repeticoes == 1) pesoKg else pesoKg * (1 + repeticoes / 30.0)
    return (estimada * 100).roundToLong() / 100.0
}

fun porcento(valor: Double, total: Double): Int = if (total > 0) (valor / total * 100).roundToInt() else 0
