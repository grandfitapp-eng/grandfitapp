package app.grandfit.ui

import android.os.SystemClock
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.shrinkVertically
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.TransformOrigin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Popup
import androidx.compose.ui.window.PopupProperties

/* Botões ----------------------------------------------------------------------------------------- */

enum class Fase { Parado, Trabalhando, Feito }

/** O botão principal da tela. Um por visão. */
@Composable
fun Botao(
    texto: String,
    modifier: Modifier = Modifier,
    fase: Fase = Fase.Parado,
    ligado: Boolean = true,
    trabalhando: String = "Salvando...",
    feito: String = "Salvo",
    icone: Icone? = null,
    cor: Color = cores.accent,
    aoTocar: () -> Unit,
) {
    val c = cores
    val fundo by animateColorAsState(if (fase == Fase.Feito) c.signalExercise else cor, tween(220, easing = Suave), label = "fundo")
    Box(
        modifier.fillMaxWidth().toque(ligado = ligado && fase == Fase.Parado, aoTocar = aoTocar)
            .fundo(fundo, 14).heightIn(min = 50.dp).padding(horizontal = 16.dp, vertical = 8.dp),
        Alignment.Center,
    ) {
        AnimatedContent(
            fase,
            transitionSpec = {
                (fadeIn(tween(200)) + slideInVertically(tween(200, easing = Suave)) { it / 6 }) togetherWith fadeOut(tween(60))
            },
            label = "fase",
        ) { f ->
            Row(
                Modifier.semantics { if (f != Fase.Parado) liveRegion = LiveRegionMode.Polite },
                Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally),
                Alignment.CenterVertically,
            ) {
                when (f) {
                    Fase.Trabalhando -> Girando(16, c.onAccent)
                    Fase.Feito -> Simbolo(Icones.checkBold, 16, c.onAccent)
                    Fase.Parado -> if (icone != null) Simbolo(icone, 16, c.onAccent)
                }
                Texto(
                    when (f) {
                        Fase.Parado -> texto
                        Fase.Trabalhando -> trabalhando
                        Fase.Feito -> feito
                    },
                    15.5f, peso = 600, cor = c.onAccent, alinhar = TextAlign.Center,
                )
            }
        }
    }
}

@Composable
fun Girando(tamanho: Int, cor: Color, modifier: Modifier = Modifier) {
    val volta by rememberInfiniteTransition(label = "girando")
        .animateFloat(0f, 360f, infiniteRepeatable(tween(680, easing = LinearEasing)), label = "volta")
    Spacer(
        modifier.size(tamanho.dp).graphicsLayer { rotationZ = volta }.drawBehind {
            val l = 2.dp.toPx()
            drawArc(cor, 0f, 270f, false, Offset(l / 2, l / 2), Size(size.width - l, size.height - l), style = Stroke(l))
        },
    )
}

/** Pílula com texto, com ou sem ícone. */
@Composable
fun Pilula(
    texto: String,
    modifier: Modifier = Modifier,
    icone: Icone? = null,
    tamanhoIcone: Int = 16,
    fundo: Color = Color.Transparent,
    cor: Color = cores.inkPrimary,
    tamanho: Float = 13.5f,
    altura: Dp = 44.dp,
    lados: Dp = 12.dp,
    rotulo: String? = null,
    ligado: Boolean = true,
    aoTocar: () -> Unit,
) = Row(
    modifier.toque(rotulo, ligado, aoTocar = aoTocar).fundo(fundo, Pilula).heightIn(min = altura).padding(horizontal = lados, vertical = 4.dp),
    Arrangement.spacedBy(6.dp, Alignment.CenterHorizontally),
    Alignment.CenterVertically,
) {
    if (icone != null) Simbolo(icone, tamanhoIcone, cor)
    Texto(texto, tamanho, peso = 600, cor = cor, alinhar = TextAlign.Center, altura = CURTA)
}

