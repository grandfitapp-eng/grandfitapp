package app.grandfit.ui

import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawStyle
import androidx.compose.ui.graphics.drawscope.Fill
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.unit.dp

/** Uma parte do desenho. Sem [cor], vale a cor de quem usa; com [largura], é traço. */
class Traco(d: String, val cor: Long? = null, val largura: Float = 0f, val opacidade: Float = 1f) {
    val caminho: Path by lazy(LazyThreadSafetyMode.NONE) { caminho(d) }
    val estilo: DrawStyle = if (largura > 0f) Stroke(largura, cap = StrokeCap.Round, join = StrokeJoin.Round) else Fill
}

/** [quadro]: lado do quadro em que os traços foram escritos. */
class Icone(val quadro: Float, vararg val tracos: Traco)

fun caminho(d: String): Path = PathParser().parsePathString(d).toPath()

private const val BRANCO = 0xFFFFFFFF
private const val SUPERFICIE = 0L
private val CLAROS = longArrayOf(0xFFB7EA00, 0xFF41E466, 0xFFFFD43B, 0xFFF3F7EE)

/** [umaCor]: tudo na [cor] pedida, como nos botões coloridos e no que ainda não foi alcançado. */
@Composable
fun Simbolo(icone: Icone, tamanho: Int, cor: Color, modifier: Modifier = Modifier, umaCor: Boolean = cor == cores.onAccent) {
    val superficie = cores.bgSurface
    Spacer(
        modifier.size(tamanho.dp).drawBehind {
            scale(size.width / icone.quadro, Offset.Zero) {
                for (t in icone.tracos) {
                    if (umaCor && t.cor == BRANCO) continue
                    val tinta = if (umaCor || t.cor == null) cor else if (t.cor == SUPERFICIE) superficie else Color(t.cor)
                    drawPath(t.caminho, tinta, if (umaCor && t.cor != null && t.cor in CLAROS) 0.35f else t.opacidade, t.estilo)
                }
            }
        },
    )
}

/** Refeições no estilo "Comida Real". */
@Composable
fun DesenhoRefeicao(tipo: String, tamanho: Int, modifier: Modifier = Modifier) = Simbolo(
    when (tipo) {
        "breakfast" -> Icones.mealBreakfast
        "lunch" -> Icones.mealLunch
        "snacks" -> Icones.mealSnacks
        "dinner" -> Icones.mealDinner
        else -> Icones.mealCustom
    },
    tamanho, cores.inkPrimary, modifier, umaCor = false,
)
