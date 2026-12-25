package app.grandfit.ui

import android.graphics.ColorMatrix
import android.graphics.ColorMatrixColorFilter
import android.graphics.RenderEffect
import android.graphics.Shader
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.requiredSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.drawWithCache
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.asComposeRenderEffect
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.translate
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.layer.GraphicsLayer
import androidx.compose.ui.graphics.layer.drawLayer
import androidx.compose.ui.graphics.rememberGraphicsLayer
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.layout.positionInRoot
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.max
import androidx.compose.ui.unit.min
import androidx.compose.ui.unit.toIntSize

/** Halos que giram devagar atrás das telas. Só transformação e opacidade, na placa de vídeo. */
@Composable
fun FundoComHalos() {
    val c = cores
    val tempo = rememberInfiniteTransition(label = "halos")
    val giro by tempo.animateFloat(0f, 360f, infiniteRepeatable(tween(16_000, easing = LinearEasing)), label = "giro")
    val pulso by tempo.animateFloat(
        0f, 1f,
        infiniteRepeatable(tween(3_700, easing = CubicBezierEasing(0.37f, 0f, 0.63f, 1f)), RepeatMode.Reverse),
        label = "pulso",
    )
    BoxWithConstraints(Modifier.fillMaxSize(), Alignment.Center) {
        val lado = min(max(maxWidth * 1.38f, maxHeight * 0.84f), 760.dp)
        Spacer(
            Modifier
                .requiredSize(lado)
                .graphicsLayer {
                    val escala = 0.93f + 0.15f * pulso
                    scaleX = escala
                    scaleY = escala
                    alpha = 0.74f + 0.26f * pulso
                    rotationZ = giro
                }
                .drawWithCache {
                    val halos = listOf(
                        halo(size, 0.58f, 0.20f, 0f, c.ambientHalo1, 0.36f),
                        halo(size, 0.54f, 0.02f, 0.44f, c.ambientHalo2, 0.34f),
                        halo(size, 0.52f, 0.48f, 0.38f, c.ambientHalo3, 0.34f),
                    )
                    onDrawBehind { for ((pincel, centro, raio) in halos) drawCircle(pincel, raio, centro) }
                },
        )
    }
}

private fun halo(area: Size, lado: Float, x: Float, y: Float, cor: Color, meio: Float): Triple<Brush, Offset, Float> {
    val raio = area.width * lado / 2
    val centro = Offset(area.width * x + raio, area.height * y + raio)
    val pincel = Brush.radialGradient(
        0f to cor,
        0.44f to cor.copy(alpha = cor.alpha * meio),
        0.72f to cor.copy(alpha = 0f),
        center = centro,
        radius = raio,
    )
    return Triple(pincel, centro, raio)
}

/* Vidro ------------------------------------------------------------------------------------------ */

/** O que está atrás do vidro, para a barra borrar. */
val LocalAtras = staticCompositionLocalOf<GraphicsLayer?> { null }

fun borrao(raio: Float, saturacao: Float): androidx.compose.ui.graphics.RenderEffect = RenderEffect.createColorFilterEffect(
    ColorMatrixColorFilter(ColorMatrix().apply { setSaturation(saturacao) }),
    RenderEffect.createBlurEffect(raio, raio, Shader.TileMode.CLAMP),
).asComposeRenderEffect()

/** Guarda uma cópia do desenho para o vidro usar. */
fun Modifier.guardarPara(camada: GraphicsLayer): Modifier = drawWithContent {
    camada.record { this@drawWithContent.drawContent() }
    drawLayer(camada)
}

/** Vidro com desfoque do que passa atrás: só na barra e nos botões que flutuam sobre a tela. */
@Composable
fun Modifier.vidro(forma: Shape, desfoque: Dp = 18.dp): Modifier {
    val c = cores
    val atras = LocalAtras.current
    val camada = rememberGraphicsLayer()
    var lugar by remember { mutableStateOf(Offset.Zero) }
    return this
        .shadow(12.dp, forma, ambientColor = SOMBRA, spotColor = SOMBRA)
        .clip(forma)
        .onGloballyPositioned { lugar = it.positionInRoot() }
        .drawBehind {
            if (atras != null) {
                camada.renderEffect = borrao(desfoque.toPx(), 1.8f)
                camada.record(size = size.toIntSize()) { translate(-lugar.x, -lugar.y) { drawLayer(atras) } }
                drawLayer(camada)
            }
            drawRect(c.glassBg)
            brilhoDeCima(c.glassBorder)
        }
        .border(1.dp, c.glassStroke, forma)
}

/** Vidro quase opaco das janelas e avisos: o desfoque atrás dele não se percebe, e não é calculado. */
@Composable
fun Modifier.vidroForte(forma: Shape, altura: Dp = 24.dp): Modifier {
    val c = cores
    return this
        .shadow(altura, forma, ambientColor = SOMBRA, spotColor = SOMBRA)
        .clip(forma)
        .drawBehind {
            drawRect(c.glassBgStrong)
            brilhoDeCima(c.glassBorder)
        }
        .border(1.dp, c.glassStroke, forma)
}

private fun DrawScope.brilhoDeCima(cor: Color) = drawRect(cor, size = Size(size.width, 1.dp.toPx()))

private val SOMBRA = Color(0xFF0B1020)