/** Botão redondo só com ícone. [lado] é a área de toque. */
@Composable
fun BotaoIcone(
    icone: Icone,
    rotulo: String,
    modifier: Modifier = Modifier,
    lado: Int = 44,
    tamanho: Int = 17,
    cor: Color = cores.inkSecondary,
    fundo: Color = Color.Transparent,
    borda: Color? = null,
    ligado: Boolean = true,
    aoTocar: () -> Unit,
) = Box(
    modifier.size(lado.dp).toque(rotulo, ligado, aoTocar = aoTocar).fundo(fundo, CircleShape)
        .then(if (borda != null) Modifier.border(1.dp, borda, CircleShape) else Modifier),
    Alignment.Center,
) { Simbolo(icone, tamanho, cor) }

/** Quadradinho colorido com ícone, no começo das linhas. */
@Composable
fun Quadro(icone: Icone, fundo: Color, cor: Color, lado: Int = 36, raio: Int = 12, tamanho: Int = 19) =
    Box(Modifier.size(lado.dp).fundo(fundo, raio), Alignment.Center) { Simbolo(icone, tamanho, cor) }

/** Opção que liga e desliga, em pílula. */
@Composable
fun Etiqueta(texto: String, marcada: Boolean, modifier: Modifier = Modifier, icone: Icone? = null, comVisto: Boolean = false, tamanho: Float = 13.5f, altura: Dp = 44.dp, aoTocar: () -> Unit) {
    val c = cores
    val cor = if (marcada) c.accent else c.inkSecondary
    Row(
        modifier.semantics { stateDescription = if (marcada) "Marcado" else "Não marcado" }
            .toque(papel = Role.Checkbox, aoTocar = aoTocar)
            .fundo(if (marcada) c.accentSoft else c.bgSurface, Pilula)
            .border(1.dp, if (marcada) c.accent else c.lineHairline, Pilula)
            .heightIn(min = altura).padding(horizontal = 14.dp, vertical = 4.dp),
        Arrangement.spacedBy(6.dp, Alignment.CenterHorizontally),
        Alignment.CenterVertically,
    ) {
        if (comVisto && marcada) Simbolo(Icones.checkBold, 11, cor) else if (icone != null) Simbolo(icone, 14, cor)
        Texto(texto, tamanho, peso = 600, cor = cor, altura = CURTA, alinhar = TextAlign.Center)
    }
}

/** Filtro das listas: só um ligado por vez. */
@Composable
fun Filtro(texto: String, ativo: Boolean, modifier: Modifier = Modifier, aoTocar: () -> Unit) {
    val c = cores
    Box(
        modifier.semantics { stateDescription = if (ativo) "Marcado" else "Não marcado" }.toque(papel = Role.Tab, aoTocar = aoTocar)
            .fundo(if (ativo) c.inkPrimary else c.bgSurface, Pilula).border(1.dp, if (ativo) Color.Transparent else c.lineHairline, Pilula)
            .heightIn(min = 40.dp).padding(horizontal = 12.dp, vertical = 4.dp),
        Alignment.Center,
    ) { Texto(texto, 13f, peso = 600, cor = if (ativo) c.bgSurface else c.inkSecondary, altura = CURTA) }
}

/* Escolhas --------------------------------------------------------------------------------------- */

/** Opções lado a lado com a marca que desliza. */
@Composable
fun <T> Segmentos(opcoes: List<Pair<T, String>>, valor: T, rotulo: String, modifier: Modifier = Modifier, aoMudar: (T) -> Unit) {
    val c = cores
    val ativa = opcoes.indexOfFirst { it.first == valor }
    val onde by animateFloatAsState(ativa.coerceAtLeast(0).toFloat(), tween(280, easing = Suave), label = "marca")
    val letra = letraLimitada(13.5f)
    Row(
        modifier.fillMaxWidth().fundo(c.bgWell, 14).height(IntrinsicSize.Min).semantics { contentDescription = rotulo }
            .padding(4.dp)
            .drawBehind {
                if (ativa < 0) return@drawBehind
                val largura = size.width / opcoes.size
                val raio = androidx.compose.ui.geometry.CornerRadius(10.dp.toPx())
                drawRoundRect(Color(0x1F0F172A), Offset(largura * onde, 1.dp.toPx()), Size(largura, size.height), raio)
                drawRoundRect(c.bgSurface, Offset(largura * onde, 0f), Size(largura, size.height), raio)
            },
    ) {
        for ((v, nome) in opcoes) {
            val marcada = v == valor
            Box(
                Modifier.weight(1f).fillMaxHeight().heightIn(min = 38.dp)
                    .selectable(marcada, null, null, role = Role.RadioButton) { aoMudar(v) }
                    .padding(horizontal = 2.dp, vertical = 6.dp),
                Alignment.Center,
            ) {
                Texto(nome, letra, peso = 600, cor = if (marcada) c.inkPrimary else c.inkSecondary, alinhar = TextAlign.Center, altura = CURTA)
            }
        }
    }
}

