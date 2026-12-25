package app.grandfit.ui

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.PathMeasure
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import app.grandfit.dados.CaloriasDoDia
import app.grandfit.dados.arredondar
import app.grandfit.dados.decimal
import app.grandfit.dados.inteiro
import app.grandfit.dados.umaCasa
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.max

/*
 * Os gráficos do app do navegador, no mesmo quadro de 320 pontos de largura.
 */

private const val LARGURA = 320f

private enum class Ancora { Inicio, Meio, Fim }

/** Escreve com [y] na linha de base, como no SVG. */
private fun DrawScope.escrever(
    medidor: TextMeasurer, texto: String, x: Float, y: Float, cor: Color, tamanho: Float = 9.5f, peso: Int = 400, ancora: Ancora = Ancora.Inicio,
) {
    val m = medidor.measure(texto, TextStyle(cor, tamanho.toSp(), FontWeight(peso), fontFeatureSettings = "tnum"), softWrap = false)
    val desvio = when (ancora) {
        Ancora.Inicio -> 0f
        Ancora.Meio -> m.size.width / 2f
        Ancora.Fim -> m.size.width.toFloat()
    }
    drawText(m, topLeft = Offset(x - desvio, y - m.firstBaseline))
}

/** Desenha no quadro de 320 pontos, com [passo] indo de 0 a 1 na entrada. */
@Composable
private fun Quadro(altura: Float, descricao: String, chave: Any?, modifier: Modifier = Modifier, desenho: DrawScope.(Float) -> Unit) {
    val passo = remember(chave) { Animatable(0f) }
    LaunchedEffect(chave) { passo.animateTo(1f, tween(520, easing = Suave)) }
    Canvas(modifier.fillMaxWidth().aspectRatio(LARGURA / altura).semantics { contentDescription = descricao }) {
        scale(size.width / LARGURA, Offset.Zero) { desenho(passo.value) }
    }
}

@Composable
fun BarrasDeCalorias(dias: List<CaloriasDoDia>, meta: Int) {
    val c = cores
    val medidor = rememberTextMeasurer(24)
    val descricao = "Calorias nos últimos 7 dias, com meta de ${inteiro(meta)}: " +
        dias.joinToString(", ") { "${it.label} ${if (it.kcal > 0) inteiro(it.kcal) else "sem registro"}" }
    Quadro(128f, descricao, dias) { passo ->
        val maior = max(max(meta * 1.25, dias.maxOfOrNull { it.kcal } ?: 0.0), 1000.0)
        val base = 104f
        val campo = base - 22f
        val linhaMeta = base - (meta / maior).toFloat() * campo
        drawLine(c.inkTertiary.copy(alpha = 0.65f), Offset(8f, linhaMeta), Offset(312f, linhaMeta), 1f, pathEffect = PathEffect.dashPathEffect(floatArrayOf(3f, 3f)))
        dias.forEachIndexed { i, d ->
            val x = 24f + i * 45.3f
            val altura = (if (d.kcal > 0) max(4f, (d.kcal / maior).toFloat() * campo) else 3f) * passo
            val cor = when {
                d.kcal == 0.0 -> c.bgWell
                d.overTarget -> c.signalOver
                d.isToday -> c.accent
                else -> lerp(c.bgWell, c.accent, 0.55f)
            }
            drawRoundRect(cor, Offset(x - 7, base - altura), Size(14f, altura), CornerRadius(7f, minOf(7f, altura / 2)))
            if (d.kcal > 0) {
                val valor = if (d.kcal >= 1000) "${decimal(d.kcal / 1000)}k" else "${arredondar(d.kcal)}"
                escrever(medidor, valor, x, max(12f, base - altura - 5), if (d.overTarget) c.signalOver else c.inkSecondary, peso = 600, ancora = Ancora.Meio)
            }
            escrever(medidor, d.label, x, 121f, if (d.isToday) c.accent else c.inkTertiary, 10f, if (d.isToday) 700 else 500, Ancora.Meio)
        }
        escrever(medidor, "Meta ${inteiro(meta)}", 312f, max(10f, linhaMeta - 4), c.inkSecondary, peso = 600, ancora = Ancora.Fim)
    }
}

