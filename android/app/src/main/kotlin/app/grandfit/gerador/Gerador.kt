package app.grandfit.gerador

import app.grandfit.dados.Exercicio
import app.grandfit.dados.SerieAnterior
import app.grandfit.dados.Treino
import kotlinx.serialization.Serializable
import java.time.LocalDate
import java.time.temporal.ChronoUnit
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/** Exercício do catálogo, com o que o gerador precisa saber dele. */
@Serializable
data class ItemCatalogo(
    val id: String,
    val slug: String,
    val namePt: String,
    val muscleGroup: String,
    val primaryMuscles: List<String> = emptyList(),
    val secondaryMuscles: List<String> = emptyList(),
    val equipment: String,
    val trackingMode: String,
    val level: String,
    val metValue: Double = 5.0,
    val instructionsPt: List<String> = emptyList(),
    val commonMistakesPt: List<String> = emptyList(),
    val mediaKind: String = "svg",
    val mediaUrl: String? = null,
    val posterUrl: String? = null,
    val mechanic: String,
    val movementPattern: String,
    val variationFamily: String,
    val requirements: List<String> = emptyList(),
    val isUnilateral: Boolean = false,
    val generatorStatus: String,
    val popularityScore: Double = 0.0,
) {
    /** Junta o que a pessoa já fez com o exercício: última carga, recordes, favorito e nota. */
    fun paraTreino(conhecido: Exercicio?, ultimas: List<SerieAnterior> = emptyList()) = Exercicio(
        id = id, slug = slug, namePt = namePt, muscleGroup = muscleGroup, primaryMuscles = primaryMuscles,
        secondaryMuscles = secondaryMuscles, equipment = equipment, trackingMode = trackingMode, level = level,
        metValue = metValue, instructionsPt = instructionsPt, commonMistakesPt = commonMistakesPt,
        mediaKind = mediaKind, mediaUrl = mediaUrl, posterUrl = posterUrl,
        isFavorite = conhecido?.isFavorite ?: false,
        bestWeightKg = conhecido?.bestWeightKg,
        best1rmKg = conhecido?.best1rmKg,
        lastSessionSets = conhecido?.lastSessionSets?.ifEmpty { null } ?: ultimas,
        pinnedNote = conhecido?.pinnedNote,
    )
}

@Serializable
data class Catalogo(val version: String, val items: List<ItemCatalogo>)

data class Escolhas(
    val partes: Set<Parte>,
    val equipamentos: Set<Equipamento>,
    val apoios: Set<Apoio>,
    val nivel: Nivel,
    val foco: Foco,
    val minutos: Int,
)

data class Contexto(
    /** Exercício → dias desde a última vez, só dos últimos 28 dias. */
    val ultimaVez: Map<String, Int> = emptyMap(),
    /** Parte do corpo → dias desde o último treino dela. */
    val ultimoTreino: Map<Parte, Int> = emptyMap(),
    val favoritos: Set<String> = emptySet(),
    /** O treino mostrado logo antes, para `Gerar outro`. */
    val recemMostrados: Set<String> = emptySet(),
    val menorDeIdade: Boolean = false,
)

data class Planejado(
    val id: String,
    val slug: String,
    val parte: Parte,
    val dose: Dose,
    val porTempo: Boolean,
    val umLado: Boolean,
)

sealed interface Observacao {
    /** Faltou exercício para a parte com o equipamento e a experiência informados. */
    data class Falta(val partes: List<Parte>, val incluir: Equipamento?) : Observacao

    /** Havia exercício, mas o tempo acabou. */
    data class SemTempo(val partes: List<Parte>) : Observacao

    /** O limite por parte chegou antes do tempo pedido. */
    data class MaisCurto(val somar: List<Parte>) : Observacao
    data object ForcaPedeCarga : Observacao
    data class TreinadaHaPouco(val partes: List<Parte>, val dias: Int) : Observacao
}

data class Plano(
    val sorteio: Int,
    val corpoInteiro: Boolean,
    val itens: List<Planejado>,
    val segundos: Int,
    val observacoes: List<Observacao>,
)

private val ORDEM_NIVEL = mapOf("beginner" to 0, "intermediate" to 1, "advanced" to 2)
private val BASE = setOf("quads", "hamstrings", "glutes", "back", "chest")
private val FINAIS = setOf("core", "calves", "forearms")

private val ItemCatalogo.nivel: Int get() = ORDEM_NIVEL[level] ?: Int.MAX_VALUE
private val ItemCatalogo.grande: Boolean get() = mechanic == "compound"
private val ItemCatalogo.porTempo: Boolean get() = trackingMode == "duration"