data class Opcao<T>(val valor: T, val titulo: String, val detalhe: String? = null, val ligada: Boolean = true)

/** Uma resposta entre várias, em cartões. */
@Composable
fun <T> Escolhas(opcoes: List<Opcao<T>>, valor: T?, aoMudar: (T) -> Unit) {
    val c = cores
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        for (o in opcoes) {
            val marcada = o.valor == valor
            Row(
                Modifier.fillMaxWidth().semantics { stateDescription = if (marcada) "Marcado" else "Não marcado" }
                    .toque(ligado = o.ligada, papel = Role.RadioButton) { aoMudar(o.valor) }
                    .fundo(if (marcada) c.accentSoft else c.bgSurface, 16)
                    .contorno(if (marcada) c.accent else c.lineHairline, 16)
                    .heightIn(min = 64.dp).padding(horizontal = 16.dp, vertical = 12.dp),
                Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
            ) {
                Column(Modifier.weight(1f)) {
                    Texto(o.titulo, 15.5f, peso = 600, cor = if (marcada) c.accent else c.inkPrimary, altura = MEDIA)
                    if (o.detalhe != null) Texto(o.detalhe, 13f, Modifier.padding(top = 2.dp), cor = c.inkSecondary, altura = MEDIA)
                }
                if (marcada) Simbolo(Icones.checkBold, 16, c.accent)
            }
        }
    }
}

/** Uma resposta curta entre várias, quatro por linha. */
@Composable
fun <T> EscolhasCurtas(opcoes: List<Opcao<T>>, valor: T?, aoMudar: (T) -> Unit) {
    val c = cores
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        for (linha in opcoes.chunked(4)) Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            for (o in linha) {
                val marcada = o.valor == valor
                Box(
                    Modifier.weight(1f).semantics { stateDescription = if (marcada) "Marcado" else "Não marcado" }
                        .toque(ligado = o.ligada, papel = Role.RadioButton) { aoMudar(o.valor) }
                        .fundo(if (marcada) c.accentSoft else c.bgSurface, 16)
                        .contorno(if (marcada) c.accent else c.lineHairline, 16)
                        .heightIn(min = 52.dp).padding(horizontal = 4.dp),
                    Alignment.Center,
                ) {
                    Texto(o.titulo, 15f, peso = 600, cor = if (marcada) c.accent else c.inkPrimary, altura = MEDIA, alinhar = TextAlign.Center)
                }
            }
            repeat(4 - linha.size) { Spacer(Modifier.weight(1f)) }
        }
    }
}

/** Lista que abre por cima. O nome escolhido quebra a linha, nunca é cortado. */
@Composable
fun <T> Seletor(opcoes: List<Pair<T, String>>, valor: T, rotulo: String, modifier: Modifier = Modifier, aoMudar: (T) -> Unit) {
    val c = cores
    var aberto by remember { mutableStateOf(false) }
    Box(modifier) {
        Row(
            Modifier.fillMaxWidth().semantics { contentDescription = "$rotulo: ${opcoes.firstOrNull { it.first == valor }?.second.orEmpty()}" }
                .toque(papel = Role.DropdownList, afunda = false) { aberto = true }
                .fundo(c.bgSurface, 13).contorno(c.lineHairline, 13)
                .heightIn(min = 46.dp).padding(horizontal = 12.dp, vertical = 8.dp),
            Arrangement.spacedBy(8.dp), Alignment.CenterVertically,
        ) {
            Texto(opcoes.firstOrNull { it.first == valor }?.second.orEmpty(), 14.5f, Modifier.weight(1f), altura = MEDIA)
            Simbolo(Icones.caretDownBold, 12, c.inkSecondary)
        }
        if (aberto) MenuDeOpcoes(opcoes, valor, { aberto = false }) { aoMudar(it) }
    }
}

