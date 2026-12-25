package app.grandfit.ui.janelas

import android.app.DatePickerDialog
import android.app.TimePickerDialog
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.height
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.ProgressBarRangeInfo
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.progressBarRangeInfo
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.setProgress
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import app.grandfit.dados.MESES
import app.grandfit.estado.Loja
import app.grandfit.ui.Campo
import app.grandfit.ui.Fase
import app.grandfit.ui.Icone
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.NomeDoCampo
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.contorno
import app.grandfit.ui.cores
import app.grandfit.ui.fundo
import app.grandfit.ui.toque
import kotlinx.coroutines.delay
import java.time.LocalDate
import java.time.LocalTime
import kotlin.math.roundToInt

/** O passo do botão que grava. A gravação continua mesmo se a pessoa fechar a janela no meio. */
@Stable
class Salvar(private val loja: Loja) {
    var fase by mutableStateOf(Fase.Parado)

    /** [acao] devolve falso quando não gravou: o botão volta e a janela continua aberta. */
    fun agora(depois: () -> Unit, acao: suspend () -> Boolean) {
        if (fase != Fase.Parado) return
        fase = Fase.Trabalhando
        loja.fazer {
            if (acao()) {
                fase = Fase.Feito
                delay(210)
                depois()
            } else {
                fase = Fase.Parado
            }
        }
    }
}

@Composable
fun lembrarSalvar(): Salvar {
    val loja = LocalLoja.current
    return remember { Salvar(loja) }
}

/** Nome em cima e campo embaixo. */
@Composable
fun CampoComNome(
    nome: String, valor: String, aoMudar: (String) -> Unit, modifier: Modifier = Modifier, dica: String = "",
    tipo: KeyboardType = KeyboardType.Text, limite: Int = 0, tamanho: Float = 16f, peso: Int = 400, altura: Dp = 48.dp,
    cor: Color = cores.inkSecondary, fundo: Color = cores.bgSurface, ligado: Boolean = true, erro: Boolean = false, aoConcluir: (() -> Unit)? = null,
) = Column(modifier, Arrangement.spacedBy(6.dp)) {
    NomeDoCampo(nome, cor = cor)
    Campo(valor, aoMudar, nome, dica = dica, tipo = tipo, limite = limite, tamanho = tamanho, peso = peso, altura = altura, raio = 14, fundo = fundo, ligado = ligado, erro = erro, aoConcluir = aoConcluir)
}

/** Atalhos ao lado do campo de número. */
@Composable
fun Atalho(texto: String, marcado: Boolean, cor: Color = cores.accent, suave: Color = cores.accentSoft, modifier: Modifier = Modifier, aoTocar: () -> Unit) = Box(
    modifier.semantics { stateDescription = if (marcado) "Marcado" else "Não marcado" }.toque(aoTocar = aoTocar)
        .fundo(if (marcado) suave else cores.bgWell, 12).heightIn(min = 44.dp).padding(horizontal = 11.dp),
    Alignment.Center,
) { Texto(texto, 13f, peso = 600, cor = if (marcado) cor else cores.inkSecondary) }

/** Botão de apoio, sem disputar com o principal. */
@Composable
fun BotaoCalmo(
    texto: String, modifier: Modifier = Modifier, icone: Icone? = null, fundo: Color = cores.bgWell, cor: Color = cores.inkPrimary,
    altura: Dp = 46.dp, tamanho: Float = 14f, raio: Int = 13, borda: Color = Color.Transparent, ligado: Boolean = true, aoTocar: () -> Unit,
) = Row(
    modifier.fillMaxWidth().toque(ligado = ligado, aoTocar = aoTocar).fundo(fundo, raio).contorno(borda, raio)
        .heightIn(min = altura).padding(horizontal = 12.dp, vertical = 6.dp),
    Arrangement.spacedBy(6.dp, Alignment.CenterHorizontally), Alignment.CenterVertically,
) {
    if (icone != null) Simbolo(icone, 17, cor)
    Texto(texto, tamanho, peso = 600, cor = cor, alinhar = TextAlign.Center)
}

/** Aviso dentro da janela. */
@Composable
fun Recado(texto: String?, erro: Boolean, icone: Icone? = null) {
    if (texto.isNullOrEmpty()) return
    val c = cores
    val cor = if (erro) c.signalOver else c.accent
    Row(
        Modifier.fillMaxWidth().semantics { liveRegion = if (erro) LiveRegionMode.Assertive else LiveRegionMode.Polite }
            .fundo(if (erro) c.signalOverSoft else c.accentSoft, 14).padding(horizontal = 16.dp, vertical = 12.dp),
        Arrangement.spacedBy(10.dp),
    ) {
        if (icone != null) Simbolo(icone, 18, cor)
        Texto(texto, 13.5f, peso = 500, cor = cor, altura = MEDIA)
    }
}

