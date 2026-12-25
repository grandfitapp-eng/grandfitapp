package app.grandfit.ui.telas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import app.grandfit.dados.DIAS
import app.grandfit.dados.Ficha
import app.grandfit.dados.Treino
import app.grandfit.dados.TreinoAoVivo
import app.grandfit.dados.arredondar
import app.grandfit.dados.dataDeIso
import app.grandfit.dados.inteiro
import app.grandfit.dados.quantos
import app.grandfit.dados.relogio
import app.grandfit.dados.series
import app.grandfit.estado.EstadoGerador
import app.grandfit.estado.Janela
import app.grandfit.estado.RascunhoFicha
import app.grandfit.estado.Tela
import app.grandfit.ui.Botao
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.CURTA
import app.grandfit.ui.Divisa
import app.grandfit.ui.Icone
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.Pagina
import app.grandfit.ui.Pilula
import app.grandfit.ui.Quadro
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.TituloDaTela
import app.grandfit.ui.TituloDoGrupo
import app.grandfit.ui.contorno
import app.grandfit.ui.cores
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.toque
import kotlinx.coroutines.delay
import java.time.DayOfWeek
import java.time.Instant
import java.time.LocalDate
import java.time.temporal.TemporalAdjusters
import kotlin.math.max

private fun diasDaFicha(dias: List<Int>): String =
    if (dias.isEmpty()) "Sem dias fixos" else dias.mapNotNull(DIAS::getOrNull).joinToString(" · ")

fun minutosDe(segundos: Int): String = "${max(1, arredondar(segundos / 60.0))} min"

/** Segundos desde o começo do treino, atualizados a cada segundo. */
@Composable
fun tempoDeTreino(t: TreinoAoVivo): Int {
    val inicio = remember(t.id) { Instant.parse(t.startedAt).toEpochMilli() }
    fun agora() = max(0, ((System.currentTimeMillis() - inicio) / 1000).toInt())
    var s by remember(t.id) { mutableIntStateOf(agora()) }
    LaunchedEffect(t.id) {
        while (true) {
            s = agora()
            delay(1000 - (System.currentTimeMillis() - inicio).mod(1000L))
        }
    }
    return s
}

@Composable
fun AbaTreino() {
    val loja = LocalLoja.current
    val treino = loja.treino
    val c = cores
    var evolucao by remember { mutableStateOf(false) }
    Pagina {
        Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Row(Modifier.padding(top = 4.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                TituloDaTela("Treino", Modifier.weight(1f))
                Pilula(
                    "Exercícios", Modifier.contorno(c.lineHairline, 22), Icones.listBulletsDuotone, 17, c.bgSurface, lados = 14.dp,
                ) { treino.abrirBiblioteca(app.grandfit.estado.Escolher.SoVer) }
                BotaoIcone(Icones.slidersHorizontalDuotone, "Equipamentos e treino", tamanho = 19, cor = c.inkPrimary, fundo = c.bgSurface, borda = c.lineHairline) {
                    loja.nav.abrir(Janela.PreferenciasTreino)
                }
            }
            val meta = if (loja.temConta) loja.perfil.trainingDaysPerWeek ?: 0 else 0
            if (meta > 0) {
                val segunda = LocalDate.now().with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY)).toString()
                val feitos = treino.treinos.filter { it.logDate >= segunda }.distinctBy { it.logDate }.size
                Texto("$feitos de $meta ${if (meta == 1) "dia" else "dias"} de treino nesta semana", 13.5f, peso = 500, cor = c.inkSecondary)
            }
        }
        Segmentos(listOf(false to "Hoje", true to "Evolução"), evolucao, "O que ver no Treino") { evolucao = it }
        if (evolucao) {
            EvolucaoDoTreino()
        } else {
            val aoVivo = treino.aoVivo
            val hoje = treino.fichaDeHoje
            when {
                aoVivo != null -> EmAndamento(aoVivo)
                hoje != null -> TreinoDeHoje(hoje)
                else -> PrimeiraVez()
            }
            if (treino.fichas.isNotEmpty()) MinhasFichas(treino.fichas)
            if (loja.temConta) OutraAtividade() // soma no dia da Dieta, que só existe com conta
            FichasProntas()
            if (treino.treinos.isNotEmpty()) Recentes(treino.treinos.take(6))
        }
    }
}

