package app.grandfit.ui.telas

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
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
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import app.grandfit.dados.Resumo
import app.grandfit.dados.ResumoForca
import app.grandfit.dados.arredondar
import app.grandfit.dados.dataDeIso
import app.grandfit.dados.decimal
import app.grandfit.dados.inteiro
import app.grandfit.dados.musculo
import app.grandfit.dados.quantos
import app.grandfit.dados.umaCasa
import app.grandfit.estado.Aba
import app.grandfit.estado.Janela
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
import app.grandfit.ui.Pagina
import app.grandfit.ui.Pilula
import app.grandfit.ui.Ponto
import app.grandfit.ui.Quadro
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Seletor
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Suave
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.TituloDaTela
import app.grandfit.ui.contorno
import app.grandfit.ui.cores
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.toque
import app.grandfit.ui.trecho
import kotlin.math.abs
import kotlin.math.max

private enum class Visao(val nome: String) { Calorias("Calorias"), Peso("Peso"), Forca("Força"), Nutrientes("Nutrientes") }

private val PERIODOS = listOf("7d" to "7 dias", "30d" to "30 dias", "90d" to "90 dias")

@Composable
fun Progresso() {
    val loja = LocalLoja.current
    val p = loja.progresso
    val c = cores
    var visao by remember { mutableStateOf(Visao.Calorias) }
    LaunchedEffect(Unit) { loja.fazer { p.buscar() } }
    Pagina {
        Row(Modifier.padding(top = 4.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
            TituloDaTela("Progresso", Modifier.weight(1f))
            Pilula("Registrar peso", icone = Icones.plusBold, tamanhoIcone = 13, fundo = c.accent, cor = c.onAccent, lados = 16.dp) { loja.nav.abrir(Janela.Peso) }
        }
        Segmentos(PERIODOS, p.periodo, "Período de análise") { loja.fazer { p.escolherPeriodo(it) } }
        Visoes(visao) { visao = it }
        val periodo = PERIODOS.first { it.first == p.periodo }.second
        key(visao, p.periodo) {
            Entrando {
                Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
                    when (visao) {
                        Visao.Calorias -> Calorias(p.resumo, periodo)
                        Visao.Peso -> PesoNoTempo(p.resumo)
                        Visao.Forca -> Forca(p.periodo)
                        Visao.Nutrientes -> Nutrientes(p.resumo, periodo)
                    }
                }
            }
        }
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
private fun Visoes(atual: Visao, aoMudar: (Visao) -> Unit) {
    val c = cores
    val onde by animateFloatAsState(atual.ordinal.toFloat(), tween(280, easing = Suave), label = "visão")
    Row(
        Modifier.fillMaxWidth().fundo(c.bgSurface, 14).contorno(c.lineHairline, 14).height(IntrinsicSize.Min).semantics { contentDescription = "Visões de progresso" }
            .padding(5.dp).drawBehind {
                val largura = size.width / Visao.entries.size
                drawRoundRect(c.accentSoft, Offset(largura * onde, 0f), Size(largura, size.height), CornerRadius(10.dp.toPx()))
            },
    ) {
        for (v in Visao.entries) Box(
            Modifier.weight(1f).fillMaxHeight().heightIn(min = 40.dp).selectable(v == atual, null, null, role = Role.Tab) { aoMudar(v) }.padding(vertical = 6.dp),
            Alignment.Center,
        ) { Texto(v.nome, 12.5f, peso = 600, cor = if (v == atual) c.accent else c.inkSecondary, alinhar = TextAlign.Center) }
    }
}

@Composable
private fun Cartao(espaco: Int = 12, conteudo: @Composable ColumnScope.() -> Unit) =
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(espaco.dp), content = conteudo)

@Composable
private fun Cabeca(titulo: String, lado: String) = Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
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
            Texto("Registre refeições no diário para visualizar quais períodos concentram mais calorias.", 13.5f, cor = c.inkSecondary)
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

/* Peso ------------------------------------------------------------------------------------------- */

private fun diaEMes(iso: String) = "${iso.substring(8, 10)}/${iso.substring(5, 7)}"

@Composable
private fun RowScope.Marco(nome: String, valor: String, destaque: Boolean = false) = Column(
    Modifier.weight(1f).fillMaxHeight().fundo(if (destaque) cores.accentSoft else cores.bgWell, 13).padding(horizontal = 12.dp, vertical = 8.dp),
) {
    Texto(nome, 11f, cor = if (destaque) cores.accent else cores.inkSecondary)
    Texto(valor, 15.5f, peso = 700, cor = if (destaque) cores.accent else cores.inkPrimary)
}

/** Quanto do caminho até o peso desejado já foi feito. */
fun caminhoDoPeso(inicial: Double, atual: Double, alvo: Double): Float {
    val total = abs(inicial - alvo)
    return if (total < 0.1) 1f else (abs(inicial - atual) / total).toFloat().coerceIn(0f, 1f)
}

@Composable
private fun PesoNoTempo(r: Resumo) {
    val loja = LocalLoja.current
    val c = cores
    val serie = r.weightSeries
    val alvo = r.targetWeightKg
    val inicial = r.initialWeightKg ?: r.currentWeightKg
    Cartao(14) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Column(Modifier.weight(1f)) {
                Titulo("Jornada de peso", 15.5f)
                Texto(
                    if (serie.isEmpty()) "Registre seu peso para acompanhar a tendência" else "${quantos(serie.size, "pesagem", "pesagens")} no período",
                    12.5f, cor = c.inkSecondary,
                )
            }
            if (r.weeklyPaceKg != 0.0) Texto(
                "${if (r.weeklyPaceKg > 0) "+" else ""}${decimal(r.weeklyPaceKg, 2)} kg por semana", 12.5f, peso = 600,
                cor = if (r.weeklyPaceKg < 0) c.signalExercise else c.accent, alinhar = TextAlign.End,
            )
        }
        Row(Modifier.height(IntrinsicSize.Min), Arrangement.spacedBy(8.dp)) {
            Marco("Inicial", "${decimal(inicial)} kg")
            Marco("Atual", "${decimal(r.currentWeightKg)} kg", true)
            Marco("Alvo", alvo?.let { "${decimal(it)} kg" } ?: "—")
        }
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
        val pontos = remember(r) {
            when (serie.size) {
                0 -> listOf(Ponto("Início", r.currentWeightKg), Ponto("Hoje", r.currentWeightKg))
                1 -> listOf(Ponto("Início", serie[0].weightKg), Ponto("Hoje", serie[0].weightKg))
                else -> serie.map { Ponto(diaEMes(it.logDate), it.weightKg) }
            }
        }
        LinhaDoTempo(pontos, "Evolução do peso, de ${decimal(pontos.first().valor)} a ${decimal(pontos.last().valor)} kg", alvo)
        Column {
            Divisa()
            Row(Modifier.padding(top = 8.dp)) {
                Texto("IMC atual", 13f, Modifier.weight(1f), cor = c.inkSecondary)
                Texto("${decimal(r.bmi)} · ${r.bmiLabel}", 13f, peso = 600, alinhar = TextAlign.End)
            }
        }
    }
    Cartao(10) {
        Titulo("Histórico de pesagens", 15.5f)
        if (serie.isEmpty()) {
            Texto("Registre sua primeira pesagem para acompanhar a média móvel de 7 dias e a distância até a meta.", 13.5f, cor = c.inkSecondary)
            Pilula("Registrar primeira pesagem", icone = Icones.plusBold, tamanhoIcone = 13, fundo = c.accentSoft, cor = c.accent, lados = 16.dp) { loja.nav.abrir(Janela.Peso) }
        }
        val recentes = serie.asReversed()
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
                    if (alerta) c.signalOver else if (n.avgValue == 0.0) c.inkTertiary else c.signalExercise,
                )
                Barra((n.pct / 100).toFloat(), if (alerta) c.signalOver else if (n.avgValue == 0.0) Color.Transparent else c.accent, altura = 4.dp)
            }
        }
    }
}

