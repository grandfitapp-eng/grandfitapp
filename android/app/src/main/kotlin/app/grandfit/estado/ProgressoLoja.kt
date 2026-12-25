package app.grandfit.estado

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.grandfit.dados.AlimentoFrequente
import app.grandfit.dados.CaloriasDoDia
import app.grandfit.dados.Conquista
import app.grandfit.dados.DIAS
import app.grandfit.dados.Diario
import app.grandfit.dados.MediaMacros
import app.grandfit.dados.Nutriente
import app.grandfit.dados.ParteDaRefeicao
import app.grandfit.dados.Perfil
import app.grandfit.dados.Pesagem
import app.grandfit.dados.RecusaApi
import app.grandfit.dados.Resumo
import app.grandfit.dados.SemConexao
import app.grandfit.dados.arredondar
import app.grandfit.dados.casa
import app.grandfit.dados.corpo
import app.grandfit.dados.decimal
import app.grandfit.dados.imcDe
import app.grandfit.dados.novoId
import app.grandfit.dados.porcento
import app.grandfit.dados.umaCasa
import java.time.LocalDate
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToLong

/** Peso, gráficos e conquistas. */
class ProgressoLoja(private val loja: Loja) {
    /** `7d`, `30d` ou `90d`. */
    var periodo by mutableStateOf("30d")
        private set
    var resumo by mutableStateOf(Resumo())
        private set
    var pesagens by mutableStateOf(emptyList<Pesagem>())
        private set
    var conquistas by mutableStateOf(emptyList<Conquista>())
        private set

    suspend fun abrir() {
        pesagens = loja.arquivos.ler<List<Pesagem>>(PESOS).orEmpty()
        resumo = loja.arquivos.ler<Resumo>(RESUMO) ?: calcular()
        conquistas = conquistasLocais(loja.diario.dias.values, loja.diario.hoje.streakDays, pesagens.size)
    }

    fun zerar() {
        periodo = "30d"
        pesagens = emptyList()
        resumo = calcular()
        conquistas = emptyList()
    }

    private fun calcular() =
        resumoLocal(periodo, loja.diario.dias, pesagens, loja.perfil, loja.diario.hoje.streakDays, LocalDate.now())

    /** O diário mudou neste aparelho. */
    fun refazer() {
        resumo = calcular()
        conquistas = conquistasLocais(loja.diario.dias.values, loja.diario.hoje.streakDays, pesagens.size)
    }

    suspend fun receber(novo: Resumo) {
        resumo = novo
        pesagens = novo.weightSeries
        loja.arquivos.guardarLogo(RESUMO, novo)
        loja.arquivos.guardarLogo(PESOS, pesagens)
    }

    suspend fun escolherPeriodo(novo: String) {
        periodo = novo
        buscar()
    }

    suspend fun buscar() {
        if (loja.conta == null || !loja.internet.ligada) {
            resumo = calcular()
            return
        }
        try {
            loja.enviar()
            val pedido = periodo
            val marca = loja.fila.marca
            val novo = loja.api.ler<Resumo>("/analytics/summary?range=$pedido")
            when {
                periodo != pedido -> Unit
                loja.mudouDesde(marca) -> resumo = calcular()
                else -> receber(novo)
            }
            conquistas = loja.api.ler("/milestones")
        } catch (_: SemConexao) {
            resumo = calcular()
        } catch (_: RecusaApi) {
            resumo = calcular()
        }
    }

    suspend fun registrarPeso(p: Pesagem) {
        val nova = p.copy(id = novoId(), movingAvg7d = p.weightKg)
        pesagens = (pesagens.filterNot { it.logDate == p.logDate } + nova).sortedBy { it.logDate }
        if (pesagens.last() === nova) loja.trocarPerfil(loja.perfil.copy(currentWeightKg = p.weightKg))
        refazer()
        loja.arquivos.guardarLogo(PESOS, pesagens)
        loja.avisar("Peso ${decimal(p.weightKg)} kg salvo")
        loja.registrar(
            "weight.upsert",
            corpo(
                "logDate" to p.logDate, "weightKg" to p.weightKg, "waistCm" to p.waistCm, "hipCm" to p.hipCm,
                "armCm" to p.armCm, "bodyFatPct" to p.bodyFatPct,
            ),
        )
    }

    private companion object {
        const val PESOS = "pesos.json"
        const val RESUMO = "resumo.json"
    }
}

