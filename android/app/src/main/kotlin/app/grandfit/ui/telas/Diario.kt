package app.grandfit.ui.telas

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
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
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import app.grandfit.dados.Diario
import app.grandfit.dados.LETRAS
import app.grandfit.dados.MESES_INTEIROS
import app.grandfit.dados.Refeicao
import app.grandfit.dados.arredondar
import app.grandfit.dados.casasDoMes
import app.grandfit.dados.inteiro
import app.grandfit.dados.movido
import app.grandfit.dados.quantos
import app.grandfit.dados.tituloDoDia
import app.grandfit.estado.Janela
import app.grandfit.ui.Anel
import app.grandfit.ui.Barra
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.CURTA
import app.grandfit.ui.DesenhoRefeicao
import app.grandfit.ui.Detalhes
import app.grandfit.ui.Divisa
import app.grandfit.ui.Entrando
import app.grandfit.ui.Icone
import app.grandfit.ui.IconeQueTroca
import app.grandfit.ui.Icones
import app.grandfit.ui.JUSTA
import app.grandfit.ui.ListaOrdenavel
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.Pagina
import app.grandfit.ui.Pilula
import app.grandfit.ui.Quadro
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.contorno
import app.grandfit.ui.cores
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.toque
import app.grandfit.ui.trecho
import kotlinx.coroutines.delay
import java.time.LocalDate
import java.time.YearMonth
import kotlin.math.abs
import kotlin.math.min

@Composable
fun Diario() {
    val loja = LocalLoja.current
    val d = loja.diario.hoje
    var calendario by remember { mutableStateOf(false) }
    Pagina(espaco = 14.dp) {
        Cabecalho(loja.diario.dia, d.streakDays, calendario) { calendario = !calendario }
        if (calendario) Entrando { Mes(loja.diario.dia) { calendario = false; loja.fazer { loja.diario.escolher(it) } } } else Entrando { Semana(d) }
        Resumo(d)
        Refeicoes(d.refeicoes)
        AguaEExercicio(d)
    }
}

@Composable
private fun Cabecalho(dia: LocalDate, sequencia: Int, calendario: Boolean, aoAbrirCalendario: () -> Unit) {
    val loja = LocalLoja.current
    val c = cores
    val t = tituloDoDia(dia)
    Row(Modifier.padding(top = 4.dp), Arrangement.spacedBy(8.dp)) {
        Column(Modifier.weight(1f)) {
            Titulo(t.titulo, 28f, peso = 700, altura = CURTA, espaco = -0.03f)
            Row(Modifier.padding(top = 2.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                Texto(t.detalhe, 13f, peso = 500, cor = c.inkSecondary)
                Row(
                    Modifier.semantics(true) { contentDescription = "Sequência de ${quantos(sequencia, "dia", "dias")}" },
                    Arrangement.spacedBy(4.dp), Alignment.CenterVertically,
                ) {
                    Simbolo(Icones.fireDuotone, 14, c.signalFire)
                    Texto(quantos(sequencia, "dia", "dias"), 12.5f, peso = 600, cor = c.signalFire)
                }
            }
        }
        BotaoIcone(
            Icones.calendarDotsDuotone, if (calendario) "Recolher calendário mensal" else "Abrir calendário mensal",
            tamanho = 20, cor = if (calendario) c.accent else c.inkPrimary, fundo = if (calendario) c.accentSoft else c.bgSurface,
            borda = if (calendario) Color.Transparent else c.lineHairline, aoTocar = aoAbrirCalendario,
        )
        BotaoIcone(Icones.magnifyingGlassDuotone, "Buscar alimentos", tamanho = 20, cor = c.inkPrimary, fundo = c.bgSurface, borda = c.lineHairline) {
            loja.diario.abrirBuscaDaHora()
        }
    }
}

@Composable
private fun Mes(dia: LocalDate, aoEscolher: (LocalDate) -> Unit) {
    val loja = LocalLoja.current
    val c = cores
    var mes by remember { mutableStateOf(YearMonth.from(dia)) }
    LaunchedEffect(mes) { loja.diario.buscarMes(mes.year, mes.monthValue) }
    Column(Modifier.fillMaxWidth().grupo().padding(14.dp), Arrangement.spacedBy(10.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            BotaoIcone(Icones.arrowLeftBold, "Mês anterior", lado = 40, tamanho = 14, cor = c.inkPrimary, fundo = c.bgWell) { mes = mes.minusMonths(1) }
            Texto("${MESES_INTEIROS[mes.monthValue - 1]} ${mes.year}", 14.5f, Modifier.weight(1f), peso = 600, alinhar = TextAlign.Center)
            BotaoIcone(Icones.caretRightBold, "Próximo mês", lado = 40, tamanho = 14, cor = c.inkPrimary, fundo = c.bgWell) { mes = mes.plusMonths(1) }
        }
        key(mes) {
            Entrando {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Row { for (l in LETRAS) Texto(l, 11f, Modifier.weight(1f).padding(vertical = 4.dp), peso = 600, cor = c.inkTertiary, alinhar = TextAlign.Center) }
                    for (semana in casasDoMes(mes.year, mes.monthValue).chunked(7)) Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                        for (casa in semana) if (casa == null) Spacer(Modifier.weight(1f).height(38.dp)) else CasaDoMes(casa, casa == dia, casa.toString() in loja.diario.diasDoMes) { aoEscolher(casa) }
                        repeat(7 - semana.size) { Spacer(Modifier.weight(1f)) }
                    }
                }
            }
        }
    }
}