@Composable
fun <T> MenuDeOpcoes(opcoes: List<Pair<T, String>>, valor: T, aoFechar: () -> Unit, desenho: (@Composable (T) -> Unit)? = null, aoMudar: (T) -> Unit) {
    val c = cores
    Popup(Alignment.TopEnd, onDismissRequest = aoFechar, properties = PopupProperties(focusable = true)) {
        Entrando(200, 0.93f, -6) {
            Column(
                Modifier.padding(8.dp).vidroForte(canto(18), 12.dp).heightIn(max = 360.dp)
                    .width(IntrinsicSize.Max).defaultMinSize(minWidth = 208.dp)
                    .verticalScroll(rememberScrollState()).padding(6.dp),
            ) {
                for ((v, nome) in opcoes) {
                    val marcada = v == valor
                    Row(
                        Modifier.fillMaxWidth().semantics { stateDescription = if (marcada) "Marcado" else "Não marcado" }
                            .toque(papel = Role.RadioButton) { aoFechar(); aoMudar(v) }
                            .fundo(if (marcada) c.accentSoft else Color.Transparent, 12)
                            .heightIn(min = 44.dp).padding(horizontal = 12.dp, vertical = 6.dp),
                        Arrangement.spacedBy(10.dp), Alignment.CenterVertically,
                    ) {
                        desenho?.invoke(v)
                        Texto(nome, 14f, Modifier.weight(1f, false), peso = 500, cor = if (marcada) c.accent else c.inkPrimary, altura = MEDIA)
                        if (marcada) {
                            Spacer(Modifier.weight(0.001f))
                            Simbolo(Icones.checkBold, 14, c.accent)
                        }
                    }
                }
            }
        }
    }
}

/** Linha com chave de ligar e desligar. */
@Composable
fun Chave(ligada: Boolean, rotulo: String, modifier: Modifier = Modifier, disponivel: Boolean = true, aoMudar: (Boolean) -> Unit) {
    val c = cores
    val onde by animateFloatAsState(if (ligada) 1f else 0f, tween(220, easing = Suave), label = "chave")
    val trilho by animateColorAsState(if (ligada) c.accent else c.bgWell, tween(220), label = "trilho")
    Box(
        modifier.size(52.dp, 44.dp).semantics { contentDescription = rotulo }
            .toggleable(ligada, null, null, disponivel, Role.Switch, aoMudar),
        Alignment.Center,
    ) {
        Box(Modifier.size(48.dp, 28.dp).fundo(trilho, Pilula).border(1.dp, if (ligada) Color.Transparent else c.lineHairline, Pilula)) {
            Box(
                Modifier.padding(3.dp).size(22.dp).graphicsLayer { translationX = 20.dp.toPx() * onde }
                    .shadow(2.dp, CircleShape).background(Color.White, CircleShape),
            )
        }
    }
}

/* Campos ----------------------------------------------------------------------------------------- */

@Composable
fun NomeDoCampo(texto: String, modifier: Modifier = Modifier, cor: Color = cores.inkSecondary) =
    Texto(texto, 13f, modifier, peso = 600, cor = cor)

/** Campo de texto. [rotulo] é lido pelo leitor de tela; o nome visível fica por conta de quem usa. */
/** Onde fica o cursor quando o texto digitado ganha ou perde sinais, como as barras da data. */
fun cursorDepois(digitado: TextFieldValue, novo: String): Int {
    val cursor = digitado.selection.end
    if (cursor >= digitado.text.length) return novo.length
    var faltam = digitado.text.take(cursor).count(Char::isLetterOrDigit)
    for ((i, letra) in novo.withIndex()) {
        if (faltam == 0) return i
        if (letra.isLetterOrDigit()) faltam -= 1
    }
    return novo.length
}