@Composable
private fun LinhaDaTabela(nome: String, media: String, meta: String, atingido: String, tamanho: Float, peso: Int, cor: Color, corMeta: Color, corFim: Color) =
    Row(horizontalArrangement = Arrangement.spacedBy(4.dp), verticalAlignment = Alignment.CenterVertically) {
        Texto(nome, tamanho, Modifier.weight(1.35f), peso = 600, cor = cor)
        Texto(media, tamanho, Modifier.weight(0.85f), peso, cor, alinhar = TextAlign.End)
        Texto(meta, tamanho, Modifier.weight(0.9f), peso, corMeta, alinhar = TextAlign.End)
        Texto(atingido, tamanho, Modifier.weight(0.72f), 600, corFim, alinhar = TextAlign.End)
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
                "Conclua um treino na aba Treino para acompanhar evolução de carga (1RM), volume semanal por músculo e recordes pessoais.",
                13f, cor = c.inkSecondary, alinhar = TextAlign.Center,
            )
            Pilula("Ir para Treino", icone = Icones.barbellDuotone, tamanhoIcone = 17, fundo = c.accentSoft, cor = c.accent, tamanho = 14f, lados = 20.dp) { loja.nav.irPara(Aba.Treino) }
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
                Texto("${decimal(m.weeklySets)} séries por semana", 13f, peso = 600, cor = if (ideal) c.signalExercise else c.inkPrimary)
            }
            Barra((m.weeklySets / maior).toFloat(), if (ideal) c.signalExercise else c.accent, altura = 8.dp)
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