/** Um ponto da linha: o dia, como `05/12`, e o valor. */
data class Ponto(val dia: String, val valor: Double)

private const val X0 = 38f
private const val X1 = 306f
private const val Y0 = 14f
private const val Y1 = 104f

/** Linha com a área suave embaixo. [folga]: espaço mínimo acima e abaixo dos valores. */
@Composable
fun LinhaDoTempo(pontos: List<Ponto>, descricao: String, meta: Double? = null, folga: Double = 0.8, comPontos: Boolean = false) {
    val c = cores
    val medidor = rememberTextMeasurer(24)
    Quadro(if (comPontos) 132f else 128f, descricao, pontos) { passo ->
        val valores = pontos.map { it.valor } + listOfNotNull(meta)
        val sobra = max(folga, (valores.max() - valores.min()) * 0.25)
        val menor = if (comPontos) max(0.0, floor(valores.min() - sobra)) else floor((valores.min() - sobra) * 10) / 10
        val maior = if (comPontos) ceil(valores.max() + sobra) else ceil((valores.max() + sobra) * 10) / 10
        val tamanho = max(if (comPontos) 1.0 else 0.5, maior - menor)
        fun y(v: Double) = Y1 - ((v - menor) / tamanho).toFloat() * (Y1 - Y0)
        fun x(i: Int) = X0 + (X1 - X0) * i / (pontos.size - 1).coerceAtLeast(1)

        if (comPontos) {
            escrever(medidor, inteiro(maior), 30f, 18f, c.inkTertiary, ancora = Ancora.Fim)
            escrever(medidor, inteiro(menor), 30f, 106f, c.inkTertiary, ancora = Ancora.Fim)
        } else {
            for ((em, v) in listOf(Y0 to maior, 59f to umaCasa((menor + maior) / 2), Y1 to menor)) {
                drawLine(c.lineHairline, Offset(X0, em), Offset(X1, em), 0.75f)
                escrever(medidor, decimal(v), 32f, em + 3.5f, c.inkTertiary, ancora = Ancora.Fim)
            }
        }
        if (meta != null) {
            val em = y(meta)
            drawLine(c.signalExercise, Offset(X0, em), Offset(X1, em), 1.2f, pathEffect = PathEffect.dashPathEffect(floatArrayOf(4f, 4f)))
            escrever(medidor, "Meta ${decimal(meta)}", X1, max(10f, em - 4), c.signalExercise, peso = 600, ancora = Ancora.Fim)
        }
        val linha = Path().apply {
            pontos.forEachIndexed { i, p -> if (i == 0) moveTo(x(0), y(p.valor)) else lineTo(x(i), y(p.valor)) }
        }
        val area = Path().apply {
            addPath(linha)
            lineTo(x(pontos.lastIndex), Y1)
            lineTo(X0, Y1)
            close()
        }
        drawPath(area, Brush.verticalGradient(listOf(c.ring2.copy(alpha = 0.22f * passo), c.ring2.copy(alpha = 0.01f)), Y0, Y1))
        val medida = PathMeasure().apply { setPath(linha, false) }
        val desenhada = Path().also { medida.getSegment(0f, medida.length * passo, it, true) }
        drawPath(desenhada, c.degrade(Offset(X0, 0f), Offset(X1, 0f)), style = Stroke(2.4f, cap = StrokeCap.Round, join = StrokeJoin.Round))
        if (comPontos) {
            pontos.forEachIndexed { i, p -> drawCircle(c.accent, (if (i == pontos.lastIndex) 4.2f else 2.8f) * passo, Offset(x(i), y(p.valor))) }
        } else {
            val fim = Offset(x(pontos.lastIndex), y(pontos.last().valor))
            drawCircle(c.bgSurface, 4.5f * passo, fim)
            drawCircle(c.accent, 4.5f * passo, fim, style = Stroke(2.5f))
        }
        val rodape = if (comPontos) 124f else 122f
        escrever(medidor, pontos.first().dia, X0, rodape, c.inkTertiary)
        escrever(medidor, pontos.last().dia, X1, rodape, c.inkTertiary, ancora = Ancora.Fim)
    }
}