/** O mesmo resumo do servidor, com o que está guardado no aparelho. */
fun resumoLocal(
    periodo: String,
    dias: Map<String, Diario>,
    pesagens: List<Pesagem>,
    perfil: Perfil,
    sequencia: Int,
    hoje: LocalDate,
): Resumo {
    val quantos = periodo.dropLast(1).toInt()
    val inicio = hoje.minusDays(quantos - 1L).toString()
    val noPeriodo = pesagens.filter { it.logDate >= inicio }
    val serie = noPeriodo.mapIndexed { i, p ->
        val ultimas = noPeriodo.subList(max(0, i - 6), i + 1)
        p.copy(movingAvg7d = (ultimas.sumOf { it.weightKg } / ultimas.size * 100).roundToLong() / 100.0)
    }
    val inicial = pesagens.firstOrNull()?.weightKg ?: perfil.currentWeightKg
    val atual = serie.lastOrNull()?.weightKg ?: perfil.currentWeightKg
    val mudou = umaCasa(atual - (serie.firstOrNull()?.weightKg ?: atual))
    val imc = imcDe(perfil.heightCm, atual)

    val limite = perfil.dailyKcalTarget * 1.05
    val semana = (6L downTo 0L).map { hoje.minusDays(it) }.map { data ->
        val kcal = dias[data.toString()]?.consumedKcal ?: 0.0
        CaloriasDoDia(data.toString(), if (data == hoje) "Hoje" else DIAS[data.casa], kcal, kcal > limite, data == hoje)
    }

    val usados = dias.values.filter { it.date in inicio..hoje.toString() && it.consumedKcal > 0 }
    val n = max(1, usados.size)
    fun media(de: (Diario) -> Double) = arredondar(usados.sumOf(de) / n)
    val p = media { it.proteinG }
    val c = media { it.carbsG }
    val g = media { it.fatG }
    val fibras = media { it.fiberG }
    val sodio = media { it.sodiumMg }
    val kcalMacros = max(1, p * 4 + c * 4 + g * 9)
    val parteP = arredondar(p * 400.0 / kcalMacros)
    val parteG = arredondar(g * 900.0 / kcalMacros)
    val totalKcal = max(1.0, usados.sumOf { it.consumedKcal })
    fun nutriente(id: String, nome: String, unidade: String, valor: Int, meta: Double) = Nutriente(
        id, nome, unidade, valor.toDouble(), arredondar(meta).toDouble(), porcento(valor.toDouble(), meta).toDouble(),
    )

    return Resumo(
        range = periodo,
        dailyKcalTarget = perfil.dailyKcalTarget,
        avgKcal = arredondar(usados.sumOf { it.consumedKcal } / n).toDouble(),
        daysOnTarget = semana.count { it.kcal > 0 && !it.overTarget },
        totalDaysTracked = usados.size,
        streakDays = sequencia,
        initialWeightKg = inicial,
        currentWeightKg = atual,
        targetWeightKg = perfil.targetWeightKg,
        lostWeightKg = umaCasa(inicial - atual),
        remainingWeightKg = perfil.targetWeightKg?.let { umaCasa(abs(atual - it)) },
        bmi = imc,
        bmiLabel = when {
            imc < 18.5 -> "Abaixo do peso"
            imc < 25 -> "Normal"
            imc < 30 -> "Sobrepeso"
            else -> "Obesidade"
        },
        weightDeltaKg = mudou,
        weeklyPaceKg = (mudou / max(1.0, quantos / 7.0) * 100).roundToLong() / 100.0,
        weightSeries = serie,
        calorieSeries = semana,
        macros = if (p + c + g == 0) MediaMacros() else MediaMacros(
            p.toDouble(), c.toDouble(), g.toDouble(),
            parteP.toDouble(), max(0, 100 - parteP - parteG).toDouble(), parteG.toDouble(),
        ),
        mealBreakdown = usados.flatMap { it.meals }.filter { it.totalKcal > 0 }.groupBy { it.name }
            .map { (nome, l) ->
                val soma = l.sumOf { it.totalKcal }
                ParteDaRefeicao(l.first().slug, nome, arredondar(soma).toDouble(), porcento(soma, totalKcal).toDouble())
            }.sortedByDescending { it.kcal },
        topFoods = usados.flatMap { it.meals }.flatMap { it.entries }.groupBy { it.foodName }
            .map { (nome, l) ->
                val soma = l.sumOf { it.kcal }
                AlimentoFrequente(
                    nome, l.size, arredondar(soma).toDouble(), arredondar(soma / l.size).toDouble(),
                    porcento(soma, totalKcal).toDouble(),
                )
            }.sortedByDescending { it.totalKcal }.take(8),
        nutrients = listOf(
            nutriente("protein", "Proteína", "g", p, perfil.proteinGTarget),
            nutriente("carbs", "Carboidratos", "g", c, perfil.carbsGTarget),
            nutriente("fat", "Gorduras", "g", g, perfil.fatGTarget),
            nutriente("fiber", "Fibras", "g", fibras, 28.0),
            nutriente("sodium", "Sódio", "mg", sodio, 2300.0),
        ),
    )
}

fun conquistasLocais(dias: Collection<Diario>, sequencia: Int, pesagens: Int): List<Conquista> {
    val registros = dias.sumOf { d -> d.meals.sumOf { it.entries.size } }
    val comAgua = dias.count { it.waterMl > 0 }
    val exercicios = dias.sumOf { it.exercises.size }
    fun c(id: String, titulo: String, texto: String, tipo: String, tem: Int, alvo: Int) =
        Conquista(id, titulo, texto, tipo, tem >= alvo, min(tem, alvo), alvo)
    return listOf(
        c("first_log", "Primeiro registro", "Registre seu primeiro alimento no diário", "diario", registros, 1),
        c("ten_logs", "Ritmo em movimento", "Acumule 10 registros no diário alimentar", "diario", registros, 10),
        c("streak_3", "Constância 3 dias", "3 dias seguidos registrando o diário", "sequencia", sequencia, 3),
        c("streak_7", "Semana completa", "7 dias seguidos de constância", "sequencia", sequencia, 7),
        c("streak_14", "Rotina sólida", "14 dias seguidos sem quebrar o hábito", "sequencia", sequencia, 14),
        c("streak_30", "Mês consistente", "30 dias seguidos de diário ativo", "sequencia", sequencia, 30),
        c("first_weight", "Ponto de partida", "Registre sua primeira pesagem", "peso", pesagens, 1),
        c("five_weights", "Evolução acompanhada", "Registre 5 pesagens ao longo do tempo", "peso", pesagens, 5),
        c("water_5", "Hidratação em dia", "Registre água em 5 dias diferentes", "rotina", comAgua, 5),
        c("exercise_3", "Corpo em movimento", "Registre 3 sessões de exercício", "rotina", exercicios, 3),
    )
}