@Composable
fun Campo(
    valor: String,
    aoMudar: (String) -> Unit,
    rotulo: String,
    modifier: Modifier = Modifier,
    dica: String = "",
    tipo: KeyboardType = KeyboardType.Text,
    maiusculas: KeyboardCapitalization = if (tipo == KeyboardType.Text) KeyboardCapitalization.Sentences else KeyboardCapitalization.None,
    acao: ImeAction = ImeAction.Default,
    aoConcluir: (() -> Unit)? = null,
    limite: Int = 0,
    linhas: Int = 1,
    tamanho: Float = 16f,
    peso: Int = 400,
    altura: Dp = 48.dp,
    raio: Int = 13,
    fundo: Color = cores.bgSurface,
    alinhar: TextAlign = TextAlign.Unspecified,
    erro: Boolean = false,
    ligado: Boolean = true,
    transformar: VisualTransformation = VisualTransformation.None,
    lados: Dp = 14.dp,
    depois: (@Composable RowScope.() -> Unit)? = null,
) {
    val c = cores
    var focado by remember { mutableStateOf(false) }
    val borda = if (erro) c.signalOver else if (focado) c.accent else c.lineHairline
    var escrito by remember { mutableStateOf(TextFieldValue(valor, TextRange(valor.length))) }
    val noCampo = if (escrito.text == valor) escrito else TextFieldValue(valor, TextRange(cursorDepois(escrito, valor)))
    SideEffect { if (noCampo != escrito) escrito = noCampo }
    // Em alguns aparelhos o teclado fica aberto quando o campo em uso sai da tela.
    val teclado = LocalSoftwareKeyboardController.current
    val largouEm = remember { longArrayOf(0) }
    DisposableEffect(teclado) { onDispose { if (focado || SystemClock.uptimeMillis() - largouEm[0] < 100) teclado?.hide() } }
    BasicTextField(
        noCampo,
        { novo ->
            escrito = novo
            val texto = if (limite > 0) novo.text.take(limite) else novo.text
            if (texto != valor) aoMudar(texto)
        },
        modifier.fillMaxWidth().onFocusChanged {
            if (focado && !it.isFocused) largouEm[0] = SystemClock.uptimeMillis() // ao sair da tela, o campo perde o foco logo antes
            focado = it.isFocused
        }.semantics { contentDescription = rotulo },
        enabled = ligado,
        textStyle = estilo(tamanho, c.inkPrimary, peso, alinhar = alinhar),
        keyboardOptions = KeyboardOptions(maiusculas, tipo != KeyboardType.Password && tipo != KeyboardType.Email, tipo, acao),
        keyboardActions = KeyboardActions { if (aoConcluir != null) aoConcluir() else defaultKeyboardAction(acao) },
        singleLine = linhas == 1,
        minLines = linhas,
        visualTransformation = transformar,
        cursorBrush = SolidColor(c.accent),
    ) { interno ->
        Row(
            Modifier.fundo(fundo, raio).contorno(borda, raio, if (focado || erro) 1.5.dp else 1.dp)
                .heightIn(min = altura).padding(horizontal = lados, vertical = if (linhas > 1) 12.dp else 6.dp),
            verticalAlignment = if (linhas > 1) Alignment.Top else Alignment.CenterVertically,
        ) {
            Box(Modifier.weight(1f), if (alinhar == TextAlign.Center) Alignment.Center else Alignment.CenterStart) {
                if (valor.isEmpty() && dica.isNotEmpty()) Texto(dica, tamanho, Modifier.fillMaxWidth(), peso, c.inkTertiary, alinhar = alinhar)
                interno()
            }
            depois?.invoke(this)
        }
    }
}

@Composable
fun Erro(texto: String?, modifier: Modifier = Modifier) {
    if (texto != null) {
        Texto(texto, 13f, modifier.semantics { liveRegion = LiveRegionMode.Assertive }, peso = 500, cor = cores.signalOver, altura = MEDIA)
    }
}

/* Partes ----------------------------------------------------------------------------------------- */

@Composable
fun Barra(parte: Float, cor: Color, modifier: Modifier = Modifier, fundo: Color = cores.bgWell, altura: Dp = 6.dp) {
    val v by animateFloatAsState(parte.coerceIn(0f, 1f), tween(320, easing = Suave), label = "barra")
    Spacer(
        modifier.fillMaxWidth().height(altura).fundo(fundo, Pilula).drawBehind {
            if (v > 0f) drawRoundRect(cor, size = Size(size.width * v, size.height), cornerRadius = androidx.compose.ui.geometry.CornerRadius(size.height / 2))
        },
    )
}