@Composable
private fun EmAndamento(t: TreinoAoVivo) {
    val loja = LocalLoja.current
    val c = cores
    Column(Modifier.fillMaxWidth().grupo().contorno(c.accent, 22).padding(16.dp), Arrangement.spacedBy(12.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Quadro(Icones.lightningDuotone, c.accentSoft, c.accent)
            Column(Modifier.weight(1f)) {
                Texto("Treino em andamento", 12f, peso = 600, cor = c.accent)
                Titulo(t.title, 17f, peso = 700)
            }
            Texto(relogio(tempoDeTreino(t)), 14f, peso = 700, cor = c.accent)
        }
        Botao("Retomar treino", icone = Icones.playFill) { loja.nav.abrir(Tela.AoVivo) }
    }
}

@Composable
private fun TreinoDeHoje(f: Ficha) {
    val loja = LocalLoja.current
    val c = cores
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(14.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Column(Modifier.weight(1f)) {
                Texto("Treino de hoje", 12.5f, peso = 600, cor = c.accent)
                Titulo(f.name, 19f, Modifier.padding(top = 2.dp), peso = 700, altura = MEDIA, espaco = -0.02f)
                Texto("${quantos(f.exercises.size, "exercício", "exercícios")} · ${diasDaFicha(f.weekdays)}", 13f, Modifier.padding(top = 2.dp), cor = c.inkSecondary)
            }
            Pilula("Editar", fundo = c.bgWell, cor = c.inkSecondary, tamanho = 12.5f, altura = 38.dp, rotulo = "Editar ${f.name}") {
                loja.nav.abrir(Tela.EditarFicha(RascunhoFicha(f)))
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Botao("Iniciar treino", Modifier.weight(1f), icone = Icones.playFill) { loja.fazer { loja.treino.comecarFicha(f) } }
            BotaoAoLado("Livre") { loja.fazer { loja.treino.comecarLivre() } }
        }
    }
}

@Composable
private fun BotaoAoLado(texto: String, aoTocar: () -> Unit) = Row(
    Modifier.toque(aoTocar = aoTocar).fundo(cores.bgSurface, 14).contorno(cores.lineHairline, 14).heightIn(min = 50.dp).padding(horizontal = 14.dp),
    verticalAlignment = Alignment.CenterVertically,
) { Texto(texto, 14f, peso = 600) }

@Composable
private fun PrimeiraVez() {
    val loja = LocalLoja.current
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(14.dp)) {
        Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Titulo("Comece sua rotina de treino", 18f, peso = 700, espaco = -0.02f)
            Texto("Importe uma ficha pronta abaixo (casa ou academia), monte a sua ou inicie um treino livre agora.", 13.5f, cor = cores.inkSecondary, altura = MEDIA)
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Botao("Iniciar treino livre", Modifier.weight(1f), icone = Icones.playFill) { loja.fazer { loja.treino.comecarLivre() } }
            BotaoAoLado("Montar ficha") { loja.nav.abrir(Tela.EditarFicha(RascunhoFicha(null))) }
        }
    }
}

/** Linha com um texto que abre e uma ação à direita. */
@Composable
private fun LinhaComAcao(
    titulo: String, detalhe: String, acao: String, icone: Icone, rotuloAcao: String, tamanhoIcone: Int = 11,
    fundoAcao: Color = cores.bgWell, corAcao: Color = cores.accent, aoAbrir: (() -> Unit)? = null, rotuloAbrir: String? = null,
    depoisDoTitulo: (@Composable () -> Unit)? = null, aoAgir: () -> Unit,
) = Row(Modifier.fillMaxWidth().padding(end = 16.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
    Column(
        Modifier.weight(1f).then(if (aoAbrir != null) Modifier.toque(rotuloAbrir, aoTocar = aoAbrir) else Modifier)
            .heightIn(min = 66.dp).padding(start = 16.dp, top = 12.dp, bottom = 12.dp),
        Arrangement.Center,
    ) {
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
            Texto(titulo, 14.5f, Modifier.weight(1f, false), peso = 600, altura = MEDIA)
            depoisDoTitulo?.invoke()
        }
        Texto(detalhe, 12.5f, Modifier.padding(top = 2.dp), cor = cores.inkSecondary, altura = MEDIA)
    }
    Pilula(acao, icone = icone, tamanhoIcone = tamanhoIcone, fundo = fundoAcao, cor = corAcao, tamanho = 13f, altura = 40.dp, rotulo = rotuloAcao, aoTocar = aoAgir)
}