/** Exercícios que a pessoa pode fazer com o que marcou. */
fun disponiveis(catalogo: List<ItemCatalogo>, escolhas: Escolhas): List<ItemCatalogo> {
    val apoios = apoiosQueTem(escolhas.apoios)
    val equipamentos = escolhas.equipamentos.mapTo(HashSet()) { it.id }
    val nivel = escolhas.nivel.ordinal
    return catalogo.filter { ex ->
        ex.equipment in equipamentos && ex.nivel <= nivel &&
            (ex.generatorStatus == "eligible" || (ex.generatorStatus == "experienced_only" && nivel > 0)) &&
            apoios.containsAll(ex.requirements)
    }
}

fun doseDe(ex: ItemCatalogo, escolhas: Escolhas, menorDeIdade: Boolean = false): Dose {
    val series = if (escolhas.minutos == 20) 2 else 3
    if (ex.porTempo) {
        return if (escolhas.nivel == Nivel.Iniciante) Dose(series, 20, 30, 60) else Dose(series, 30, 45, 60)
    }
    // Um lado por vez pede equilíbrio: com carga de 4 a 6 repetições seria arriscado.
    val pesada = ex.grande && !(escolhas.foco == Foco.Forca && ex.isUnilateral)
    val dose = when (escolhas.foco) {
        Foco.Saude -> Dose(series, 10, 15, if (pesada) 75 else 60)
        Foco.Massa -> if (pesada) Dose(series, 8, 12, 90) else Dose(series, 10, 15, 60)
        // Iniciantes e menores de 18 anos não fazem séries de 4 a 6 repetições.
        Foco.Forca -> if (escolhas.nivel == Nivel.Iniciante || menorDeIdade) {
            if (pesada) Dose(series, 8, 12, 120) else Dose(series, 10, 15, 60)
        } else {
            if (pesada) Dose(series, 4, 6, 150) else Dose(series, 8, 12, 90)
        }
    }
    return if (ex.trackingMode == "bodyweight_reps") dose.copy(repsMin = 8, repsMax = 15) else dose
}

fun segundosDe(ex: ItemCatalogo, dose: Dose): Int {
    val esforco = dose.repsMax * (if (ex.porTempo) 1 else POR_REPETICAO) * (if (ex.isUnilateral) 2 else 1)
    return dose.series * esforco + (dose.series - 1) * dose.descanso + if (ex.grande) TROCA_GRANDE else TROCA_ISOLADO
}

private fun pontos(ex: ItemCatalogo, escolhas: Escolhas, contexto: Contexto, anterior: String?): Int {
    // Para quem é avançado, intermediário vale o mesmo: há poucos exercícios só de avançado.
    var total = if (ex.nivel >= min(escolhas.nivel.ordinal, 1)) 5 else 0
    if (ex.popularityScore > POPULARIDADE_DE_DESTAQUE) total += 15
    if (ex.id in contexto.favoritos) total += 12
    contexto.ultimaVez[ex.id]?.let { total += if (it <= 2) -25 else 8 }
    if (anterior != null && ex.equipment != anterior) total += 4
    if (ex.slug in contexto.recemMostrados) total -= 40
    return total
}

private fun ordenados(lista: List<ItemCatalogo>, escolhas: Escolhas, contexto: Contexto, anterior: String?) =
    lista.map { it to pontos(it, escolhas, contexto, anterior) }
        .sortedWith(compareByDescending<Pair<ItemCatalogo, Int>> { it.second }.thenBy { it.first.slug })

/** Número inteiro bem espalhado a partir do sorteio e da vaga (mulberry32). */
private fun sortear(sorteio: Int, vaga: Int): Long {
    var t = (sorteio + 1) * 0x9e3779b1.toInt() + (vaga + 1) * 0x6d2b79f5
    t = (t xor (t ushr 15)) * (t or 1)
    t = t xor (t + (t xor (t ushr 7)) * (t or 61))
    return (t xor (t ushr 14)).toLong() and 0xFFFFFFFFL
}

private fun faixa(ex: ItemCatalogo): Int = when {
    ex.muscleGroup in FINAIS -> 3
    !ex.grande -> 2
    ex.muscleGroup in BASE -> 0
    else -> 1
}

/** Movimentos grandes antes dos isolados e, na mesma faixa, uma parte de cada vez. */
private fun emOrdem(escolhidos: List<ItemCatalogo>): List<ItemCatalogo> {
    val voltas = HashMap<String, Int>()
    return escolhidos.map { ex ->
        val raia = "${faixa(ex)}-${ex.muscleGroup}"
        val volta = voltas.getOrDefault(raia, 0)
        voltas[raia] = volta + 1
        ex to faixa(ex) * 10_000 + volta * 100 + PRIORIDADE.indexOfFirst { it.id == ex.muscleGroup }
    }.sortedBy { it.second }.map { it.first }
}