/** Anel de progresso com algo no meio. */
@Composable
fun Anel(parte: Float, cor: Color, tamanho: Dp, espessura: Dp, modifier: Modifier = Modifier, dentro: @Composable BoxScope.() -> Unit) {
    val c = cores
    val v by animateFloatAsState(parte.coerceIn(0f, 1f), tween(320, easing = Suave), label = "anel")
    Box(
        modifier.size(tamanho).drawBehind {
            val l = espessura.toPx()
            val folga = size.width * 10f / 112f
            val area = Size(size.width - folga * 2, size.height - folga * 2)
            drawArc(c.bgWell, 0f, 360f, false, Offset(folga, folga), area, style = Stroke(l))
            if (v > 0f) drawArc(cor, -90f, 360f * v, false, Offset(folga, folga), area, style = Stroke(l, cap = StrokeCap.Round))
        },
        Alignment.Center, content = dentro,
    )
}

/** Mais informações dentro do mesmo cartão. */
@Composable
fun Detalhes(aberto: Boolean, aoMudar: (Boolean) -> Unit, fechado: String = "Detalhes", ocultar: String = "Ocultar", resumo: @Composable () -> Unit, conteudo: @Composable ColumnScope.() -> Unit) {
    val c = cores
    val giro by animateFloatAsState(if (aberto) 180f else 0f, tween(260, easing = Suave), label = "seta")
    Column {
        Row(
            Modifier.fillMaxWidth().semantics { stateDescription = if (aberto) "Aberto" else "Fechado" }
                .toque { aoMudar(!aberto) }.heightIn(min = 38.dp).padding(top = 8.dp),
            Arrangement.spacedBy(8.dp), Alignment.CenterVertically,
        ) {
            Box(Modifier.weight(1f)) { resumo() }
            val cor = if (aberto) c.accent else c.inkTertiary
            Texto(if (aberto) ocultar else fechado, 11.5f, peso = 600, cor = cor)
            Simbolo(Icones.caretDownBold, 11, cor, Modifier.graphicsLayer { rotationZ = giro })
        }
        Desdobrar(aberto) {
            Column(
                Modifier.padding(top = 8.dp).fillMaxWidth().fundo(c.bgWell.copy(alpha = 0.68f), 14)
                    .contorno(c.lineHairline.copy(alpha = 0.75f), 14).padding(12.dp),
                content = conteudo,
            )
        }
    }
}

@Composable
fun Desdobrar(aberto: Boolean, modifier: Modifier = Modifier, conteudo: @Composable () -> Unit) = AnimatedVisibility(
    aberto, modifier,
    enter = expandVertically(tween(260, easing = Suave)) + fadeIn(tween(220)),
    exit = shrinkVertically(tween(260, easing = Suave)) + fadeOut(tween(160)),
) { conteudo() }

/** Aparece com um movimento curto, uma vez. [desce] em dp: negativo vem de cima. */
@Composable
fun Entrando(ms: Int = 230, escala: Float = 0.985f, desce: Int = -5, espera: Int = 0, origem: TransformOrigin = TransformOrigin.Center, conteudo: @Composable () -> Unit) {
    val passo = remember { androidx.compose.animation.core.Animatable(0f) }
    androidx.compose.runtime.LaunchedEffect(Unit) { passo.animateTo(1f, tween(ms, espera, Suave)) }
    Box(
        Modifier.graphicsLayer {
            val v = passo.value
            alpha = v
            scaleX = escala + (1 - escala) * v
            scaleY = scaleX
            translationY = desce.dp.toPx() * (1 - v)
            transformOrigin = origem
        },
        propagateMinConstraints = true,
    ) { conteudo() }
}

/** Ícone que troca com um pulo curto. */
@Composable
fun IconeQueTroca(icone: Icone, tamanho: Int, cor: Color) = AnimatedContent(
    icone,
    transitionSpec = { (fadeIn(tween(160)) + scaleIn(tween(220, easing = Mola), 0.65f)) togetherWith fadeOut(tween(40)) },
    label = "ícone",
) { Simbolo(it, tamanho, cor) }

