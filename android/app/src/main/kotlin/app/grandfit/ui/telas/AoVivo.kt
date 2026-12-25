package app.grandfit.ui.telas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import app.grandfit.dados.ExercicioAoVivo
import app.grandfit.dados.Serie
import app.grandfit.dados.TreinoAoVivo
import app.grandfit.dados.arredondar
import app.grandfit.dados.lerNumero
import app.grandfit.dados.numero
import app.grandfit.dados.paraCampo
import app.grandfit.dados.relogio
import app.grandfit.dados.series
import app.grandfit.estado.Escolher
import app.grandfit.estado.Janela
import app.grandfit.estado.sugestaoDeCarga
import app.grandfit.ui.Barra
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.CURTA
import app.grandfit.ui.Campo
import app.grandfit.ui.Entrando
import app.grandfit.ui.Icone
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.Miniatura
import app.grandfit.ui.PaginaLista
import app.grandfit.ui.Pilula
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.canto
import app.grandfit.ui.contorno
import app.grandfit.ui.cores
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.janelas.BotaoCalmo
import app.grandfit.ui.toque
import app.grandfit.ui.trecho
import app.grandfit.ui.vidroForte
import kotlinx.coroutines.delay
import kotlin.math.max

@Composable
fun AoVivo() {
    val loja = LocalLoja.current
    val t = loja.treino.aoVivo ?: return
    var altura by remember { mutableIntStateOf(0) }
    fun incluir() = loja.treino.abrirBiblioteca(Escolher.ParaTreino)
    Box(Modifier.fillMaxSize()) {
        PaginaLista(24.dp) {
            // O cabeçalho fica parado por cima da lista.
            item("espaco") { Spacer(Modifier.height(with(LocalDensity.current) { altura.toDp() } + 16.dp)) }
            if (loja.treino.descansoAte > 0) item("descanso") { Descanso() }
            if (t.exercises.isEmpty()) item("vazio") { TreinoVazio(::incluir) }
            itemsIndexed(t.exercises, { _, e -> e.id }, { _, _ -> "exercicio" }) { i, ex ->
                Cartao(
                    ex, i, i == t.exercises.lastIndex,
                    ex.supersetGroup != null && t.exercises.getOrNull(i + 1)?.supersetGroup == ex.supersetGroup,
                    ex.supersetGroup != null && t.exercises.getOrNull(i - 1)?.supersetGroup == ex.supersetGroup,
                )
            }
            item("fim") { Fim(::incluir) }
        }
        Cabecalho(t, Modifier.align(Alignment.TopCenter).statusBarsPadding().onSizeChanged { altura = it.height })
    }
}

@Composable
private fun Cabecalho(t: TreinoAoVivo, modifier: Modifier) {
    val loja = LocalLoja.current
    val c = cores
    Row(
        modifier.padding(start = 16.dp, end = 16.dp, top = 8.dp).widthIn(max = 398.dp).fillMaxWidth().vidroForte(canto(20), 10.dp)
            .padding(horizontal = 12.dp, vertical = 8.dp),
        Arrangement.spacedBy(8.dp), Alignment.CenterVertically,
    ) {
        BotaoIcone(Icones.caretDownBold, "Minimizar treino", tamanho = 16, cor = c.inkPrimary, fundo = c.bgWell) { loja.nav.fecharTelas() }
        Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
            Titulo(t.title, 15.5f, peso = 700, altura = CURTA, alinhar = TextAlign.Center)
            Texto("${relogio(tempoDeTreino(t))} · ${series(t.seriesFeitas)}", 12f, peso = 600, cor = c.accent, alinhar = TextAlign.Center)
        }
        Pilula(
            if (loja.treino.finalizando) "Salvando..." else "Finalizar", fundo = c.accent, cor = c.onAccent, tamanho = 14f, lados = 16.dp,
            ligado = !loja.treino.finalizando,
        ) { loja.fazer { loja.treino.finalizar() } }
    }
}