@Composable
private fun MinhasFichas(fichas: List<Ficha>) {
    val loja = LocalLoja.current
    Column {
        TituloDoGrupo("Minhas fichas", "Nova ficha", Icones.plusBold) { loja.nav.abrir(Tela.EditarFicha(RascunhoFicha(null))) }
        Column(Modifier.grupo()) {
            fichas.forEachIndexed { i, f ->
                if (i > 0) Divisa()
                LinhaComAcao(
                    f.name, "${quantos(f.exercises.size, "exercício", "exercícios")} · ${diasDaFicha(f.weekdays)}", "Iniciar", Icones.playFill, "Iniciar ${f.name}",
                    fundoAcao = cores.accentSoft, aoAbrir = { loja.nav.abrir(Tela.EditarFicha(RascunhoFicha(f))) },
                ) { loja.fazer { loja.treino.comecarFicha(f) } }
            }
        }
    }
}

/** Caminhada, corrida e o que não é ficha. */
@Composable
private fun OutraAtividade() {
    val loja = LocalLoja.current
    val c = cores
    val gastas = if (loja.diario.dia == LocalDate.now()) loja.diario.hoje.exerciseKcal else 0
    Row(
        Modifier.fillMaxWidth().toque {
            if (loja.diario.dia != LocalDate.now()) loja.fazer { loja.diario.escolher(LocalDate.now()) }
            loja.nav.abrir(Janela.Atividade)
        }.grupo().heightIn(min = 64.dp).padding(horizontal = 16.dp, vertical = 10.dp),
        Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
    ) {
        Quadro(Icones.personSimpleRunDuotone, c.signalExerciseSoft, c.signalExercise, 40, 13, 20)
        Column(Modifier.weight(1f)) {
            Texto("Outra atividade", 15f, peso = 600, altura = MEDIA)
            Texto(if (gastas > 0) "${inteiro(gastas)} kcal gastas hoje" else "Caminhada, corrida, bike", 12.5f, Modifier.padding(top = 2.dp), cor = c.inkSecondary)
        }
        Simbolo(Icones.plusBold, 15, c.signalExercise)
    }
}

@Composable
private fun FichasProntas() {
    val loja = LocalLoja.current
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Row(Modifier.padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) {
            Titulo("Fichas prontas", 16f, Modifier.weight(1f), espaco = -0.015f)
            Texto("Casa e academia", 12f, cor = cores.inkSecondary)
        }
        Column(Modifier.grupo()) {
            LinhaComAcao(
                "Gerar treino", "Escolha os músculos e o app monta para você", "Gerar", Icones.lightningDuotone, "Gerar treino", 13,
            ) { loja.nav.abrir(Tela.Gerador(EstadoGerador(loja))) }
            for (m in loja.treino.modelos) {
                Divisa()
                LinhaComAcao(
                    m.name, "${m.environment} · ${quantos(m.routineCount, "ficha", "fichas")} · ${m.subtitle}", "Usar", Icones.plusBold, "Adicionar modelo ${m.name}",
                ) { loja.fazer { loja.treino.adicionarModelo(m) } }
            }
        }
    }
}

@Composable
private fun Recentes(treinos: List<Treino>) {
    val loja = LocalLoja.current
    val c = cores
    Column {
        TituloDoGrupo("Treinos recentes", "Ver histórico", seta = true) { loja.nav.abrir(Tela.Historico) }
        Column(Modifier.grupo()) {
            treinos.forEachIndexed { i, t ->
                if (i > 0) Divisa()
                LinhaComAcao(
                    t.title, "${dataDeIso(t.logDate)} · ${minutosDe(t.durationSec)} · ${series(t.totalSets)} · ${inteiro(t.totalVolumeKg)} kg",
                    "Repetir", Icones.arrowsClockwiseDuotone, "Repetir ${t.title}", 14, corAcao = c.inkPrimary,
                    aoAbrir = { loja.nav.abrir(Janela.DetalheTreino(t)) }, rotuloAbrir = "Ver séries de ${t.title}, ${dataDeIso(t.logDate)}",
                    depoisDoTitulo = if (t.prCount == 0) null else {
                        {
                            Row(
                                Modifier.fundo(c.mealBreakfastSoft, Pilula).padding(horizontal = 8.dp, vertical = 2.dp),
                                Arrangement.spacedBy(3.dp), Alignment.CenterVertically,
                            ) {
                                Simbolo(Icones.trophyDuotone, 11, c.mealBreakfast)
                                Texto("${t.prCount} PR", 11f, peso = 700, cor = c.mealBreakfast, altura = CURTA)
                            }
                        }
                    },
                ) { loja.fazer { loja.treino.repetir(t) } }
            }
        }
    }
}