@Composable
private fun RowScope.CasaDoMes(dia: LocalDate, escolhido: Boolean, comRegistro: Boolean, aoTocar: () -> Unit) {
    val c = cores
    Column(
        Modifier.weight(1f).semantics { selected = escolhido }.toque(aoTocar = aoTocar)
            .fundo(if (escolhido) c.accent else Color.Transparent, 11).height(38.dp),
        Arrangement.Center, Alignment.CenterHorizontally,
    ) {
        Texto("${dia.dayOfMonth}", 13f, peso = if (escolhido) 700 else 500, cor = if (escolhido) c.onAccent else c.inkPrimary)
        Box(Modifier.padding(top = 2.dp).size(4.dp).background(if (!comRegistro) Color.Transparent else if (escolhido) c.onAccent else c.accent, CircleShape))
    }
}

@Composable
private fun Semana(d: Diario) {
    val loja = LocalLoja.current
    val c = cores
    val hoje = loja.diario.dia.toString()
    Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(6.dp)) {
        for (dia in d.weekDays) {
            val ativo = dia.date == hoje
            val cor = if (ativo) c.onAccent else c.inkPrimary
            Column(
                Modifier.weight(1f).semantics { selected = ativo }.toque("Dia ${dia.dayNum}") { loja.fazer { loja.diario.escolher(LocalDate.parse(dia.date)) } }
                    .fundo(if (ativo) c.accent else c.bgSurface, 14).contorno(if (ativo) Color.Transparent else c.lineHairline, 14)
                    .heightIn(min = 50.dp).padding(vertical = 6.dp),
                Arrangement.spacedBy(2.dp, Alignment.CenterVertically), Alignment.CenterHorizontally,
            ) {
                Texto(dia.dayLabel, 10.5f, Modifier.alpha(if (ativo) 0.86f else 0.62f), peso = 600, cor = cor, altura = JUSTA)
                Texto("${dia.dayNum}", 14f, peso = 700, cor = cor, altura = JUSTA)
                Box(Modifier.size(6.dp).background(if (!dia.hasLogs) Color.Transparent else if (ativo) c.onAccent else c.accent, CircleShape))
            }
        }
    }
}

