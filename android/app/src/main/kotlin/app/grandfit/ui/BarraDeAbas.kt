package app.grandfit.ui

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.asPaddingValues
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.max
import app.grandfit.estado.Aba

private class Item(val aba: Aba, val nome: String, val icone: Icone, val cheio: Icone)

private val ITENS = listOf(
    Item(Aba.Diario, "Diário", Icones.calendarBlankDuotone, Icones.calendarBlankFill),
    Item(Aba.Treino, "Treino", Icones.barbellDuotone, Icones.barbellFill),
    Item(Aba.Progresso, "Progresso", Icones.chartLineUpDuotone, Icones.chartLineUpFill),
    Item(Aba.Comunidade, "Comunidade", Icones.usersThreeDuotone, Icones.usersThreeFill),
    Item(Aba.Perfil, "Perfil", Icones.userDuotone, Icones.userFill),
)

/** Com conta, as cinco abas. Sem conta, só as que funcionam: nenhuma leva a uma tela bloqueada. */
@Composable
fun BarraDeAbas(ativa: Aba, abas: List<Aba>, modifier: Modifier = Modifier, aoEscolher: (Aba) -> Unit) {
    val c = cores
    val itens = ITENS.filter { it.aba in abas }
    val onde by key(itens.size) { animateFloatAsState(abas.indexOf(ativa).toFloat(), tween(300, easing = Suave), label = "aba") }
    // As abas têm lugar fixo: o nome acompanha a largura do celular e não o tamanho da letra do sistema.
    val letra = (LocalConfiguration.current.screenWidthDp * 0.028f).coerceIn(9f, 11f) / LocalDensity.current.fontScale
    Row(
        modifier.padding(horizontal = 8.dp).padding(bottom = max(12.dp, WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding()))
            .widthIn(max = if (itens.size == ITENS.size) 400.dp else 220.dp).fillMaxWidth().height(58.dp).vidro(CircleShape).padding(6.dp)
            .drawBehind {
                val largura = size.width / itens.size
                drawRoundRect(c.accentSoft, Offset(largura * onde, 0f), Size(largura, size.height), CornerRadius(size.height / 2))
            },
        verticalAlignment = Alignment.CenterVertically,
    ) {
        for (item in itens) {
            val aqui = item.aba == ativa
            val cor = if (aqui) c.accent else c.inkSecondary
            val escala by animateFloatAsState(if (aqui) 1.06f else 1f, tween(240, easing = Mola), label = "ícone")
            Box(
                Modifier.weight(1f).fillMaxHeight().semantics { selected = aqui }.toque(papel = Role.Tab) { aoEscolher(item.aba) },
                Alignment.Center,
            ) {
                Column(verticalArrangement = Arrangement.spacedBy(2.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    Simbolo(if (aqui) item.cheio else item.icone, 21, cor, Modifier.graphicsLayer { scaleX = escala; scaleY = escala })
                    Texto(item.nome, letra, peso = 600, cor = cor, altura = JUSTA, espaco = -0.01f, alinhar = TextAlign.Center)
                }
            }
        }
    }
}
