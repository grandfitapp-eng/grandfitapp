package app.grandfit.ui.telas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import app.grandfit.dados.DIAS
import app.grandfit.dados.LETRAS
import app.grandfit.dados.MESES_INTEIROS
import app.grandfit.dados.Treino
import app.grandfit.dados.casa
import app.grandfit.dados.casasDoMes
import app.grandfit.dados.inteiro
import app.grandfit.dados.series
import app.grandfit.estado.Janela
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.Divisa
import app.grandfit.ui.Icones
import app.grandfit.ui.Linha
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.Pagina
import app.grandfit.ui.Pilula
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.TituloDoGrupo
import app.grandfit.ui.Voltar
import app.grandfit.ui.cores
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.toque
import java.time.LocalDate
import java.time.YearMonth

@Composable
fun Historico() {
    val loja = LocalLoja.current
    val todos = loja.treino.treinos
    val c = cores
    val ultimo = todos.firstOrNull()?.let { YearMonth.parse(it.logDate.take(7)) }
    // Abre no mês do treino mais recente, para nunca começar em um calendário vazio.
    var mes by remember { mutableStateOf(ultimo ?: YearMonth.now()) }
    var dia by remember { mutableStateOf<LocalDate?>(null) }
    var soDaqui by remember { mutableStateOf(false) }
    fun ir(novo: YearMonth) {
        mes = novo
        dia = null
    }
    // Busca ao trocar de mês e de novo quando a conta termina de carregar com esta tela aberta.
    LaunchedEffect(mes, loja.sincronizacoes) { soDaqui = !loja.treino.buscarPeriodo(mes.atDay(1), mes.atEndOfMonth()) }

    val doMes = todos.filter { it.logDate.startsWith(mes.toString()) }
    val visiveis = dia?.let { d -> doMes.filter { it.logDate == d.toString() } } ?: doMes
    val nomeDoMes = "${MESES_INTEIROS[mes.monthValue - 1]} ${mes.year}"

    Pagina(embaixo = 24.dp) {
        Box(Modifier.fillMaxWidth().padding(top = 4.dp), Alignment.CenterStart) {
            Voltar()
            Titulo("Histórico", 18f, Modifier.align(Alignment.Center), peso = 700, espaco = -0.02f)
        }
        Column(Modifier.fillMaxWidth().grupo().padding(14.dp), Arrangement.spacedBy(10.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                BotaoIcone(Icones.arrowLeftBold, "Mês anterior", tamanho = 14, cor = c.inkPrimary, fundo = c.bgWell) { ir(mes.minusMonths(1)) }
                Texto(nomeDoMes, 14.5f, Modifier.weight(1f).semantics { liveRegion = LiveRegionMode.Polite }, peso = 600, alinhar = TextAlign.Center)
                val atual = mes >= YearMonth.now()
                BotaoIcone(Icones.caretRightBold, "Próximo mês", Modifier.alpha(if (atual) 0.6f else 1f), tamanho = 14, cor = c.inkPrimary, fundo = c.bgWell, ligado = !atual) { ir(mes.plusMonths(1)) }
            }
            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Row { for (l in LETRAS) Texto(l, 11f, Modifier.weight(1f).padding(vertical = 4.dp), peso = 600, cor = c.inkSecondary, alinhar = TextAlign.Center) }
                val treinados = doMes.mapTo(HashSet()) { it.logDate }
                for (semana in casasDoMes(mes.year, mes.monthValue).chunked(7)) Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    for (casa in semana) Casa(casa, casa != null && casa.toString() in treinados, casa != null && casa == dia) { dia = if (dia == casa) null else casa }
                    repeat(7 - semana.size) { Spacer(Modifier.weight(1f)) }
                }
            }
        }
        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            TituloDoGrupo(
                dia?.let { "Dia ${it.dayOfMonth}" } ?: if (doMes.isEmpty()) nomeDoMes else if (doMes.size == 1) "1 treino no mês" else "${doMes.size} treinos no mês",
                if (dia != null) "Ver o mês todo" else null,
            ) { dia = null }
            if (soDaqui) Texto("Sem conexão. Aqui estão só os treinos salvos neste aparelho.", 12.5f, Modifier.padding(horizontal = 4.dp), cor = c.inkSecondary)
            if (visiveis.isEmpty()) SemTreinos(ultimo) { ir(it) } else Column(Modifier.grupo()) {
                visiveis.forEachIndexed { i, t ->
                    if (i > 0) Divisa()
                    Linha(t.title, detalhe = detalheDo(t)) { loja.nav.abrir(Janela.DetalheTreino(t)) }
                }
            }
        }
    }
}

private fun detalheDo(t: Treino): String {
    val d = LocalDate.parse(t.logDate)
    return "${DIAS[d.casa]}, ${d.dayOfMonth} · ${minutosDe(t.durationSec)} · ${series(t.totalSets)} · ${inteiro(t.totalVolumeKg)} kg"
}

@Composable
private fun RowScope.Casa(d: LocalDate?, comTreino: Boolean, escolhida: Boolean, aoTocar: () -> Unit) {
    val c = cores
    val lugar = Modifier.weight(1f).height(44.dp)
    when {
        d == null -> Spacer(lugar)
        comTreino -> Box(
            lugar.semantics { selected = escolhida }.toque("Dia ${d.dayOfMonth}, com treino", aoTocar = aoTocar).fundo(if (escolhida) c.accentFill else c.accentSoft, 12),
            Alignment.Center,
        ) { Texto("${d.dayOfMonth}", 13.5f, peso = 700, cor = if (escolhida) c.onAccent else c.accent) }
        else -> Box(lugar.fundo(Color.Transparent, 12), Alignment.Center) { Texto("${d.dayOfMonth}", 13.5f, cor = c.inkSecondary) }
    }
}

@Composable
private fun SemTreinos(ultimo: YearMonth?, aoIr: (YearMonth) -> Unit) = Column(
    Modifier.fillMaxWidth().grupo().heightIn(min = 80.dp).padding(horizontal = 20.dp, vertical = 24.dp),
    Arrangement.spacedBy(12.dp), Alignment.CenterHorizontally,
) {
    Texto("Nenhum treino concluído neste mês.", 14f, cor = cores.inkSecondary, alinhar = TextAlign.Center)
    if (ultimo != null) Pilula("Ir para o último treino", fundo = cores.bgWell, cor = cores.accent, tamanho = 14f, lados = 16.dp) { aoIr(ultimo) }
}