@Composable
private fun Descanso() {
    val treino = LocalLoja.current.treino
    val c = cores
    var agora by remember { mutableLongStateOf(System.currentTimeMillis()) }
    val fim = treino.descansoAte
    LaunchedEffect(fim) {
        while (true) {
            agora = System.currentTimeMillis()
            delay(250)
        }
    }
    val restam = max(0, ((fim - agora + 999) / 1000).toInt())
    Box(Modifier.padding(bottom = 12.dp)) {
        Entrando {
            Column(
                Modifier.fillMaxWidth().vidroForte(canto(18), 8.dp).contorno(c.accent, 18).padding(12.dp), Arrangement.spacedBy(8.dp),
            ) {
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                    Simbolo(Icones.timerDuotone, 19, c.accent)
                    Texto("Descanso", 13f, Modifier.semantics { liveRegion = LiveRegionMode.Polite }, peso = 600, cor = c.inkSecondary)
                    Texto(relogio(restam), 18f, Modifier.weight(1f), peso = 700, cor = c.accent)
                    Pilula("-15s", fundo = c.bgWell, tamanho = 12.5f, altura = 40.dp, lados = 10.dp, rotulo = "Tirar 15 segundos") { treino.ajustarDescanso(-15) }
                    Pilula("+15s", fundo = c.bgWell, tamanho = 12.5f, altura = 40.dp, lados = 10.dp, rotulo = "Somar 15 segundos") { treino.ajustarDescanso(15) }
                    Pilula("Pular", fundo = c.accentSoft, cor = c.accent, tamanho = 12.5f, altura = 40.dp, rotulo = "Pular descanso") { treino.pararDescanso() }
                }
                Barra(if (treino.descansoTotal > 0) restam / treino.descansoTotal.toFloat() else 0f, c.accent)
            }
        }
    }
}

