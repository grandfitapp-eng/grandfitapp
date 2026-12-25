package app.grandfit.ui

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.tween
import androidx.compose.foundation.IndicationNodeFactory
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.InteractionSource
import androidx.compose.foundation.interaction.PressInteraction
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.drawscope.ContentDrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.node.DelegatableNode
import androidx.compose.ui.node.DrawModifierNode
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.PlatformTextStyle
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.LineHeightStyle
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp
import app.grandfit.estado.Loja
import kotlinx.coroutines.launch

val LocalCores = staticCompositionLocalOf { CoresClaras }
val LocalEscuro = staticCompositionLocalOf { false }
val LocalLoja = staticCompositionLocalOf<Loja> { error("Loja não fornecida") }

val cores: Cores
    @Composable @ReadOnlyComposable get() = LocalCores.current

@Composable
fun temaEscuro(loja: Loja): Boolean = when (loja.tema) {
    "dark" -> true
    "light" -> false
    else -> isSystemInDarkTheme()
}

@Composable
fun Tema(loja: Loja, escuro: Boolean, conteudo: @Composable () -> Unit) {
    CompositionLocalProvider(
        LocalLoja provides loja,
        LocalEscuro provides escuro,
        LocalCores provides if (escuro) CoresEscuras else CoresClaras,
        content = conteudo,
    )
}

/* Movimento -------------------------------------------------------------------------------------- */

/** As curvas do app do navegador. */
val Suave = CubicBezierEasing(0.22f, 1f, 0.36f, 1f)
val Mola = CubicBezierEasing(0.34f, 1.38f, 0.64f, 1f)

/** Afunda um pouco enquanto o dedo está em cima. */
private object Afundar : IndicationNodeFactory {
    override fun create(interactionSource: InteractionSource): DelegatableNode = No(interactionSource)
    override fun equals(other: Any?) = other === this
    override fun hashCode() = 7

    private class No(private val fonte: InteractionSource) : Modifier.Node(), DrawModifierNode {
        private val escala = Animatable(1f)

        override fun onAttach() {
            coroutineScope.launch {
                fonte.interactions.collect { i ->
                    val alvo = when (i) {
                        is PressInteraction.Press -> 0.97f
                        is PressInteraction.Release, is PressInteraction.Cancel -> 1f
                        else -> return@collect
                    }
                    launch { escala.animateTo(alvo, tween(140, easing = Suave)) }
                }
            }
        }

        override fun ContentDrawScope.draw() {
            val v = escala.value
            if (v == 1f) drawContent() else scale(v) { this@draw.drawContent() }
        }
    }
}

/** Torna tocável. Vem antes do fundo, para afundar tudo junto. [rotulo] é o que o leitor de tela diz. */
fun Modifier.toque(
    rotulo: String? = null,
    ligado: Boolean = true,
    papel: Role = Role.Button,
    afunda: Boolean = true,
    aoTocar: () -> Unit,
): Modifier = this
    .then(if (rotulo != null) Modifier.semantics { contentDescription = rotulo } else Modifier)
    .clickable(null, if (afunda) Afundar else null, ligado, null, papel, aoTocar)
    .then(if (ligado) Modifier else Modifier.alpha(0.6f))

/* Texto ------------------------------------------------------------------------------------------ */

const val JUSTA = 1f
const val CURTA = 1.25f
const val MEDIA = 1.375f
const val SOLTA = 1.625f

fun estilo(
    tamanho: Float,
    cor: Color,
    peso: Int = 400,
    altura: Float = 1.4f,
    espaco: Float = 0f,
    alinhar: TextAlign = TextAlign.Unspecified,
) = TextStyle(
    color = cor,
    fontSize = tamanho.sp,
    fontWeight = FontWeight(peso),
    lineHeight = altura.em,
    letterSpacing = espaco.em,
    textAlign = alinhar,
    fontFeatureSettings = "tnum",
    platformStyle = PlatformTextStyle(includeFontPadding = false),
    lineHeightStyle = LineHeightStyle(LineHeightStyle.Alignment.Center, LineHeightStyle.Trim.None),
)

