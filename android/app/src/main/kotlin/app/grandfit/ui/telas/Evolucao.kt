package app.grandfit.ui.telas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.key
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import app.grandfit.dados.Resumo
import app.grandfit.dados.ResumoForca
import app.grandfit.dados.arredondar
import app.grandfit.dados.dataDeIso
import app.grandfit.dados.decimal
import app.grandfit.dados.inteiro
import app.grandfit.dados.musculo
import app.grandfit.dados.quantos
import app.grandfit.ui.Barra
import app.grandfit.ui.BarrasDeCalorias
import app.grandfit.ui.Cores
import app.grandfit.ui.Divisa
import app.grandfit.ui.Entrando
import app.grandfit.ui.Icones
import app.grandfit.ui.LadoALado
import app.grandfit.ui.LinhaDoTempo
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.Ponto
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Seletor
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.cores
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.letraLimitada
import kotlin.math.max

private val PERIODOS = listOf("7d" to "7 dias", "30d" to "30 dias", "90d" to "90 dias")

/** O mesmo período vale para a evolução da Dieta, do Treino e do Corpo. */
@Composable
internal fun Periodo() {
    val loja = LocalLoja.current
    Segmentos(PERIODOS, loja.progresso.periodo, "Período de análise", discreto = true) { loja.fazer { loja.progresso.escolherPeriodo(it) } }
}

/** Calorias e nutrientes do período. */
@Composable
internal fun EvolucaoDaDieta() {
    val loja = LocalLoja.current
    val p = loja.progresso
    LaunchedEffect(Unit) { loja.fazer { p.buscar() } }
    Periodo()
    val periodo = PERIODOS.first { it.first == p.periodo }.second
    key(p.periodo) {
        Entrando {
            Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
                Calorias(p.resumo, periodo)
                Nutrientes(p.resumo, periodo)
            }
        }
    }
}

/** Força e volume do período. */
@Composable
internal fun EvolucaoDoTreino() {
    val periodo = LocalLoja.current.progresso.periodo
    Periodo()
    key(periodo) { Entrando { Column(verticalArrangement = Arrangement.spacedBy(16.dp)) { Forca(periodo) } } }
}

internal fun diaEMes(iso: String) = "${iso.substring(8, 10)}/${iso.substring(5, 7)}"

@Composable
internal fun Cartao(espaco: Int = 12, conteudo: @Composable ColumnScope.() -> Unit) =
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(espaco.dp), content = conteudo)

@Composable
internal fun Cabeca(titulo: String, lado: String) = Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
    Titulo(titulo, 15.5f, Modifier.weight(1f).alignByBaseline())
    Texto(lado, 12f, Modifier.alignByBaseline(), cor = cores.inkSecondary)
}

@Composable
private fun Bolinha(cor: Color, modifier: Modifier = Modifier) = Spacer(modifier.size(10.dp).fundo(cor, CircleShape))

/* Calorias --------------------------------------------------------------------------------------- */

private fun corDaRefeicao(tipo: String, c: Cores): Color = when (tipo) {
    "breakfast" -> c.mealBreakfast
    "lunch" -> c.accent
    "snacks" -> c.mealSnacks
    "dinner" -> c.mealDinner
    else -> c.inkSecondary
}

@Composable
private fun Calorias(r: Resumo, periodo: String) {
    val c = cores
    Cartao {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Column(Modifier.weight(1f)) {
                Titulo("Aderência calórica", 15.5f)
                Texto("${r.daysOnTarget} de ${max(r.totalDaysTracked, 7)} dias na meta", 12.5f, cor = c.inkSecondary)
            }
            Column(horizontalAlignment = Alignment.End) {
                Texto(inteiro(r.avgKcal), 19f, peso = 700)
                Texto("kcal/dia (média)", 11.5f, cor = c.inkSecondary)
            }
        }
        BarrasDeCalorias(r.calorieSeries, r.dailyKcalTarget)
    }
    Cartao {
        Cabeca("Onde estão suas calorias", periodo)
        if (r.mealBreakdown.isEmpty()) {
            Texto("Registre refeições para ver quais delas concentram mais calorias.", 13.5f, cor = c.inkSecondary)
        } else {
            Row(Modifier.fillMaxWidth().fundo(c.bgWell, CircleShape).height(10.dp), Arrangement.spacedBy(2.dp)) {
                for (m in r.mealBreakdown) Spacer(Modifier.weight(max(3f, m.pct.toFloat())).fillMaxHeight().fundo(corDaRefeicao(m.slug, c), 0))
            }
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                for (par in r.mealBreakdown.chunked(2)) Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                    for (m in par) Row(Modifier.weight(1f), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                        Bolinha(corDaRefeicao(m.slug, c))
                        LadoALado(Modifier.weight(1f), 8.dp, 0.dp) {
                            Texto(m.name, 13f, cor = c.inkSecondary)
                            Texto("${arredondar(m.pct)}%", 13f, peso = 600)
                        }
                    }
                    if (par.size == 1) Spacer(Modifier.weight(1f))
                }
            }
        }
    }
    Cartao {
        Cabeca("Alimentos que mais pesaram", periodo)
        if (r.topFoods.isEmpty()) {
            Texto("Seus alimentos mais calóricos do período aparecerão ranqueados aqui automaticamente.", 13.5f, cor = c.inkSecondary)
        }
        val maior = max(1.0, r.topFoods.maxOfOrNull { it.totalKcal } ?: 1.0)
        r.topFoods.forEachIndexed { i, a ->
            if (i > 0) Divisa()
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Box(Modifier.padding(top = 2.dp).size(24.dp).fundo(if (i == 0) c.accentSoft else c.bgWell, 8), Alignment.Center) {
                    Texto("${i + 1}", 12f, peso = 700, cor = if (i == 0) c.accent else c.inkSecondary)
                }
                Column(Modifier.weight(1f), Arrangement.spacedBy(4.dp)) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Texto(a.name, 14.5f, Modifier.weight(1f).alignByBaseline(), peso = 600)
                        Texto("${inteiro(a.totalKcal)} kcal", 14f, Modifier.alignByBaseline(), peso = 700)
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Texto("${quantos(a.count, "registro", "registros")} · ${inteiro(a.avgKcal)} kcal por vez", 12f, Modifier.weight(1f), cor = c.inkSecondary)
                        Texto("${arredondar(a.sharePct)}%", 12f, peso = 600, cor = c.inkSecondary)
                    }
                    Barra(max(0.08f, (a.totalKcal / maior).toFloat()), c.accent.copy(alpha = if (i == 0) 1f else if (i == 1) 0.78f else 0.55f), altura = 4.dp)
                }
            }
        }
    }
}