@Composable
private fun TreinoVazio(aoIncluir: () -> Unit) = Column(
    Modifier.padding(bottom = 16.dp).fillMaxWidth().grupo().padding(24.dp), Arrangement.spacedBy(12.dp), Alignment.CenterHorizontally,
) {
    Texto("Treino livre pronto para começar", 16f, peso = 600, alinhar = TextAlign.Center)
    Texto("Adicione seu primeiro exercício da biblioteca animada para registrar séries e cargas.", 13.5f, cor = cores.inkSecondary, alinhar = TextAlign.Center)
    Pilula("Adicionar exercício", icone = Icones.plusBold, tamanhoIcone = 13, fundo = cores.accentSoft, cor = cores.accent, tamanho = 14f, altura = 46.dp, lados = 20.dp, aoTocar = aoIncluir)
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Cartao(ex: ExercicioAoVivo, posicao: Int, ultimo: Boolean, comProximo: Boolean, comAnterior: Boolean) {
    val loja = LocalLoja.current
    val treino = loja.treino
    val c = cores
    var anotando by remember { mutableStateOf(false) }
    Column(
        Modifier.padding(bottom = 12.dp).fillMaxWidth().grupo().marcaDeBloco(comProximo || comAnterior).padding(14.dp),
        Arrangement.spacedBy(12.dp),
    ) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Row(
                Modifier.weight(1f).toque { treino.abrirDetalhe(treino.exercicio(ex.exerciseId) ?: ex.exercise) },
                Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
            ) {
                Miniatura(ex.exercise)
                Column(Modifier.weight(1f)) {
                    Titulo(ex.exercise.namePt, 15f, peso = 700, altura = MEDIA)
                    Texto(
                        buildAnnotatedString {
                            append("Descanso ${ex.restSeconds}s")
                            if (ex.targetRepsMin != null && ex.targetRepsMax != null) {
                                append(" · Meta ${ex.targetRepsMin}–${ex.targetRepsMax} ${if (ex.exercise.porTempo) "s" else "reps"}")
                            }
                            if (comProximo || comAnterior) {
                                append(" · ")
                                withStyle(trecho(c.accent, 700)) { append("Supersérie") }
                            }
                        },
                        12f, Modifier.padding(top = 2.dp), cor = c.inkSecondary,
                    )
                }
            }
            BotaoIcone(Icones.trashDuotone, "Remover ${ex.exercise.namePt}", tamanho = 16, cor = c.inkTertiary) { loja.fazer { treino.retirar(posicao) } }
        }
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Ferramenta("Substituir", Icones.arrowsLeftRightDuotone) { treino.abrirBiblioteca(Escolher.Trocar(posicao, ex.exercise.muscleGroup)) }
            if (!ex.exercise.porTempo) Ferramenta("Anilhas", Icones.calculatorDuotone) {
                loja.nav.abrir(Janela.Anilhas(ex.sets.firstNotNullOfOrNull { s -> s.weightKg?.takeIf { it > 0 } } ?: 60.0))
            }
            Ferramenta("Nota", Icones.notePencilDuotone, ex.notes.isNotEmpty()) { anotando = !anotando }
            if (!ultimo) Ferramenta("Bi-set", Icones.linkSimpleDuotone, comProximo) { loja.fazer { treino.juntarComProximo(posicao) } }
        }
        if (anotando) {
            Campo(ex.notes, { loja.fazer { treino.anotarNoTreino(posicao, it) } }, "Nota de ${ex.exercise.namePt}", dica = "Ex.: Banco furo 4, pegada supinada", limite = 240, tamanho = 13.5f, altura = 44.dp, raio = 11, fundo = c.bgWell, aoConcluir = { anotando = false })
        } else if (ex.notes.isNotEmpty()) {
            Texto(ex.notes, 12.5f, Modifier.fillMaxWidth().fundo(c.bgWell, 11).padding(horizontal = 12.dp, vertical = 6.dp), cor = c.inkSecondary)
        }
        val sugestao = remember(ex.exercise, ex.targetRepsMax) { sugestaoDeCarga(ex) }
        if (sugestao != null) Row(
            Modifier.fillMaxWidth().fundo(c.accentSoft, 11).padding(horizontal = 12.dp, vertical = 6.dp), Arrangement.spacedBy(6.dp), Alignment.CenterVertically,
        ) {
            Simbolo(Icones.sparkleDuotone, 14, c.accent)
            Texto(sugestao, 12f, peso = 600, cor = c.accent)
        }
        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            val colunas = Colunas.de(ex, treino.preferencias.showRpe)
            Titulos(colunas)
            ex.sets.forEachIndexed { i, s -> androidx.compose.runtime.key(s.id) { LinhaDaSerie(ex, posicao, i, s, colunas) } }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            BotaoCalmo("Adicionar série", Modifier.weight(1f), Icones.plusBold, altura = 44.dp, tamanho = 13f, raio = 11) { loja.fazer { treino.maisUmaSerie(posicao) } }
            if (ex.sets.size > 1) Pilula("-1 série", cor = c.inkTertiary, tamanho = 12.5f, rotulo = "Remover última série") {
                loja.fazer { treino.menosUmaSerie(posicao, ex.sets.lastIndex) }
            }
        }
    }
}

@Composable
private fun Ferramenta(texto: String, icone: Icone, ligada: Boolean = false, aoTocar: () -> Unit) = Pilula(
    texto, icone = icone, tamanhoIcone = 14, fundo = if (ligada) cores.accentSoft else cores.bgWell, cor = if (ligada) cores.accent else cores.inkSecondary,
    tamanho = 12f, altura = 38.dp, lados = 10.dp, aoTocar = aoTocar,
)

/** Um campo da série: o nome no alto da tabela, a largura e como ler e gravar. */
private class Coluna(
    val nome: String, val largura: Dp, val rotulo: String, val inteiro: Boolean, val dica: String,
    val ler: (Serie) -> Double?, val gravar: (Serie, Double?) -> Serie,
)