/** Nunca corta: quebra a linha e o que está em volta cresce. */
@Composable
fun Texto(
    texto: String,
    tamanho: Float,
    modifier: Modifier = Modifier,
    peso: Int = 400,
    cor: Color = cores.inkPrimary,
    altura: Float = 1.4f,
    espaco: Float = 0f,
    alinhar: TextAlign = TextAlign.Unspecified,
) = BasicText(texto, modifier, estilo(tamanho, cor, peso, altura, espaco, alinhar))

@Composable
fun Texto(
    texto: AnnotatedString,
    tamanho: Float,
    modifier: Modifier = Modifier,
    peso: Int = 400,
    cor: Color = cores.inkPrimary,
    altura: Float = 1.4f,
    espaco: Float = 0f,
    alinhar: TextAlign = TextAlign.Unspecified,
) = BasicText(texto, modifier, estilo(tamanho, cor, peso, altura, espaco, alinhar))

@Composable
fun Titulo(texto: String, tamanho: Float, modifier: Modifier = Modifier, peso: Int = 600, altura: Float = 1.4f, espaco: Float = 0f, alinhar: TextAlign = TextAlign.Unspecified) =
    Texto(texto, tamanho, modifier.semantics { heading() }, peso, altura = altura, espaco = espaco, alinhar = alinhar)

/** Letra de peças com largura fixa: acompanha o ajuste do celular só até onde a palavra cabe inteira. */
@Composable
fun letraLimitada(tamanho: Float, ate: Float = 1.15f): Float = with(LocalDensity.current) {
    minOf(tamanho.sp.toPx(), (tamanho * ate).dp.toPx()).toSp().value
}

fun trecho(cor: Color = Color.Unspecified, peso: Int? = null, tamanho: Float? = null) =
    SpanStyle(cor, tamanho?.sp ?: androidx.compose.ui.unit.TextUnit.Unspecified, peso?.let(::FontWeight))

/* Superfícies ------------------------------------------------------------------------------------ */

fun canto(raio: Int) = RoundedCornerShape(raio.dp)
val Pilula = RoundedCornerShape(50)

/** Cartão das listas e dos blocos. */
@Composable
fun Modifier.grupo(raio: Int = 22): Modifier = this
    .clip(canto(raio))
    .background(cores.bgSurface.copy(alpha = 0.91f))
    .border(1.dp, cores.lineHairline.copy(alpha = 0.75f), canto(raio))

/** Uma linha de um cartão comprido: as linhas são desenhadas uma a uma e, juntas, parecem um cartão só. */
@Composable
fun Modifier.parteDoGrupo(primeira: Boolean, ultima: Boolean, raio: Int = 22): Modifier {
    val linha = cores.lineHairline.copy(alpha = 0.75f)
    val cima = if (primeira) raio.dp else 0.dp
    val baixo = if (ultima) raio.dp else 0.dp
    return this.clip(RoundedCornerShape(cima, cima, baixo, baixo)).background(cores.bgSurface.copy(alpha = 0.91f)).drawWithContent {
        drawContent()
        val r = raio.dp.toPx()
        val l = 1.dp.toPx()
        val topo = if (primeira) 0f else -r * 2
        val fim = if (ultima) size.height else size.height + r * 2
        drawRoundRect(linha, Offset(l / 2, topo + l / 2), Size(size.width - l, fim - topo - l), CornerRadius(r - l / 2), Stroke(l))
    }
}

/** Fundo com cantos, já recortado. */
fun Modifier.fundo(cor: Color, forma: Shape): Modifier = clip(forma).background(cor)

fun Modifier.fundo(cor: Color, raio: Int): Modifier = fundo(cor, canto(raio))

fun Modifier.contorno(cor: Color, raio: Int, largura: Dp = 1.dp): Modifier = border(largura, cor, canto(raio))

@Composable
fun Divisa(modifier: Modifier = Modifier) = Box(modifier.fillMaxWidth().height(1.dp).background(cores.lineHairline))
