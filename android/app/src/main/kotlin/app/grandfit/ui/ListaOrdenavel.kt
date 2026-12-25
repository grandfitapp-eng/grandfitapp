package app.grandfit.ui

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.snap
import androidx.compose.animation.core.tween
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.scrollBy
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.input.pointer.PointerEventPass
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.LayoutCoordinates
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.layout.positionInRoot
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.platform.LocalWindowInfo
import androidx.compose.ui.unit.dp
import androidx.compose.ui.zIndex

/** A rolagem da tela ou da janela em que o conteúdo está. */
val LocalRolagem = staticCompositionLocalOf<ScrollState?> { null }

private const val SEGURAR_MS = 320L

/**
 * Lista curta em que segurar e arrastar muda a ordem. Rolar a tela e tocar nas linhas continuam iguais:
 * o arraste só começa depois de segurar parado.
 */
@Composable
fun <T> ListaOrdenavel(itens: List<T>, chave: (T) -> Any, aoMover: (Int, Int) -> Unit, modifier: Modifier = Modifier, linha: @Composable (Int, T) -> Unit) {
    val c = cores
    val toque = LocalHapticFeedback.current
    val rolagem = LocalRolagem.current
    val margem = with(LocalDensity.current) { 96.dp.toPx() }
    val janela = LocalWindowInfo.current.containerSize.height
    val alturas = remember { HashMap<Any, Int>() }
    var de by remember { mutableIntStateOf(-1) }
    var para by remember { mutableIntStateOf(-1) }
    var andou by remember { mutableFloatStateOf(0f) }
    var dedo by remember { mutableFloatStateOf(0f) }
    var lugar: LayoutCoordinates? by remember { androidx.compose.runtime.mutableStateOf(null) }
    val atuais by rememberUpdatedState(itens)
    val mover by rememberUpdatedState(aoMover)

    fun altura(i: Int) = alturas[chave(atuais[i])] ?: 0
    fun topo(i: Int) = (0 until i).sumOf(::altura)

    fun seguir() {
        val inicio = topo(de)
        val fim = topo(atuais.size)
        andou = andou.coerceIn(-inicio.toFloat(), (fim - inicio - altura(de)).toFloat())
        // Passa da vizinha quando a borda da frente cruza o meio dela.
        var novo = de
        while (novo < atuais.lastIndex && inicio + altura(de) + andou > topo(novo + 1) + altura(novo + 1) / 2f) novo++
        while (novo > 0 && inicio + andou < topo(novo - 1) + altura(novo - 1) / 2f) novo--
        if (novo != para) toque.performHapticFeedback(HapticFeedbackType.SegmentFrequentTick)
        para = novo
    }

    // Perto da borda, a tela rola sozinha.
    LaunchedEffect(de >= 0) {
        while (de >= 0 && rolagem != null) {
            withFrameNanos { }
            val y = (lugar?.takeIf { it.isAttached }?.positionInRoot()?.y ?: return@LaunchedEffect) + dedo
            val passo = if (y < margem) -14f else if (y > janela - margem) 14f else 0f
            if (passo != 0f && de >= 0) {
                val rolou = rolagem.scrollBy(passo)
                dedo += rolou
                andou += rolou
                seguir()
            }
        }
    }

    Column(
        modifier.onGloballyPositioned { lugar = it }.pointerInput(Unit) {
            awaitEachGesture {
                val primeiro = awaitFirstDown(requireUnconsumed = false, pass = PointerEventPass.Initial)
                val desistiu = withTimeoutOrNull(SEGURAR_MS) {
                    while (true) {
                        val m = awaitPointerEvent(PointerEventPass.Initial).changes.firstOrNull { it.id == primeiro.id }
                        if (m == null || !m.pressed || (m.position - primeiro.position).getDistance() > viewConfiguration.touchSlop) break
                    }
                    true
                }
                if (desistiu != null || atuais.size < 2) return@awaitEachGesture
                val y = primeiro.position.y
                val qual = atuais.indices.firstOrNull { y < topo(it) + altura(it) } ?: return@awaitEachGesture
                andou = 0f
                dedo = y
                para = qual
                de = qual
                toque.performHapticFeedback(HapticFeedbackType.LongPress)
                try {
                    while (true) {
                        val m = awaitPointerEvent(PointerEventPass.Initial).changes.firstOrNull { it.id == primeiro.id } ?: break
                        m.consume()
                        if (!m.pressed) {
                            if (de != para) mover(de, para)
                            break
                        }
                        andou += m.position.y - dedo
                        dedo = m.position.y
                        seguir()
                    }
                } finally {
                    de = -1
                    para = -1
                }
            }
        },
    ) {
        itens.forEachIndexed { i, item ->
            key(chave(item)) {
                val seguro = i == de
                val desvio = if (de < 0 || seguro) 0f else if (i in (de + 1)..para) -altura(de).toFloat() else if (i in para until de) altura(de).toFloat() else 0f
                val lado by animateFloatAsState(desvio, if (de < 0) snap() else tween(180, easing = Suave), label = "vizinha")
                Box(
                    Modifier.onSizeChanged { alturas[chave(item)] = it.height }.zIndex(if (seguro) 1f else 0f)
                        .graphicsLayer { translationY = if (i == de) andou else lado }
                        .then(if (seguro) Modifier.shadow(10.dp, canto(16)).fundo(c.bgSurface, 16).contorno(c.accent, 16, 1.5.dp) else Modifier),
                ) { linha(i, item) }
            }
        }
    }
}