/** Linha de lista que leva a outro lugar. */
@Composable
fun Linha(
    titulo: String,
    modifier: Modifier = Modifier,
    detalhe: String? = null,
    icone: Icone? = null,
    fundoIcone: Color = cores.accentSoft,
    corIcone: Color = cores.accent,
    cor: Color = cores.inkPrimary,
    depois: (@Composable () -> Unit)? = { Simbolo(Icones.caretRightBold, 13, cores.inkTertiary) },
    aoTocar: () -> Unit,
) = Row(
    modifier.fillMaxWidth().toque(afunda = false, aoTocar = aoTocar).heightIn(min = 64.dp).padding(horizontal = 16.dp, vertical = 12.dp),
    Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
) {
    if (icone != null) Quadro(icone, fundoIcone, corIcone)
    Column(Modifier.weight(1f)) {
        Texto(titulo, 15f, peso = 600, cor = cor, altura = MEDIA)
        if (detalhe != null) Texto(detalhe, 13f, Modifier.padding(top = 2.dp), cor = cores.inkSecondary, altura = MEDIA)
    }
    depois?.invoke()
}

/** Quadro cheio, para quando ainda não há nada. */
@Composable
fun Vazio(icone: Icone, titulo: String, texto: String?, modifier: Modifier = Modifier, acao: (@Composable () -> Unit)? = null) = Column(
    modifier.fillMaxWidth().padding(vertical = 24.dp, horizontal = 12.dp), Arrangement.spacedBy(8.dp), Alignment.CenterHorizontally,
) {
    Quadro(icone, cores.accentSoft, cores.accent, 56, 18, 28)
    Texto(titulo, 15.5f, Modifier.padding(top = 4.dp), peso = 600, alinhar = TextAlign.Center)
    if (texto != null) Texto(texto, 13.5f, cor = cores.inkSecondary, alinhar = TextAlign.Center)
    acao?.invoke()
}

@Composable
fun Preencher(modifier: Modifier = Modifier) = Box(modifier.fillMaxSize())

/** Volta para a tela anterior, no alto à esquerda. */
@Composable
fun Voltar(texto: String = "Voltar", cor: Color = cores.accent, aoTocar: () -> Unit = LocalLoja.current.nav::voltar) = Row(
    Modifier.toque(aoTocar = aoTocar).heightIn(min = 44.dp).padding(end = 10.dp),
    Arrangement.spacedBy(6.dp), Alignment.CenterVertically,
) {
    Simbolo(Icones.arrowLeftBold, 16, cor)
    Texto(texto, 15f, peso = 600, cor = cor)
}

/** Título de um grupo de linhas, com uma ação discreta à direita. */
@Composable
fun TituloDoGrupo(titulo: String, acao: String? = null, icone: Icone? = null, seta: Boolean = false, aoTocar: () -> Unit = {}) = Row(
    Modifier.fillMaxWidth().heightIn(min = 44.dp).padding(horizontal = 4.dp), Arrangement.SpaceBetween, Alignment.CenterVertically,
) {
    Titulo(titulo, 16f, Modifier.weight(1f), espaco = -0.015f)
    if (acao != null) Row(
        Modifier.toque(aoTocar = aoTocar).heightIn(min = 44.dp).padding(start = 12.dp), Arrangement.spacedBy(5.dp), Alignment.CenterVertically,
    ) {
        if (icone != null) Simbolo(icone, 11, cores.accent)
        Texto(acao, 13.5f, peso = 600, cor = cores.accent)
        if (seta) Simbolo(Icones.caretRightBold, 11, cores.accent)
    }
}

/** Um número com o nome em cima. */
@Composable
fun RowScope.Numero(nome: String, valor: String, tamanho: Float = 18f, cor: Color = cores.inkPrimary) = Column(
    Modifier.weight(1f).fillMaxHeight().fundo(cores.bgSurface, 16).padding(horizontal = 8.dp, vertical = 12.dp),
    Arrangement.spacedBy(2.dp), Alignment.CenterHorizontally,
) {
    Texto(nome, 11.5f, cor = cores.inkSecondary, alinhar = TextAlign.Center)
    Texto(valor, tamanho, peso = 700, cor = cor, alinhar = TextAlign.Center, altura = CURTA)
}
