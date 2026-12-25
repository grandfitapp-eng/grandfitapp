package app.grandfit.ui

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.paneTitle
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.compose.foundation.gestures.detectTapGestures

/** Há outra janela aberta por cima desta. */
val LocalRecuada = staticCompositionLocalOf { false }

/**
 * Janela centralizada de vidro. O corpo rola; o rodapé fica sempre à vista, com a única ação principal.
 */
@Composable
fun Folha(
    titulo: String,
    subtitulo: String? = null,
    aoFechar: () -> Unit = fecharEsta(),
    noTopo: (@Composable () -> Unit)? = null,
    rodape: (@Composable ColumnScope.() -> Unit)? = null,
    corpo: @Composable ColumnScope.() -> Unit,
) {
    val c = cores
    val rolagem = rememberScrollState()
    val recuada = LocalRecuada.current
    val entrada = remember { Animatable(0f) }
    LaunchedEffect(Unit) { entrada.animateTo(1f, tween(220, easing = ENTRADA)) }
    val recuo by animateFloatAsState(if (recuada) 1f else 0f, tween(260, easing = Suave), label = "recuo")
    BoxWithConstraints(
        Modifier.fillMaxSize().then(if (recuada) Modifier.clearAndSetSemantics { } else Modifier.semantics { paneTitle = titulo }),
        Alignment.Center,
    ) {
        val altura = maxHeight * 0.84f
        Box(
            Modifier.fillMaxSize().graphicsLayer { alpha = entrada.value }.background(c.bgScrim)
                .clickable(null, null, enabled = !recuada, onClick = aoFechar).clearAndSetSemantics { },
        )
        Column(
            Modifier
                .windowInsetsPadding(WindowInsets.safeDrawing).imePadding()
                .padding(horizontal = 16.dp, vertical = 18.dp)
                .widthIn(max = 396.dp).fillMaxWidth().heightIn(max = altura)
                .graphicsLayer {
                    val v = entrada.value
                    alpha = v * (1 - 0.28f * recuo)
                    val escala = (0.94f + 0.06f * v) * (1 - 0.045f * recuo)
                    scaleX = escala
                    scaleY = escala
                    translationY = 8.dp.toPx() * (1 - v) - 10.dp.toPx() * recuo
                }
                .vidroForte(canto(26))
                .pointerInput(Unit) { detectTapGestures { } }, // tocar na janela não a fecha
        ) {
            Row(
                Modifier.fillMaxWidth().padding(start = 20.dp, end = 20.dp, top = 16.dp, bottom = 14.dp),
                Arrangement.spacedBy(12.dp),
            ) {
                Column(Modifier.weight(1f)) {
                    Titulo(titulo, 20f, peso = 700, altura = CURTA, espaco = -0.02f)
                    if (!subtitulo.isNullOrEmpty()) Texto(subtitulo, 13f, Modifier.padding(top = 2.dp), cor = c.inkSecondary)
                }
                noTopo?.invoke()
                BotaoIcone(Icones.xBold, "Fechar", Modifier.graphicsLayer { translationX = 6.dp.toPx(); translationY = -4.dp.toPx() }, tamanho = 14, fundo = c.bgWell, aoTocar = aoFechar)
            }
            Divisa()
            CompositionLocalProvider(LocalRolagem provides rolagem) {
                Column(
                    Modifier.weight(1f, false).fillMaxWidth().verticalScroll(rolagem).padding(horizontal = 20.dp, vertical = 16.dp),
                    content = corpo,
                )
            }
            if (rodape != null) {
                Divisa()
                Column(Modifier.fillMaxWidth().padding(start = 20.dp, end = 20.dp, top = 12.dp, bottom = 16.dp), content = rodape)
            }
        }
    }
}

@Composable
fun fecharEsta(): () -> Unit {
    val nav = LocalLoja.current.nav
    val janela = LocalJanela.current
    return { if (janela != null) nav.fechar(janela) else nav.fecharJanela() }
}

private val ENTRADA = CubicBezierEasing(0.23f, 1f, 0.32f, 1f)