@Composable
private fun Resumo(d: Diario) {
    val c = cores
    var detalhes by remember { mutableStateOf(false) }
    val acima = d.remainingKcal < 0
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(14.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(16.dp), verticalAlignment = Alignment.CenterVertically) {
            val parte = if (d.effectiveKcalTarget > 0) (d.consumedKcal / d.effectiveKcalTarget).toFloat() else 0f
            Anel(parte, if (acima) c.signalOver else c.accent, 112.dp, 9.dp) {
                Column(Modifier.padding(horizontal = 8.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    Texto(inteiro(abs(d.remainingKcal)), 27f, peso = 700, cor = if (acima) c.signalOver else c.inkPrimary, altura = JUSTA, espaco = -0.04f)
                    Texto(if (acima) "acima" else "restantes", 11f, Modifier.padding(top = 4.dp), peso = 500, cor = c.inkSecondary)
                }
            }
            Column(Modifier.weight(1f), Arrangement.spacedBy(8.dp)) {
                LinhaDeCalorias("Meta", d.effectiveKcalTarget.toDouble(), c.inkPrimary)
                LinhaDeCalorias("Consumido", d.consumedKcal, c.accent)
                LinhaDeCalorias("Exercício", d.exerciseKcal.toDouble(), c.signalExercise)
            }
        }
        Column {
            Divisa()
            Row(Modifier.padding(top = 10.dp), Arrangement.spacedBy(10.dp)) {
                Medidor("Proteína", d.proteinG, d.proteinTargetG, c.macroProtein)
                Medidor("Carbo", d.carbsG, d.carbsTargetG, c.macroCarb)
                Medidor("Gordura", d.fatG, d.fatTargetG, c.macroFat)
            }
        }
        d.insight?.let {
            Row(Modifier.fillMaxWidth().fundo(c.bgWell, 13).padding(horizontal = 12.dp, vertical = 8.dp), Arrangement.spacedBy(8.dp)) {
                Simbolo(Icones.sparkleDuotone, 15, c.accent, Modifier.padding(top = 2.dp))
                Texto(it, 12.5f, cor = c.inkSecondary, altura = MEDIA)
            }
        }
        Column {
            Divisa()
            Detalhes(
                detalhes, { detalhes = it },
                resumo = {
                    Texto(
                        buildAnnotatedString {
                            append("Fibras ")
                            withStyle(trecho(c.inkPrimary, 700)) { append("${arredondar(d.fiberG)}/28 g") }
                            append(" · Sódio ")
                            withStyle(trecho(c.inkPrimary, 700)) { append("${inteiro(d.sodiumMg)}/2.300 mg") }
                        },
                        12.5f, cor = c.inkSecondary,
                    )
                },
            ) {
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Medidor("Fibras", d.fiberG, 28.0, c.signalExercise, fundo = c.bgSurface)
                    Medidor("Sódio", d.sodiumMg, 2300.0, if (d.sodiumMg > 2300) c.signalOver else c.accent, "mg", c.bgSurface)
                }
            }
        }
    }
}

@Composable
private fun LinhaDeCalorias(nome: String, valor: Double, cor: Color) {
    val c = cores
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Texto(nome, 13f, Modifier.weight(1f).alignByBaseline(), cor = c.inkSecondary)
        Texto(
            buildAnnotatedString {
                append(inteiro(valor))
                withStyle(trecho(c.inkTertiary, 400, 11f)) { append(" kcal") }
            },
            14.5f, Modifier.alignByBaseline(), peso = 600, cor = cor,
        )
    }
}

@Composable
private fun RowScope.Medidor(nome: String, valor: Double, meta: Double, cor: Color, unidade: String = "g", fundo: Color = cores.bgWell) {
    val c = cores
    val parte = if (meta > 0) min(1.0, valor / meta) else 0.0
    Column(Modifier.weight(1f), Arrangement.spacedBy(4.dp)) {
        Row {
            Texto(nome, 11.5f, Modifier.weight(1f), peso = 500, cor = c.inkSecondary)
            Texto("${arredondar(parte * 100)}%", 11.5f, peso = 600, cor = c.inkTertiary)
        }
        Barra(parte.toFloat(), cor, fundo = fundo)
        Texto(
            buildAnnotatedString {
                withStyle(trecho(c.inkPrimary, 600)) { append(inteiro(valor)) }
                append("/${inteiro(meta)} $unidade")
            },
            11.5f, cor = c.inkSecondary,
        )
    }
}

@Composable
private fun Refeicoes(refeicoes: List<Refeicao>) {
    val loja = LocalLoja.current
    val c = cores
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Row(Modifier.padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) {
            Titulo("Refeições", 16.5f, Modifier.weight(1f), espaco = -0.015f)
            Pilula("Organizar", icone = Icones.listBulletsDuotone, tamanhoIcone = 15, cor = c.inkSecondary, tamanho = 13f, lados = 10.dp) {
                loja.nav.abrir(Janela.OrganizarRefeicoes)
            }
            Pilula("Nova", icone = Icones.plusBold, tamanhoIcone = 12, cor = c.accent, tamanho = 13f, lados = 10.dp) { loja.nav.abrir(Janela.NovaRefeicao) }
        }
        ListaOrdenavel(
            refeicoes, { it.id }, { de, para -> loja.fazer { loja.diario.ordenarRefeicoes(refeicoes.map { it.id }.movido(de, para)) } },
            Modifier.fillMaxWidth().grupo(),
        ) { i, r ->
            Column {
                LinhaDaRefeicao(r)
                if (i < refeicoes.lastIndex) Divisa()
            }
        }
    }
}