private object Colunas {
    private fun carga(corpo: Boolean) = Coluna(if (corpo) "+kg" else "kg", 72.dp, "Carga em kg", false, if (corpo) "0" else "kg", { it.weightKg }) { s, v -> s.copy(weightKg = v?.coerceAtMost(1000.0)) }
    private val reps = Coluna("Reps", 62.dp, "Repetições", true, "reps", { it.reps?.toDouble() }) { s, v -> s.copy(reps = v?.toInt()?.coerceAtMost(500)) }
    private val esforco = Coluna("RPE", 48.dp, "RPE", false, "8", { it.rpe }) { s, v -> s.copy(rpe = v?.coerceAtMost(10.0)) }
    private fun tempo(nome: String, largura: Dp) = Coluna(nome, largura, "Tempo em segundos", true, "", { it.durationSec?.toDouble() }) { s, v -> s.copy(durationSec = v?.toInt()?.coerceAtMost(36_000)) }
    private val distancia = Coluna("Metros", 76.dp, "Distância em metros", true, "", { it.distanceM }) { s, v -> s.copy(distanceM = v) }
    private val porTempo = listOf(tempo("Segundos", 92.dp))
    private val porDistancia = listOf(distancia, tempo("Seg", 68.dp))
    private val comCarga = listOf(carga(false), reps)
    private val doCorpo = listOf(carga(true), reps)

    fun de(ex: ExercicioAoVivo, comEsforco: Boolean): List<Coluna> = when (ex.exercise.trackingMode) {
        "duration" -> porTempo
        "distance_duration" -> porDistancia
        else -> (if (ex.exercise.trackingMode == "bodyweight_reps") doCorpo else comCarga) + if (comEsforco) listOf(esforco) else emptyList()
    }
}

@Composable
private fun Titulos(colunas: List<Coluna>) = Row(Modifier.fillMaxWidth().padding(horizontal = 4.dp), Arrangement.spacedBy(6.dp), Alignment.CenterVertically) {
    val cor = cores.inkTertiary
    Texto("Série", 11f, Modifier.width(38.dp), peso = 600, cor = cor, alinhar = TextAlign.Center)
    Texto("Anterior", 11f, Modifier.weight(1f), peso = 600, cor = cor, alinhar = TextAlign.Center)
    for (col in colunas) Texto(col.nome, 11f, Modifier.width(col.largura), peso = 600, cor = cor, alinhar = TextAlign.Center)
    Texto("Feito", 11f, Modifier.width(44.dp), peso = 600, cor = cor, alinhar = TextAlign.Center)
}

private fun anterior(ex: ExercicioAoVivo, i: Int): String {
    val s = ex.exercise.lastSessionSets.getOrNull(i) ?: return "—"
    val peso = s.weightKg ?: 0.0
    val reps = s.reps ?: 0
    val segundos = s.durationSec ?: 0
    return when (ex.exercise.trackingMode) {
        "duration" -> if (segundos > 0) "${segundos}s" else "—"
        "distance_duration" -> listOfNotNull(
            s.distanceM?.takeIf { it > 0 }?.let { "${numero(it / 1000)} km" },
            if (segundos > 0) "${arredondar(segundos / 60.0)} min" else null,
        ).joinToString(" · ").ifEmpty { "—" }
        else -> if (peso > 0 && reps > 0) "${numero(peso, 2)}×$reps" else if (reps > 0) "$reps reps" else "—"
    }
}