@Composable
private fun CampoQueAbre(rotulo: String, texto: String, modifier: Modifier, altura: Dp, fundo: Color, aoTocar: () -> Unit) = Box(
    modifier.fillMaxWidth().toque("$rotulo: $texto", afunda = false, aoTocar = aoTocar).fundo(fundo, 14).contorno(cores.lineHairline, 14)
        .heightIn(min = altura).padding(horizontal = 14.dp, vertical = 6.dp),
    Alignment.CenterStart,
) { Texto(texto, 15f, peso = 500) }

@Composable
fun CampoData(rotulo: String, dia: LocalDate, modifier: Modifier = Modifier, ate: LocalDate? = null, altura: Dp = 50.dp, aoMudar: (LocalDate) -> Unit) {
    val context = LocalContext.current
    CampoQueAbre(rotulo, "${dia.dayOfMonth} ${MESES[dia.monthValue - 1]} ${dia.year}", modifier, altura, cores.bgSurface) {
        DatePickerDialog(context, { _, a, m, d -> aoMudar(LocalDate.of(a, m + 1, d)) }, dia.year, dia.monthValue - 1, dia.dayOfMonth).apply {
            if (ate != null) datePicker.maxDate = ate.plusDays(1).atStartOfDay(java.time.ZoneId.systemDefault()).toInstant().toEpochMilli() - 1
        }.show()
    }
}

@Composable
fun CampoHora(rotulo: String, hora: String, modifier: Modifier = Modifier, aoMudar: (String) -> Unit) {
    val context = LocalContext.current
    CampoQueAbre(rotulo, hora, modifier, 44.dp, cores.bgCanvas) {
        val t = LocalTime.parse(hora)
        TimePickerDialog(context, { _, h, m -> aoMudar("%02d:%02d".format(h, m)) }, t.hour, t.minute, true).show()
    }
}

/** Ajuste fino arrastando. */
@Composable
fun Regua(valor: Double, de: Double, ate: Double, passo: Double, rotulo: String, texto: String, cor: Color = cores.accent, aoMudar: (Double) -> Unit) {
    val c = cores
    val mudar by rememberUpdatedState(aoMudar)
    val parte = ((valor - de) / (ate - de)).coerceIn(0.0, 1.0).toFloat()
    var segurando by remember { mutableStateOf(false) }
    fun em(p: Float) = (de + (((ate - de) * p) / passo).roundToInt() * passo).coerceIn(de, ate)
    Box(
        Modifier.fillMaxWidth().height(40.dp)
            .semantics {
                contentDescription = rotulo
                stateDescription = texto
                progressBarRangeInfo = ProgressBarRangeInfo(valor.toFloat(), de.toFloat()..ate.toFloat(), ((ate - de) / passo).roundToInt() - 1)
                setProgress { mudar(em(((it - de) / (ate - de)).toFloat())); true }
            }
            .pointerInput(de, ate) {
                val raio = 12.dp.toPx()
                detectTapGestures { mudar(em(((it.x - raio) / (size.width - raio * 2)).coerceIn(0f, 1f))) }
            }
            .pointerInput(de, ate) {
                val raio = 12.dp.toPx()
                detectHorizontalDragGestures({ segurando = true }, { segurando = false }, { segurando = false }) { m, _ ->
                    m.consume()
                    mudar(em(((m.position.x - raio) / (size.width - raio * 2)).coerceIn(0f, 1f)))
                }
            }
            .drawBehind {
                val raio = 12.dp.toPx()
                val x = raio + (size.width - raio * 2) * parte
                val meio = size.height / 2
                val h = 6.dp.toPx()
                drawRoundRect(c.lineHairline, Offset(0f, meio - h / 2), Size(size.width, h), CornerRadius(h / 2))
                if (segurando) drawCircle(cor.copy(alpha = 0.18f), raio * 1.45f, Offset(x, meio))
                drawCircle(c.bgSurface, raio, Offset(x, meio))
                drawCircle(cor, raio - 1.25.dp.toPx(), Offset(x, meio), style = Stroke(2.5.dp.toPx()))
            },
    )
}
