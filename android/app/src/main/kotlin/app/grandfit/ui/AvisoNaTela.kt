package app.grandfit.ui

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.tween
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.key
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import app.grandfit.estado.Aviso

/** [baixo]: há uma janela aberta e a barra de abas está coberta. */
@Composable
fun AvisoNaTela(aviso: Aviso?, baixo: Boolean, modifier: Modifier = Modifier, aoFechar: () -> Unit) {
    if (aviso == null) return
    val c = cores
    key(aviso) {
        val resta = remember { Animatable(1f) }
        LaunchedEffect(Unit) { resta.animateTo(0f, tween(aviso.duracaoMs, easing = LinearEasing)) }
        Box(modifier.navigationBarsPadding().padding(horizontal = 16.dp).padding(bottom = if (baixo) 12.dp else 84.dp)) {
            Entrando(240, 0.97f, 10) {
                Box(Modifier.widthIn(max = 398.dp).fillMaxWidth().vidroForte(canto(26), 16.dp).semantics { liveRegion = LiveRegionMode.Polite }) {
                    Row(
                        Modifier.fillMaxWidth().heightIn(min = 48.dp).padding(horizontal = 16.dp, vertical = 8.dp),
                        Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
                    ) {
                        Texto(aviso.texto, 14f, Modifier.weight(1f), peso = 500)
                        if (aviso.acao != null) {
                            Pilula(aviso.acao, icone = Icones.clockCounterClockwiseDuotone, tamanhoIcone = 14, fundo = c.accentFill, cor = c.onAccent, altura = 36.dp, lados = 14.dp) {
                                aoFechar()
                                aviso.aoTocar()
                            }
                        } else {
                            Pilula("Fechar", cor = c.inkSecondary, tamanho = 13f, altura = 36.dp, lados = 10.dp, aoTocar = aoFechar)
                        }
                    }
                    Spacer(
                        Modifier.align(Alignment.BottomCenter).padding(horizontal = 20.dp).fillMaxWidth().height(2.5.dp)
                            .fundo(c.accent.copy(alpha = 0.18f), Pilula)
                            .drawBehind { drawRect(c.accent, size = Size(size.width * resta.value, size.height)) },
                    )
                }
            }
        }
    }
}
