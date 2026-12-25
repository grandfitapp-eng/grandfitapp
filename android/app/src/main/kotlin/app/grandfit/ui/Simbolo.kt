package app.grandfit.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.unit.dp

class Traco(d: String, val opacidade: Float) {
    val caminho: Path by lazy(LazyThreadSafetyMode.NONE) { caminho(d) }
}

class Icone(vararg val tracos: Traco)

fun caminho(d: String): Path = PathParser().parsePathString(d).toPath()


@Composable
fun Simbolo(icone: Icone, tamanho: Int, cor: Color, modifier: Modifier = Modifier) = Spacer(
    modifier.size(tamanho.dp).drawBehind {
        scale(size.width / 256f, Offset.Zero) {
            for (t in icone.tracos) drawPath(t.caminho, cor, t.opacidade)
        }
    },
)

/* Refeições: os desenhos aprovados "Comida Real", em um quadro de 32 por 32. */

private fun DrawScope.elipse(cx: Float, cy: Float, rx: Float, ry: Float, cor: Long, opacidade: Float = 1f, borda: Long? = null) {
    val canto = Offset(cx - rx, cy - ry)
    val lado = Size(rx * 2, ry * 2)
    drawOval(Color(cor), canto, lado, opacidade)
    if (borda != null) drawOval(Color(borda), canto, lado, style = Stroke(0.8f))
}

private fun DrawScope.risco(caminho: Path, cor: Long, largura: Float, opacidade: Float = 1f) =
    drawPath(caminho, Color(cor), opacidade, Stroke(largura, cap = StrokeCap.Round))

private object Formas {
    val asa = caminho("M19 15h2.2a2.5 2.5 0 0 1 0 5H19")
    val vaporCafe = caminho("M10.5 10c0-1.4 1-1.6 1-3M14.5 10c0-1.4 1-1.6 1-3")
    val tigelaAlmoco = caminho("M5.5 16h21c0 6-4.5 9.6-10.5 9.6S5.5 22 5.5 16Z")
    val brilhoAlmoco = caminho("M10.2 21.8c1.6 1.2 3.6 1.7 5.8 1.7")
    val maca = caminho("M16 11.5c-4-1.3-7.5 1.7-7.5 6.3 0 4.3 3 7.7 5.7 7.7.9 0 1.3-.4 1.8-.4s.9.4 1.8.4c2.7 0 5.7-3.4 5.7-7.7 0-4.6-3.5-7.6-7.5-6.3Z")
    val folha = caminho("M16 11.2c.4-2.8 2.2-4.7 5-5-.3 2.8-2 4.7-5 5Z")
    val cabo = caminho("M15.8 11.2L15 8")
    val brilhoMaca = caminho("M11.6 15.6a3 3 0 0 1 2-2.2")
    val tigelaJantar = caminho("M6 16.5h20c0 5.5-4.3 9-10 9s-10-3.5-10-9Z")
    val caldo = caminho("M12.4 16.5h7.2")
    val vaporJantar = caminho("M13 11.5c0-1.4 1-1.7 1-3M18 11.5c0-1.4 1-1.7 1-3")
    val tigela = caminho("M6 16.2h20c0 5.6-4.3 9.2-10 9.2S6 21.8 6 16.2Z")
}

@Composable
fun DesenhoRefeicao(tipo: String, tamanho: Int, modifier: Modifier = Modifier) = Canvas(modifier.size(tamanho.dp)) {
    scale(size.width / 32f, Offset.Zero) {
        when (tipo) {
            "breakfast" -> {
                elipse(14f, 25.8f, 9f, 1.6f, 0xFFA38E75, 0.55f)
                risco(Formas.asa, 0xFFD7C7AE, 2.2f)
                drawRoundRect(Color(0xFFEAE0CF), Offset(6f, 13f), Size(13f, 11.2f), CornerRadius(3.6f))
                drawRoundRect(Color(0xFFC9B79B), Offset(6f, 13f), Size(13f, 11.2f), CornerRadius(3.6f), Stroke(0.9f))
                drawRoundRect(Color(0xFF7C441B), Offset(7.6f, 14.5f), Size(9.8f, 3.1f), CornerRadius(1.5f))
                risco(Formas.vaporCafe, 0xFFE29A3F, 1.65f)
            }
            "lunch" -> {
                drawPath(Formas.tigelaAlmoco, Color(0xFF2F6DF2))
                elipse(16f, 16f, 10.2f, 3.2f, 0xFFF8FAFC, borda = 0xFFCBD5E1)
                drawCircle(Color(0xFFE89B4A), 2.6f, Offset(12.8f, 15.1f))
                drawCircle(Color(0xFF2DBE83), 2.4f, Offset(18.3f, 14.9f))
                drawCircle(Color(0xFFE05A47), 2f, Offset(15.8f, 16.4f))
                risco(Formas.brilhoAlmoco, 0xFF93B7FF, 1.2f, 0.55f)
            }
            "snacks" -> {
                drawPath(Formas.maca, Color(0xFFE6534E))
                drawPath(Formas.folha, Color(0xFF2DB97E))
                risco(Formas.cabo, 0xFF8A5A32, 1.8f)
                risco(Formas.brilhoMaca, 0xFFFFFFFF, 1.5f, 0.55f)
            }
            "dinner" -> {
                drawPath(Formas.tigelaJantar, Color(0xFF5856B8))
                elipse(16f, 16.5f, 9.8f, 2.8f, 0xFFF2B050)
                risco(Formas.caldo, 0xFFFFF4D8, 1.5f, 0.72f)
                risco(Formas.vaporJantar, 0xFF9D9AF2, 1.65f)
            }
            else -> {
                drawPath(Formas.tigela, Color(0xFFD9822B))
                elipse(16f, 16.2f, 9.8f, 2.9f, 0xFFF8FAFC, borda = 0xFFCBD5E1)
                drawCircle(Color(0xFF2DBE83), 2.3f, Offset(13.4f, 15.5f))
                drawCircle(Color(0xFFEAB308), 2.1f, Offset(18.2f, 15.5f))
                drawCircle(Color(0xFFE6534E), 1.7f, Offset(15.9f, 16.6f))
            }
        }
    }
}