/* Nutrientes ------------------------------------------------------------------------------------- */

@Composable
private fun Nutrientes(r: Resumo, periodo: String) {
    val c = cores
    val m = r.macros
    val macros = listOf(
        Triple("Proteína", c.macroProtein, m.proteinPct to m.avgProteinG),
        Triple("Carbo", c.macroCarb, m.carbsPct to m.avgCarbsG),
        Triple("Gordura", c.macroFat, m.fatPct to m.avgFatG),
    )
    Cartao {
        Cabeca("Distribuição de macros", "Média ($periodo)")
        Row(Modifier.fillMaxWidth().fundo(c.bgWell, CircleShape).height(14.dp)) {
            for ((_, cor, v) in macros) if (v.first > 0) Spacer(Modifier.weight(v.first.toFloat()).fillMaxHeight().fundo(cor, 0))
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            for ((nome, cor, v) in macros) Row(Modifier.weight(1f), Arrangement.spacedBy(8.dp)) {
                Bolinha(cor, Modifier.padding(top = 4.dp))
                Column {
                    Texto(nome, 12f, cor = c.inkSecondary)
                    Texto("${arredondar(v.first)}%", 14.5f, peso = 700)
                    Texto("${arredondar(v.second)} g", 11.5f, cor = c.inkTertiary)
                }
            }
        }
    }
    Cartao(10) {
        Cabeca("Realizado e meta", "Média diária")
        LinhaDaTabela("Nutriente", "Média", "Meta", "Atingido", 11.5f, 600, c.inkTertiary, c.inkTertiary, c.inkTertiary)
        for (n in r.nutrients) {
            Divisa()
            val alerta = if (n.key == "sodium") n.pct > 100 else n.pct < 75 && n.avgValue > 0
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                LinhaDaTabela(
                    n.label, "${inteiro(n.avgValue)} ${n.unit}", "${inteiro(n.targetValue)} ${n.unit}", "${arredondar(n.pct)}%", 13.5f, 400, c.inkPrimary, c.inkSecondary,
                    if (alerta) c.signalOver else if (n.avgValue == 0.0) c.inkTertiary else c.signalSuccess,
                )
                Barra((n.pct / 100).toFloat(), if (alerta) c.signalOver else if (n.avgValue == 0.0) Color.Transparent else c.accent, altura = 4.dp)
            }
        }
    }
}

@Composable
private fun LinhaDaTabela(nome: String, media: String, meta: String, atingido: String, tamanho: Float, peso: Int, cor: Color, corMeta: Color, corFim: Color) =
    Row(horizontalArrangement = Arrangement.spacedBy(4.dp), verticalAlignment = Alignment.CenterVertically) {
        val letra = letraLimitada(tamanho) // colunas de largura fixa: nenhuma palavra se parte com a letra grande
        Texto(nome, letra, Modifier.weight(1.35f), peso = 600, cor = cor)
        Texto(media, letra, Modifier.weight(0.85f), peso, cor, alinhar = TextAlign.End)
        Texto(meta, letra, Modifier.weight(0.9f), peso, corMeta, alinhar = TextAlign.End)
        Texto(atingido, letra, Modifier.weight(0.72f), 600, corFim, alinhar = TextAlign.End)
    }

/* Força ------------------------------------------------------------------------------------------ */

