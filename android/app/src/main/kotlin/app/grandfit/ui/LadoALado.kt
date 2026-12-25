package app.grandfit.ui

import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.FirstBaseline
import androidx.compose.ui.layout.Layout
import androidx.compose.ui.unit.Constraints
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import kotlin.math.max

/**
 * Duas partes na mesma linha. Com letra grande ou nome comprido, a segunda desce para a linha de
 * baixo em vez de partir uma palavra da primeira.
 *
 * [fatia]: quanto da linha é da segunda parte; ao descer, ela ocupa a largura toda.
 * [noFim]: ao descer, fica encostada à direita.
 */
@Composable
fun LadoALado(
    modifier: Modifier = Modifier,
    espaco: Dp = 12.dp,
    entreLinhas: Dp = 4.dp,
    fatia: Float? = null,
    noFim: Boolean = false,
    pelaBase: Boolean = false,
    alinhar: Alignment.Vertical = Alignment.CenterVertically,
    conteudo: @Composable () -> Unit,
) = Layout(conteudo, modifier) { partes, limites ->
    val (primeira, segunda) = partes
    val livre = Constraints.Infinity
    val vao = espaco.roundToPx()
    val largura = limites.maxWidth
    val reservado = if (fatia != null) ((largura - vao) * fatia).toInt() else segunda.maxIntrinsicWidth(livre)
    val cabe = primeira.minIntrinsicWidth(livre) + vao + reservado <= largura &&
        (fatia == null || segunda.minIntrinsicWidth(livre) <= reservado)

    if (cabe) {
        val b = segunda.measure(Constraints(minWidth = if (fatia != null) reservado else 0, maxWidth = reservado))
        val a = primeira.measure(Constraints(maxWidth = largura - vao - b.width))
        val baseA = if (pelaBase) a[FirstBaseline] else 0
        val baseB = if (pelaBase) b[FirstBaseline] else 0
        val base = max(baseA, baseB)
        val altura = max(max(a.height + base - baseA, b.height + base - baseB), limites.minHeight)
        layout(largura, altura) {
            a.placeRelative(0, if (pelaBase) base - baseA else alinhar.align(a.height, altura))
            b.placeRelative(largura - b.width, if (pelaBase) base - baseB else alinhar.align(b.height, altura))
        }
    } else {
        val a = primeira.measure(Constraints(maxWidth = largura))
        val b = segunda.measure(Constraints(minWidth = if (fatia != null) largura else 0, maxWidth = largura))
        val embaixo = a.height + entreLinhas.roundToPx()
        val altura = max(embaixo + b.height, limites.minHeight)
        val onde = if (noFim) Alignment.End else Alignment.Start
        layout(largura, altura) {
            a.placeRelative(0, 0)
            b.placeRelative(IntOffset(onde.align(b.width, largura, layoutDirection), embaixo))
        }
    }
}
