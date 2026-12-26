package app.grandfit.ui

import android.provider.Settings
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.drawscope.translate
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import app.grandfit.BuildConfig
import app.grandfit.dados.Exercicio
import coil3.compose.AsyncImage

/** O endereço completo de uma imagem do servidor. */
fun endereco(caminho: String): String = if (caminho.startsWith("/")) BuildConfig.SERVIDOR + caminho else caminho

/* Mapa muscular ---------------------------------------------------------------------------------- */

private class Pintura(val principais: Set<String>, val apoio: Set<String>, val c: Cores) {
    fun cor(parte: String): Color = when (parte) {
        in principais -> c.musclePrimary.copy(alpha = 0.95f)
        in apoio -> c.muscleSupport.copy(alpha = 0.72f)
        else -> c.bgWell.copy(alpha = 0.85f)
    }
}

private val PEITO by lazy(LazyThreadSafetyMode.NONE) { caminho("M31 32 H57 L55 50 Q44 54 33 50 Z") }
private val COSTAS by lazy(LazyThreadSafetyMode.NONE) { caminho("M30 30 L58 30 L55 70 L33 70 Z") }

private fun DrawScope.bloco(x: Float, y: Float, l: Float, a: Float, r: Float, cor: Color) =
    drawRoundRect(cor, Offset(x, y), Size(l, a), CornerRadius(r))

private fun DrawScope.par(x1: Float, x2: Float, y: Float, l: Float, a: Float, r: Float, cor: Color) {
    bloco(x1, y, l, a, r, cor)
    bloco(x2, y, l, a, r, cor)
}

private fun DrawScope.corpoComum(p: Pintura) {
    drawCircle(p.c.bgWell, 9.5f, Offset(44f, 14f))
    drawCircle(p.c.lineHairline, 9.5f, Offset(44f, 14f), style = Stroke(1f))
    bloco(40f, 24f, 8f, 6f, 2f, p.c.bgWell)
    for (x in listOf(19f, 55f)) drawOval(p.cor("shoulders"), Offset(x, 29.5f), Size(14f, 13f))
    par(15f, 65.5f, 66f, 7.5f, 22f, 3.7f, p.cor("forearms"))
}

private fun DrawScope.frente(p: Pintura) {
    corpoComum(p)
    drawPath(PEITO, p.cor("chest"))
    par(17f, 62f, 42f, 9f, 22f, 4.5f, p.cor("biceps"))
    bloco(34f, 52f, 20f, 28f, 6f, p.cor("core"))
    par(30f, 45.5f, 83f, 12.5f, 33f, 6f, p.cor("quads"))
    par(31.5f, 47f, 118f, 9.5f, 27f, 4.5f, p.cor("calves"))
}

private fun DrawScope.costas(p: Pintura) {
    corpoComum(p)
    drawPath(COSTAS, p.cor("back"))
    par(17f, 62f, 42f, 9f, 22f, 4.5f, p.cor("triceps"))
    par(30f, 44.5f, 72f, 13.5f, 17f, 7f, p.cor("glutes"))
    par(30.5f, 45.5f, 91f, 12f, 26f, 5.5f, p.cor("hamstrings"))
    par(31.5f, 47f, 119f, 9.5f, 26f, 4.5f, p.cor("calves"))
}

/** Frente e costas, lado a lado. O original tem 88 por 152 e a figura aparece inteira. */
@Composable
fun MapaMuscular(musculo: String, principais: List<String>, apoio: List<String>, altura: Dp = 138.dp) {
    val c = cores
    val p = remember(musculo, principais, apoio, c) { Pintura(principais.ifEmpty { listOf(musculo) }.toSet(), apoio.toSet(), c) }
    val espaco = altura / 12
    Canvas(Modifier.size(altura * (88f / 152f) * 2 + espaco, altura).semantics { contentDescription = "Mapa muscular de ativação" }) {
        val escala = size.height / 152f
        scale(escala, Offset.Zero) {
            frente(p)
            translate(88f + espaco.toPx() / escala) { costas(p) }
        }
    }
}

/* Demonstração ----------------------------------------------------------------------------------- */

/** A pessoa pediu ao celular para tirar as animações. */
@Composable
fun semMovimento(): Boolean {
    val context = LocalContext.current
    return remember { Settings.Global.getFloat(context.contentResolver, Settings.Global.ANIMATOR_DURATION_SCALE, 1f) == 0f }
}

/** Miniatura das listas, sempre em movimento. */
@Composable
fun Miniatura(ex: Exercicio, modifier: Modifier = Modifier) {
    val parada = semMovimento() && ex.posterUrl != null
    Quadro(ex, if (parada) ex.posterUrl else ex.miniatura ?: ex.posterUrl, true, modifier.size(68.dp, 52.dp), 12)
}

/** Demonstração grande, que pode ser pausada. */
@Composable
fun Demonstracao(ex: Exercicio) {
    val semMovimento = semMovimento()
    var pausada by remember(ex.id) { mutableStateOf(semMovimento) }
    Box(Modifier.fillMaxWidth()) {
        Quadro(ex, if (pausada && ex.posterUrl != null) ex.posterUrl else ex.mediaUrl ?: ex.posterUrl, false, Modifier.fillMaxWidth().aspectRatio(1.5f), 18)
        if (ex.mediaUrl != null && ex.posterUrl != null) {
            Row(
                Modifier.align(Alignment.BottomEnd).padding(10.dp)
                    .toque(if (pausada) "Reproduzir demonstração animada" else "Pausar demonstração animada") { pausada = !pausada }
                    .fundo(cores.bgSurface.copy(alpha = 0.9f), Pilula).border(1.dp, cores.lineHairline, Pilula)
                    .heightIn(min = 36.dp).padding(horizontal = 12.dp),
                Arrangement.spacedBy(6.dp), Alignment.CenterVertically,
            ) {
                Simbolo(if (pausada) Icones.playFill else Icones.pauseFill, 13, cores.inkPrimary)
                Texto(if (pausada) "Animar" else "Pausar", 12f, peso = 600)
            }
        }
    }
}

@Composable
private fun Quadro(ex: Exercicio, imagem: String?, pequeno: Boolean, modifier: Modifier, raio: Int) {
    val c = cores
    var falhou by remember { mutableStateOf<String?>(null) }
    val risco = if (LocalEscuro.current) Color.White.copy(alpha = 0.1f) else Color.Black.copy(alpha = 0.1f)
    val visivel = imagem?.takeIf { it != falhou }
    // No tema escuro o fundo da demonstração é mais claro: a bermuda, o cabelo e as anilhas são pretos.
    val fundo = if (visivel != null && "-motion-" in visivel) c.bgStage else c.bgWell
    Box(modifier.fundo(fundo, raio).contorno(risco, raio), Alignment.Center) {
        if (visivel != null) {
            AsyncImage(
                endereco(visivel), "Demonstração de ${ex.namePt}", Modifier.fillMaxSize(),
                // As demonstrações próprias já vêm enquadradas: aparecem inteiras.
                contentScale = if ("-motion-" in visivel) ContentScale.Fit else ContentScale.Crop,
                onError = { falhou = visivel },
            )
        } else {
            MapaMuscular(ex.muscleGroup, ex.primaryMuscles, ex.secondaryMuscles, altura = if (pequeno) 46.dp else 138.dp)
        }
    }
}