private fun planejar(ex: ItemCatalogo, escolhas: Escolhas, menorDeIdade: Boolean) = Planejado(
    ex.id, ex.slug, Parte.de(ex.muscleGroup)!!, doseDe(ex, escolhas, menorDeIdade), ex.porTempo, ex.isUnilateral,
)

/** A mesma entrada com o mesmo sorteio dá sempre o mesmo treino. */
fun gerar(catalogo: List<ItemCatalogo>, escolhas: Escolhas, contexto: Contexto = Contexto(), sorteio: Int = 0): Plano {
    val usaveis = disponiveis(catalogo, escolhas)
    val limiteDeTempo = escolhas.minutos * 60 * TOLERANCIA
    val partes = PRIORIDADE.filter { it in escolhas.partes }
    val corpoInteiro = partes.size >= CORPO_INTEIRO_DESDE
    val limite = escolhas.nivel.porParte

    val escolhidos = mutableListOf<ItemCatalogo>()
    val familias = HashSet<String>()
    val porParte = HashMap<Parte, Int>()
    var segundos = AQUECIMENTO
    var acabouTempo = false

    /** Preenche uma vaga. Falso quando não há exercício ou o tempo não deixa. */
    fun preencher(parte: Parte, movimentos: List<String>): Boolean {
        val opcoes = usaveis.filter {
            it.muscleGroup == parte.id && it.movementPattern in movimentos && it.variationFamily !in familias
        }
        if (opcoes.isEmpty()) return false
        fun duracao(ex: ItemCatalogo) = segundosDe(ex, doseDe(ex, escolhas, contexto.menorDeIdade))
        val cabem = opcoes.filter { segundos + duracao(it) <= limiteDeTempo }
        if (cabem.isEmpty() || escolhidos.size >= MAXIMO_DE_EXERCICIOS) {
            acabouTempo = true
            return false
        }
        val lista = ordenados(cabem, escolhas, contexto, escolhidos.lastOrNull()?.equipment)
        val melhores = lista.filter { it.second >= lista[0].second - DISTANCIA_DO_SORTEIO }.take(TAMANHO_DO_SORTEIO)
        val ex = melhores[(sortear(sorteio, escolhidos.size) % melhores.size).toInt()].first
        escolhidos += ex
        familias += ex.variationFamily
        porParte.merge(parte, 1, Int::plus)
        segundos += duracao(ex)
        return true
    }

    if (corpoInteiro) for ((parte, movimentos) in CORPO_INTEIRO) if (parte in partes) preencher(parte, movimentos)
    // Uma vaga por parte em cada rodada, até o tempo ou o limite de cada parte acabar.
    val proxima = HashMap<Parte, Int>()
    for (rodada in 0 until limite) {
        for (parte in partes) {
            val feitos = porParte.getOrDefault(parte, 0)
            if (feitos > rodada || feitos >= limite) continue
            val receita = RECEITAS.getValue(parte)
            var vaga = proxima.getOrDefault(parte, 0)
            var preenchida = false
            while (!preenchida && vaga < receita.size) preenchida = preencher(parte, receita[vaga++])
            proxima[parte] = vaga
            // A receita acabou: repete os movimentos da parte com outra família.
            if (!preenchida) preencher(parte, receita.flatten())
        }
    }

    val itens = emOrdem(escolhidos).map { planejar(it, escolhas, contexto.menorDeIdade) }
    val ausentes = partes.filter { it !in porParte }
    val faltam = ausentes.filter { p -> usaveis.none { it.muscleGroup == p.id } }
    val semTempo = ausentes - faltam.toSet()
    val observacoes = buildList {
        if (faltam.isNotEmpty()) add(Observacao.Falta(faltam, melhorInclusao(catalogo, escolhas, faltam)))
        if (semTempo.isNotEmpty()) add(Observacao.SemTempo(semTempo))
        if (itens.isNotEmpty() && !acabouTempo && segundos < escolhas.minutos * 60 * 0.85) {
            add(Observacao.MaisCurto(partes.flatMap { COMBINA.getValue(it) }.distinct().filter { it !in partes }.take(2)))
        }
        if (escolhas.foco == Foco.Forca && escolhidos.any { it.trackingMode == "bodyweight_reps" }) {
            add(Observacao.ForcaPedeCarga)
        }
        for (dias in 0..1) {
            val recentes = partes.filter { it in porParte && contexto.ultimoTreino[it] == dias }
            if (recentes.isNotEmpty()) add(Observacao.TreinadaHaPouco(recentes, dias))
        }
    }
    return Plano(sorteio, corpoInteiro, itens, segundos, observacoes)
}

