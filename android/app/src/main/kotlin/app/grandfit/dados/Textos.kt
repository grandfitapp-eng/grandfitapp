package app.grandfit.dados

import java.math.BigDecimal
import java.security.SecureRandom
import java.text.Normalizer
import java.text.NumberFormat
import java.time.DateTimeException
import java.time.DayOfWeek
import java.time.Duration
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.util.Locale
import java.util.UUID
import kotlin.math.roundToLong

private val BRASIL: Locale = Locale.forLanguageTag("pt-BR")
val DIAS = listOf("Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb")
val LETRAS = listOf("D", "S", "T", "Q", "Q", "S", "S")
val MESES = listOf("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
private val ACENTOS = Regex("\\p{Mn}+")
private val SORTE = SecureRandom()

val MESES_INTEIROS = listOf(
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
)

/** Identificador em ordem de criação (UUID versão 7), como o do servidor. */
fun novoId(agora: Long = System.currentTimeMillis()): String {
    val alto = (agora shl 16) or 0x7000L or (SORTE.nextLong() and 0x0FFFL)
    val baixo = (SORTE.nextLong() and 0x3FFFFFFFFFFFFFFFL) or Long.MIN_VALUE
    return UUID(alto, baixo).toString()
}

/** Posição na semana que começa no domingo. */
val LocalDate.casa: Int get() = if (dayOfWeek == DayOfWeek.SUNDAY) 0 else dayOfWeek.value

data class TituloDoDia(val titulo: String, val detalhe: String)

fun tituloDoDia(dia: LocalDate, hoje: LocalDate = LocalDate.now()): TituloDoDia {
    val curto = dataCurta(dia)
    val semana = DIAS[dia.casa]
    return when (dia) {
        hoje -> TituloDoDia("Hoje", "$semana, $curto")
        hoje.minusDays(1) -> TituloDoDia("Ontem", "$semana, $curto")
        hoje.plusDays(1) -> TituloDoDia("Amanhã", "$semana, $curto")
        else -> TituloDoDia(curto, semana)
    }
}

fun dataCurta(dia: LocalDate): String = "${dia.dayOfMonth} ${MESES[dia.monthValue - 1]}"

fun dataCurta(iso: String): String = dataCurta(LocalDate.parse(iso.take(10)))

/** `agora`, `há 5 min`, `há 3 h` ou a data. */
fun haQuanto(iso: String, agora: Instant = Instant.now()): String {
    val quando = try {
        Instant.parse(iso)
    } catch (_: DateTimeException) {
        return ""
    }
    val minutos = (Duration.between(quando, agora).seconds.coerceAtLeast(0) / 60.0).roundToLong()
    val horas = (minutos / 60.0).roundToLong()
    return when {
        minutos < 1 -> "agora"
        minutos < 60 -> "há $minutos min"
        horas < 24 -> "há $horas h"
        else -> dataCurta(quando.atZone(ZoneId.systemDefault()).toLocalDate())
    }
}

/** Dias do mês, com vazios antes do dia 1 para alinhar com a semana. */
fun casasDoMes(ano: Int, mes: Int): List<LocalDate?> {
    val primeiro = LocalDate.of(ano, mes, 1)
    return List(primeiro.casa) { null } + (1..primeiro.lengthOfMonth()).map { primeiro.withDayOfMonth(it) }
}

fun inteiro(valor: Double): String = NumberFormat.getIntegerInstance(BRASIL).format(valor.roundToLong())

fun inteiro(valor: Int): String = NumberFormat.getIntegerInstance(BRASIL).format(valor)

fun decimal(valor: Double, casas: Int = 1): String = NumberFormat.getNumberInstance(BRASIL).run {
    minimumFractionDigits = casas
    maximumFractionDigits = casas
    format(valor)
}

/** Só mostra casas decimais quando existem: `62,5` e `60`. */
fun numero(valor: Double, casas: Int = 1): String = NumberFormat.getNumberInstance(BRASIL).run {
    maximumFractionDigits = casas
    format(valor)
}

/** O que aparece no campo ao editar: sem separador de milhar. */
fun paraCampo(valor: Double?): String =
    valor?.let { BigDecimal.valueOf(it).stripTrailingZeros().toPlainString().replace('.', ',') }.orEmpty()

private val NUMERO = Regex("^\\d+(\\.\\d+)?$")

/** Lê `78,4` ou `78.4`. */
fun lerNumero(texto: String): Double? =
    texto.trim().replace(',', '.').takeIf(NUMERO::matches)?.toDouble()

fun series(n: Int): String = if (n == 1) "1 série" else "${inteiro(n)} séries"

fun quantos(n: Int, um: String, varios: String): String = "${inteiro(n)} ${if (n == 1) um else varios}"

fun semAcento(texto: String): String =
    Normalizer.normalize(texto, Normalizer.Form.NFD).replace(ACENTOS, "").lowercase(BRASIL).trim()

/** Coloca as barras enquanto a pessoa digita: `15041997` vira `15/04/1997`. */
fun mascaraData(texto: String): String {
    val d = texto.filter(Char::isDigit).take(8)
    return listOf(d.take(2), d.drop(2).take(2), d.drop(4)).filter { it.isNotEmpty() }.joinToString("/")
}

private val DATA = Regex("^(\\d{2})/(\\d{2})/(\\d{4})$")

/** `15/04/1997` para `1997-04-15`. Nulo quando a data não existe. */
fun isoDeData(texto: String): String? {
    val (dia, mes, ano) = DATA.find(texto)?.destructured ?: return null
    return try {
        LocalDate.of(ano.toInt(), mes.toInt(), dia.toInt()).toString()
    } catch (_: DateTimeException) {
        null
    }
}

fun dataDeIso(iso: String): String = iso.split("-").reversed().joinToString("/")

/** `62` vira `1:02`; acima de uma hora, `1:02:03`. */
fun relogio(segundos: Int): String {
    val h = segundos / 3600
    val m = segundos % 3600 / 60
    val s = (segundos % 60).toString().padStart(2, '0')
    return if (h > 0) "$h:${m.toString().padStart(2, '0')}:$s" else "$m:$s"
}

/** Medidas que chegam em inglês do Open Food Facts, como `1 portion (100 g)` ou `100gm`. */
private val MEDIDAS = listOf(
    Triple("portions?|servings?", "porção", "porções"),
    Triple("slices?", "fatia", "fatias"),
    Triple("cups?", "xícara", "xícaras"),
    Triple("bottles?", "garrafa", "garrafas"),
    Triple("cans?", "lata", "latas"),
    Triple("pieces?|units?", "unidade", "unidades"),
    Triple("tablespoons?|tbsp", "colher de sopa", "colheres de sopa"),
    Triple("teaspoons?|tsp", "colher de chá", "colheres de chá"),
).map { (palavra, um, varios) ->
    Triple(Regex("(\\d+(?:[.,]\\d+)?)?(\\s*)\\b(?:$palavra)\\b", RegexOption.IGNORE_CASE), um, varios)
}
private val GRAMAS = Regex("(\\d)\\s*(?:gm|grams?|gr|g)\\b", RegexOption.IGNORE_CASE)
private val MILILITROS = Regex("(\\d)\\s*ml\\b", RegexOption.IGNORE_CASE)
private val PONTO = Regex("(\\d+)\\.(\\d+)(?= (?:g|ml)\\b)")

fun medidaEmPortugues(texto: String): String {
    var saida = texto.trim().replace(GRAMAS, "$1 g").replace(MILILITROS, "$1 ml").replace(PONTO) {
        val (inteiros, centavos) = it.destructured
        if (centavos.toInt() == 0) inteiros else "$inteiros,$centavos"
    }
    for ((busca, um, varios) in MEDIDAS) {
        saida = saida.replace(busca) {
            val n = it.groups[1]?.value
            val plural = n != null && n.replace(',', '.').toDouble() >= 2
            "${n.orEmpty()}${if (n != null) " " else it.groupValues[2]}${if (plural) varios else um}"
        }
    }
    return saida
}

val MUSCULOS = linkedMapOf(
    "chest" to "Peito",
    "back" to "Costas",
    "quads" to "Quadríceps",
    "hamstrings" to "Posterior de coxa",
    "glutes" to "Glúteos",
    "shoulders" to "Ombros",
    "biceps" to "Bíceps",
    "triceps" to "Tríceps",
    "forearms" to "Antebraços",
    "core" to "Core / Abdômen",
    "calves" to "Panturrilha",
    "cardio" to "Cardio",
    "mobility" to "Mobilidade",
)

/** Nos filtros, os nomes são os curtos do app do navegador. */
val FILTRO_MUSCULOS = listOf("all" to "Todos") + MUSCULOS.map { (id, nome) ->
    id to when (id) {
        "hamstrings" -> "Posterior"
        "core" -> "Core"
        else -> nome
    }
}

val EQUIPAMENTOS = linkedMapOf(
    "bodyweight" to "Sem equipamento",
    "dumbbell" to "Halteres",
    "barbell" to "Barra",
    "machine" to "Máquina",
    "cable" to "Polia",
    "kettlebell" to "Kettlebell",
    "band" to "Elástico",
    "bench" to "Banco",
    "other" to "Acessório",
)

val FILTRO_EQUIPAMENTOS = listOf(
    "all" to "Todos",
    "bodyweight" to "Sem equip.",
    "dumbbell" to "Halteres",
    "barbell" to "Barra",
    "machine" to "Máquinas",
    "cable" to "Polia",
    "kettlebell" to "Kettlebell",
    "band" to "Elástico",
    "other" to "Acessórios",
)

fun musculo(id: String): String = MUSCULOS[id] ?: id

fun equipamento(id: String): String = EQUIPAMENTOS[id] ?: id