@Composable
private fun LinhaDaSerie(ex: ExercicioAoVivo, posicao: Int, i: Int, s: Serie, colunas: List<Coluna>) {
    val loja = LocalLoja.current
    val treino = loja.treino
    val c = cores
    val (letra, fundo, cor) = when (s.setType) {
        "warmup" -> Triple("A", c.mealBreakfastSoft, c.mealBreakfast)
        "drop" -> Triple("D", c.signalWaterSoft, c.signalWater)
        "failure" -> Triple("F", c.signalFireSoft, c.signalOver)
        else -> Triple("${s.setNumber}", c.bgWell, c.inkPrimary)
    }
    Row(
        Modifier.fillMaxWidth().fundo(if (s.completed) c.signalExerciseSoft else Color.Transparent, 12).padding(4.dp),
        Arrangement.spacedBy(6.dp), Alignment.CenterVertically,
    ) {
        Box(
            Modifier.size(38.dp, 44.dp).toque("Tipo da série ${s.setNumber}: ${nomeDoTipo(s.setType)}. Toque para trocar") { loja.fazer { treino.proximoTipo(posicao, i) } }.fundo(fundo, 10),
            Alignment.Center,
        ) { Texto(letra, 13f, peso = 700, cor = cor) }
        Texto(anterior(ex, i), 12f, Modifier.weight(1f), cor = c.inkSecondary, alinhar = TextAlign.Center)
        for (col in colunas) CampoDaSerie(col, s, "${col.rotulo} da série ${s.setNumber} de ${ex.exercise.namePt}") { v ->
            loja.fazer { treino.mudarSerie(posicao, i) { col.gravar(it, v) } }
        }
        Box(
            Modifier.size(44.dp).semantics { stateDescription = if (s.completed) "Concluída" else "Não concluída" }
                .toque(if (s.completed) "Desmarcar série ${s.setNumber}" else "Concluir série ${s.setNumber} de ${ex.exercise.namePt}", papel = Role.Checkbox) {
                    loja.fazer { treino.mudarSerie(posicao, i) { it.copy(completed = !it.completed) } }
                }.fundo(if (s.completed) c.signalExercise else c.bgWell, 12),
            Alignment.Center,
        ) { Simbolo(Icones.checkBold, 16, if (s.completed) Color.White else c.inkSecondary) }
    }
}

fun nomeDoTipo(tipo: String): String = when (tipo) {
    "warmup" -> "aquecimento"
    "drop" -> "drop"
    "failure" -> "falha"
    else -> "normal"
}

@Composable
private fun CampoDaSerie(col: Coluna, s: Serie, rotulo: String, aoMudar: (Double?) -> Unit) {
    val valor = col.ler(s)
    var texto by remember { mutableStateOf(paraCampo(valor)) }
    // O que está no campo vale enquanto disser o mesmo número: "62," não vira "62" no meio da digitação.
    if (lerNumero(texto.trimEnd(',', '.')) != valor) texto = paraCampo(valor)
    Campo(
        texto,
        { novo ->
            val limpo = novo.filter { it.isDigit() || !col.inteiro && (it == ',' || it == '.') }
            val lido = lerNumero(limpo.trimEnd(',', '.'))
            if (limpo.isEmpty() || lido != null) {
                texto = limpo
                aoMudar(lido)
            }
        },
        rotulo, Modifier.width(col.largura), col.dica, if (col.inteiro) KeyboardType.Number else KeyboardType.Decimal,
        limite = 6, tamanho = 15f, peso = 600, altura = 44.dp, raio = 11, alinhar = TextAlign.Center, lados = 4.dp,
    )
}

@Composable
private fun Fim(aoIncluir: () -> Unit) {
    val loja = LocalLoja.current
    val c = cores
    var descartando by remember { mutableStateOf(false) }
    Column(Modifier.padding(top = 4.dp), Arrangement.spacedBy(10.dp)) {
        BotaoCalmo("Adicionar exercício", icone = Icones.plusBold, fundo = c.bgSurface, cor = c.accent, tamanho = 14.5f, raio = 14, borda = c.lineHairline, aoTocar = aoIncluir)
        if (descartando) {
            Row(Modifier.fillMaxWidth().grupo().padding(14.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                Texto("Descartar este treino?", 13.5f, Modifier.weight(1f), peso = 500)
                Pilula("Manter", fundo = c.bgWell, tamanho = 13f, altura = 40.dp) { descartando = false }
                Pilula("Descartar", fundo = c.signalOver, cor = Color.White, tamanho = 13f, altura = 40.dp, lados = 14.dp) { loja.fazer { loja.treino.descartar() } }
            }
        } else {
            BotaoCalmo("Descartar treino", fundo = Color.Transparent, cor = c.signalOver, altura = 44.dp, tamanho = 13.5f) { descartando = true }
        }
    }
}