/** Equipamento que mais resolve o que faltou. Em empate, vale a ordem da tela: peso do corpo primeiro. */
private fun melhorInclusao(catalogo: List<ItemCatalogo>, escolhas: Escolhas, faltam: List<Parte>): Equipamento? =
    (Equipamento.entries - escolhas.equipamentos).map { e ->
        val extra = disponiveis(catalogo, escolhas.copy(equipamentos = setOf(e)))
        e to faltam.count { p -> extra.any { it.muscleGroup == p.id } }
    }.filter { it.second > 0 }.maxByOrNull { it.second }?.first

/** Até 5 opções para trocar um exercício: o mesmo movimento primeiro, depois outros da mesma parte. */
fun alternativas(
    catalogo: List<ItemCatalogo>,
    escolhas: Escolhas,
    plano: Plano,
    slug: String,
    contexto: Contexto = Contexto(),
): List<ItemCatalogo> {
    val atual = catalogo.firstOrNull { it.slug == slug } ?: return emptyList()
    val outros = plano.itens.mapTo(HashSet()) { it.slug } - slug
    val ocupadas = catalogo.filter { it.slug in outros }.mapTo(HashSet()) { it.variationFamily }
    val opcoes = disponiveis(catalogo, escolhas).filter {
        it.slug != slug && it.muscleGroup == atual.muscleGroup && it.variationFamily !in ocupadas
    }
    // Mesmo movimento, depois mesmo tipo (grande ou isolado), depois o resto da mesma parte.
    fun distancia(ex: ItemCatalogo) =
        if (ex.movementPattern == atual.movementPattern) 0 else if (ex.mechanic == atual.mechanic) 1 else 2
    return (0..2)
        .flatMap { passo -> ordenados(opcoes.filter { distancia(it) == passo }, escolhas, contexto, null) }
        .take(5).map { it.first }
}

/** Troca um exercício e refaz séries, descanso e tempo. A ordem do treino não muda. */
fun trocar(
    catalogo: List<ItemCatalogo>,
    escolhas: Escolhas,
    plano: Plano,
    slug: String,
    novo: ItemCatalogo,
    menorDeIdade: Boolean = false,
): Plano {
    val itens = plano.itens.map { if (it.slug == slug) planejar(novo, escolhas, menorDeIdade).copy(parte = it.parte) else it }
    val porSlug = catalogo.associateBy { it.slug }
    val segundos = AQUECIMENTO + itens.sumOf { i -> porSlug[i.slug]?.let { segundosDe(it, i.dose) } ?: 0 }
    return plano.copy(itens = itens, segundos = segundos)
}

/** Tempo mostrado na tela, de 5 em 5 minutos. Dentro da tolerância, vale o que a pessoa pediu. */
fun minutosNaTela(segundos: Int, pedido: Int): Int {
    if (abs(segundos - pedido * 60) <= pedido * 60 * (TOLERANCIA - 1)) return pedido
    return max(5, (segundos / 300.0).roundToInt() * 5)
}

/* O que o gerador aproveita dos treinos já feitos ------------------------------------------------ */

data class HistoricoDeTreino(
    val ultimaVez: Map<String, Int>,
    val ultimoTreino: Map<Parte, Int>,
    /** Exercício → séries da última vez, para repetir a carga. */
    val ultimasSeries: Map<String, List<SerieAnterior>>,
)

/** Lê os últimos 28 dias. Treino com data no futuro é ignorado. */
fun lerHistorico(treinos: List<Treino>, hoje: LocalDate): HistoricoDeTreino {
    val vez = HashMap<String, Int>()
    val treino = HashMap<Parte, Int>()
    val series = HashMap<String, List<SerieAnterior>>()
    for (t in treinos.sortedWith(compareByDescending<Treino> { it.logDate }.thenByDescending { it.startedAt })) {
        val dias = ChronoUnit.DAYS.between(LocalDate.parse(t.logDate), hoje).toInt()
        if (dias !in 0..28) continue
        for (ex in t.exercises) {
            vez.putIfAbsent(ex.exerciseId, dias)
            if (ex.sets.isNotEmpty()) {
                series.putIfAbsent(
                    ex.exerciseId,
                    ex.sets.map { SerieAnterior(it.setNumber, it.setType, it.weightKg, it.reps, it.durationSec, it.distanceM) },
                )
            }
            Parte.de(ex.muscleGroup)?.let { treino.putIfAbsent(it, dias) }
        }
    }
    return HistoricoDeTreino(vez, treino, series)
}

/**
 * Até duas partes grandes sem nenhum exercício nos últimos 7 dias.
 * Quem não treinou na semana não recebe sugestão: tudo estaria "faltando".
 */
fun paradasNaSemana(historico: HistoricoDeTreino): List<Parte> {
    fun treinada(p: Parte) = (historico.ultimoTreino[p] ?: 7) < 7
    if (Parte.entries.none(::treinada)) return emptyList()
    return EQUILIBRIO.filterNot(::treinada).take(2)
}