@Composable
private fun LinhaDaRefeicao(r: Refeicao) {
    val loja = LocalLoja.current
    val c = cores
    val vazia = r.entries.isEmpty()
    Row(
        Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = if (vazia) 10.dp else 14.dp),
        Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
    ) {
        Row(
            Modifier.weight(1f)
                .toque(if (vazia) "Abrir ${r.name}, sem registros" else "Abrir ${r.name}, ${inteiro(r.totalKcal)} calorias") { loja.diario.abrirRefeicao(r.id) }
                .heightIn(min = 44.dp),
            Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
        ) {
            Box(Modifier.size(40.dp).fundo(c.bgWell, 13).contorno(c.lineHairline.copy(alpha = 0.75f), 13), Alignment.Center) { DesenhoRefeicao(r.slug, 30) }
            Column(Modifier.weight(1f)) {
                Texto(r.name, 15.5f, peso = 600, altura = MEDIA)
                if (!vazia) {
                    val nomes = r.entries.take(3).joinToString(", ") { it.foodName }
                    Texto(
                        if (r.entries.size > 3) "$nomes e mais ${r.entries.size - 3}" else nomes,
                        13f, Modifier.padding(top = 2.dp), cor = c.inkSecondary, altura = MEDIA,
                    )
                }
            }
            if (!vazia) {
                Column(Modifier.padding(end = 4.dp), horizontalAlignment = Alignment.End) {
                    Texto(inteiro(r.totalKcal), 15.5f, peso = 600)
                    Texto("kcal", 11f, cor = c.inkTertiary)
                }
            }
        }
        BotaoIcone(Icones.plusBold, "Adicionar alimento em ${r.name}", tamanho = 16, cor = c.accent, fundo = c.accentSoft) { loja.diario.abrirBusca(r.id) }
    }
}

@Composable
private fun AguaEExercicio(d: Diario) {
    val loja = LocalLoja.current
    val c = cores
    var bebeu by remember { mutableStateOf(0) }
    LaunchedEffect(bebeu) {
        if (bebeu > 0) {
            delay(650)
            bebeu = 0
        }
    }
    Row(Modifier.fillMaxWidth().height(IntrinsicSize.Min), Arrangement.spacedBy(12.dp)) {
        Rapido(
            Icones.dropDuotone, c.signalWater, c.signalWaterSoft, "Água", "${inteiro(d.waterMl)} / ${inteiro(d.waterTargetMl)} ml",
            "Abrir detalhes de hidratação", { loja.nav.abrir(Janela.Agua) },
            "250 ml", if (bebeu > 0) Icones.checkBold else Icones.plusBold, bebeu > 0,
        ) {
            bebeu += 1
            loja.fazer { loja.diario.beber(250) }
        }
        Rapido(
            Icones.personSimpleRunDuotone, c.signalExercise, c.signalExerciseSoft, "Exercício",
            when (d.exercises.size) {
                0 -> "Nenhum hoje"
                1 -> "${d.exercises[0].activityName} · ${inteiro(d.exerciseKcal)} kcal"
                else -> "${inteiro(d.exerciseKcal)} kcal (${d.exercises.size})"
            },
            "Abrir registros de exercício", { loja.nav.abrir(Janela.Atividade) },
            "Treino", Icones.plusBold, false,
        ) { loja.nav.abrir(Janela.Atividade) }
    }
}

@Composable
private fun RowScope.Rapido(
    icone: Icone, cor: Color, suave: Color, nome: String, valor: String, rotulo: String, aoAbrir: () -> Unit,
    botao: String, iconeBotao: Icone, realce: Boolean, aoTocar: () -> Unit,
) {
    val c = cores
    Column(Modifier.weight(1f).fillMaxHeight().grupo().padding(12.dp), Arrangement.spacedBy(12.dp)) {
        Row(Modifier.fillMaxWidth().toque(rotulo, aoTocar = aoAbrir), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
            Quadro(icone, suave, cor)
            Column(Modifier.weight(1f)) {
                Texto(nome, 14.5f, peso = 600, altura = CURTA)
                Texto(valor, 12f, Modifier.padding(top = 2.dp), cor = c.inkSecondary)
            }
        }
        Spacer(Modifier.weight(1f))
        Row(
            Modifier.fillMaxWidth().toque("$botao em $nome", aoTocar = aoTocar).fundo(suave, 13)
                .contorno(if (realce) cor else Color.Transparent, 13, 1.5.dp).heightIn(min = 44.dp),
            Arrangement.spacedBy(6.dp, Alignment.CenterHorizontally), Alignment.CenterVertically,
        ) {
            IconeQueTroca(iconeBotao, 13, cor)
            Texto(botao, 13.5f, peso = 600, cor = cor)
        }
    }
}