@Composable
private fun Forca(periodo: String) {
    val loja = LocalLoja.current
    val treino = loja.treino
    LaunchedEffect(periodo, treino.treinos) { loja.fazer { treino.buscarForca(periodo) } }
    val f = treino.forca ?: return
    val c = cores
    if (f.totalSessions == 0) {
        Column(Modifier.fillMaxWidth().grupo().padding(24.dp), Arrangement.spacedBy(12.dp), Alignment.CenterHorizontally) {
            Texto("Nenhum treino de força registrado neste período", 15.5f, peso = 600, alinhar = TextAlign.Center)
            Texto(
                "Conclua um treino para acompanhar evolução de carga (1RM), volume semanal por músculo e recordes pessoais.",
                13f, cor = c.inkSecondary, alinhar = TextAlign.Center,
            )
        }
        return
    }
    Row(Modifier.height(IntrinsicSize.Min), Arrangement.spacedBy(10.dp)) {
        NumeroDeForca("Sessões", "${f.totalSessions}", c.inkPrimary)
        NumeroDeForca("Volume total", "${inteiro(f.totalVolumeKg)} kg", c.accent)
        NumeroDeForca("Recordes", "${f.totalPrs}", c.mealBreakfast)
    }
    if (f.trackedExercises.isNotEmpty()) Evolucao(f, periodo)
    if (f.muscleVolume.isNotEmpty()) Volume(f)
    if (f.recentPrs.isNotEmpty()) RecordesRecentes(f)
}

@Composable
private fun RowScope.NumeroDeForca(nome: String, valor: String, cor: Color) = Column(
    Modifier.weight(1f).fillMaxHeight().grupo().padding(horizontal = 8.dp, vertical = 12.dp), horizontalAlignment = Alignment.CenterHorizontally,
) {
    Texto(nome, 11.5f, cor = cores.inkSecondary, alinhar = TextAlign.Center)
    Texto(valor, 18f, Modifier.padding(top = 2.dp), peso = 700, cor = cor, alinhar = TextAlign.Center, altura = MEDIA)
}

@Composable
private fun Evolucao(f: ResumoForca, periodo: String) {
    val loja = LocalLoja.current
    Cartao {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Titulo("Evolução de força (1RM)", 15.5f)
                Texto("Estimativa Epley das séries válidas", 12f, cor = cores.inkSecondary)
            }
            f.progression.lastOrNull()?.let { Texto("${decimal(it.est1rmKg)} kg", 17f, peso = 700, cor = cores.accent) }
        }
        Seletor(
            f.trackedExercises.map { it.exerciseId to "${it.namePt} (${quantos(it.sessionsCount, "treino", "treinos")})" }, f.selectedExerciseId.orEmpty(),
            "Escolher exercício para gráfico de força",
        ) { loja.fazer { loja.treino.buscarForca(periodo, it) } }
        val pontos = remember(f) {
            val p = f.progression.map { Ponto(diaEMes(it.date), it.est1rmKg) }
            if (p.size == 1) p + Ponto("Atual", p[0].valor) else p
        }
        if (pontos.isNotEmpty()) {
            LinhaDoTempo(pontos, "Evolução do 1RM estimado, de ${decimal(pontos.first().valor)} a ${decimal(pontos.last().valor)} kg", folga = 2.0, comPontos = true)
        }
    }
}

@Composable
private fun Volume(f: ResumoForca) = Cartao {
    val c = cores
    Column {
        Titulo("Volume semanal por músculo", 15.5f)
        Texto("Média de séries válidas por semana (referência para hipertrofia: 10 a 20)", 12f, cor = c.inkSecondary)
    }
    val maior = max(20.0, f.muscleVolume.maxOf { it.weeklySets })
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        for (m in f.muscleVolume) Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
            val ideal = m.weeklySets in 10.0..20.0
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Texto(musculo(m.muscleGroup), 13f, Modifier.weight(1f), peso = 500)
                Texto("${decimal(m.weeklySets)} séries por semana", 13f, peso = 600, cor = if (ideal) c.signalSuccess else c.inkPrimary)
            }
            Barra((m.weeklySets / maior).toFloat(), if (ideal) c.signalSuccess else c.inkTertiary, altura = 8.dp)
        }
    }
}

@Composable
private fun RecordesRecentes(f: ResumoForca) = Cartao(10) {
    val c = cores
    Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
        Simbolo(Icones.trophyDuotone, 18, c.mealBreakfast)
        Titulo("Recordes pessoais recentes", 15.5f)
    }
    f.recentPrs.forEachIndexed { i, r ->
        if (i > 0) Divisa()
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Texto(r.exerciseNamePt, 13.5f, peso = 600)
                Texto(dataDeIso(r.date), 11.5f, cor = c.inkSecondary)
            }
            Column(horizontalAlignment = Alignment.End) {
                Texto("${decimal(r.weightKg)} kg · ${r.reps} reps", 13.5f, peso = 700, cor = c.accent)
                Texto("1RM ${decimal(r.est1rmKg)} kg", 11.5f, cor = c.inkSecondary)
            }
        }
    }
}
