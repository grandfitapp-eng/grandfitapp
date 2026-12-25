package app.grandfit.ui.telas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import app.grandfit.dados.Resumo
import app.grandfit.dados.dataDeIso
import app.grandfit.dados.decimal
import app.grandfit.dados.umaCasa
import app.grandfit.estado.Janela
import app.grandfit.ui.Barra
import app.grandfit.ui.Botao
import app.grandfit.ui.Divisa
import app.grandfit.ui.Icones
import app.grandfit.ui.LinhaDoTempo
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.Pagina
import app.grandfit.ui.Ponto
import app.grandfit.ui.Quadro
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.TituloDaTela
import app.grandfit.ui.cores
import app.grandfit.ui.grupo
import app.grandfit.ui.toque
import app.grandfit.ui.trecho
import kotlin.math.abs

/** Quanto do caminho até o peso desejado já foi feito. */
fun caminhoDoPeso(inicial: Double, atual: Double, alvo: Double): Float {
    val total = abs(inicial - alvo)
    return if (total < 0.1) 1f else (abs(inicial - atual) / total).toFloat().coerceIn(0f, 1f)
}

/** O resultado da Dieta e do Treino: peso, IMC, meta e marcos. */
@Composable
fun Corpo() {
    val loja = LocalLoja.current
    val p = loja.progresso
    val c = cores
    LaunchedEffect(Unit) { loja.fazer { p.buscar() } }
    Pagina {
        TituloDaTela("Corpo", Modifier.padding(top = 4.dp).heightIn(min = 40.dp))
        Periodo()
        PesoAtual(p.resumo)
        ImcEMeta(p.resumo)
        if (p.resumo.weightSeries.isNotEmpty()) Historico(p.resumo)
        Row(
            Modifier.fillMaxWidth().toque { loja.nav.abrir(Janela.Conquistas) }.grupo().heightIn(min = 60.dp).padding(horizontal = 16.dp, vertical = 10.dp),
            Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
        ) {
            Quadro(Icones.trophyDuotone, c.signalFireSoft, c.signalFire, 32, 10, 17)
            Column(Modifier.weight(1f)) {
                Texto("Marcos de consistência", 15f, peso = 500)
                Texto("${p.conquistas.count { it.achieved }} de ${p.conquistas.size} conquistados", 12.5f, cor = c.inkSecondary)
            }
            Simbolo(Icones.caretRightBold, 13, c.inkTertiary)
        }
    }
}

@Composable
private fun PesoAtual(r: Resumo) {
    val loja = LocalLoja.current
    val c = cores
    val serie = r.weightSeries
    val alvo = r.targetWeightKg
    val inicial = r.initialWeightKg ?: r.currentWeightKg
    Cartao(14) {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.Bottom) {
            Column(Modifier.weight(1f)) {
                Texto("Peso atual", 13f, Modifier.semantics { heading() }, peso = 600, cor = c.inkSecondary)
                Texto("${decimal(r.currentWeightKg)} kg", 30f, peso = 700, espaco = -0.03f)
            }
            if (r.weeklyPaceKg != 0.0) Texto(
                "${if (r.weeklyPaceKg > 0) "+" else ""}${decimal(r.weeklyPaceKg, 2)} kg por semana", 12.5f, Modifier.padding(bottom = 6.dp), peso = 600,
                cor = if (r.weeklyPaceKg < 0) c.signalExercise else c.accent, alinhar = TextAlign.End,
            )
        }
        val pontos = remember(r) {
            when (serie.size) {
                0 -> listOf(Ponto("Início", r.currentWeightKg), Ponto("Hoje", r.currentWeightKg))
                1 -> listOf(Ponto("Início", serie[0].weightKg), Ponto("Hoje", serie[0].weightKg))
                else -> serie.map { Ponto(diaEMes(it.logDate), it.weightKg) }
            }
        }
        LinhaDoTempo(pontos, "Evolução do peso, de ${decimal(pontos.first().valor)} a ${decimal(pontos.last().valor)} kg", alvo)
        if (alvo != null) Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Barra(caminhoDoPeso(inicial, r.currentWeightKg, alvo), c.accent)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                val mudou = r.lostWeightKg ?: 0.0
                Texto(
                    buildAnnotatedString {
                        append("Variação: ")
                        withStyle(trecho(c.inkPrimary, 700)) { append("${if (mudou > 0) "-" else if (mudou < 0) "+" else ""}${decimal(abs(mudou))} kg") }
                    },
                    12.5f, Modifier.weight(1f), cor = c.inkSecondary,
                )
                if (r.remainingWeightKg != null) Texto(
                    buildAnnotatedString {
                        append("Faltam ")
                        withStyle(trecho(c.inkPrimary, 700)) { append("${decimal(r.remainingWeightKg)} kg") }
                    },
                    12.5f, cor = c.inkSecondary,
                )
            }
        }
        Botao("Registrar peso", icone = Icones.plusBold) { loja.nav.abrir(Janela.Peso) }
    }
}

@Composable
private fun ImcEMeta(r: Resumo) = Column(Modifier.fillMaxWidth().grupo()) {
    val objetivo = when (LocalLoja.current.perfil.goalType) {
        "lose" -> "Perder peso"
        "gain" -> "Ganhar massa"
        else -> "Manter peso"
    }
    Medida("IMC", r.bmiLabel, decimal(r.bmi))
    Divisa()
    Medida("Meta", "$objetivo, começando em ${decimal(r.initialWeightKg ?: r.currentWeightKg)} kg", r.targetWeightKg?.let { "${decimal(it)} kg" } ?: "Sem peso definido")
}

@Composable
private fun Medida(nome: String, detalhe: String, valor: String) = Row(
    Modifier.fillMaxWidth().semantics(true) { }.heightIn(min = 60.dp).padding(horizontal = 16.dp, vertical = 10.dp),
    Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
) {
    Column(Modifier.weight(1f)) {
        Texto(nome, 15f, peso = 500)
        Texto(detalhe, 12.5f, cor = cores.inkSecondary)
    }
    Texto(valor, 17f, peso = 700, alinhar = TextAlign.End)
}

@Composable
private fun Historico(r: Resumo) = Cartao(10) {
    val c = cores
    Cabeca("Histórico de pesagens", "${r.weightSeries.size} no período")
    val recentes = r.weightSeries.asReversed()
    recentes.take(8).forEachIndexed { i, p ->
        if (i > 0) Divisa()
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Texto(dataDeIso(p.logDate), 14f, Modifier.weight(1f), cor = c.inkSecondary)
            val mudou = recentes.getOrNull(i + 1)?.let { umaCasa(p.weightKg - it.weightKg) } ?: 0.0
            if (mudou != 0.0) Texto(
                "${if (mudou < 0) "↓" else "↑"} ${decimal(abs(mudou))}", 12f,
                Modifier.semantics { contentDescription = "${if (mudou < 0) "Menos" else "Mais"} ${decimal(abs(mudou))} kg" },
                peso = 600, cor = if (mudou < 0) c.signalExercise else c.inkTertiary,
            )
            Texto("${decimal(p.weightKg)} kg", 14f, peso = 700)
        }
    }
}
