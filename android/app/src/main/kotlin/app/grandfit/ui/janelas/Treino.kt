package app.grandfit.ui.janelas

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableDoubleStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import app.grandfit.dados.FILTRO_EQUIPAMENTOS
import app.grandfit.dados.PreferenciasTreino
import app.grandfit.dados.Recorde
import app.grandfit.dados.SerieFeita
import app.grandfit.dados.Treino
import app.grandfit.dados.corpo
import app.grandfit.dados.decimal
import app.grandfit.dados.inteiro
import app.grandfit.dados.lerNumero
import app.grandfit.dados.numero
import app.grandfit.dados.paraCampo
import app.grandfit.dados.quantos
import app.grandfit.estado.EstadoGerador
import app.grandfit.gerador.Apoio
import app.grandfit.gerador.Equipamento
import app.grandfit.gerador.Foco
import app.grandfit.gerador.ItemCatalogo
import app.grandfit.gerador.Nivel
import app.grandfit.gerador.TEMPOS
import app.grandfit.ui.Botao
import app.grandfit.ui.Campo
import app.grandfit.ui.Desdobrar
import app.grandfit.ui.Divisa
import app.grandfit.ui.Erro
import app.grandfit.ui.Etiqueta
import app.grandfit.ui.Folha
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.Miniatura
import app.grandfit.ui.NomeDoCampo
import app.grandfit.ui.Numero
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Suave
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.cores
import app.grandfit.ui.fecharEsta
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.telas.minutosDe
import app.grandfit.ui.toque
import app.grandfit.ui.trecho
import java.time.LocalDate
import java.time.format.DateTimeFormatter
import java.util.Locale
import kotlin.math.abs

/* Anilhas ---------------------------------------------------------------------------------------- */

private val BARRAS = listOf(20, 15, 12, 10)
private val ANILHAS = listOf(25.0, 20.0, 15.0, 10.0, 5.0, 2.5, 1.25)

/** As anilhas de um lado, da maior para a menor. */
fun anilhasPorLado(total: Double, barra: Int): List<Double> = buildList {
    var resta = (total - barra) / 2
    for (a in ANILHAS) while (resta >= a - 0.001 && size < 10) {
        resta -= a
        add(a)
    }
}

/** Um valor entre vários, em botões do mesmo tamanho. */
@Composable
private fun <T> Escolher(opcoes: List<T>, valor: T, nome: (T) -> String, aoMudar: (T) -> Unit) = Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
    val c = cores
    for (o in opcoes) {
        val sim = o == valor
        Box(
            Modifier.weight(1f).semantics { stateDescription = if (sim) "Marcado" else "Não marcado" }.toque(papel = Role.RadioButton) { aoMudar(o) }
                .fundo(if (sim) c.accent else c.bgWell, 12).heightIn(min = 44.dp).padding(horizontal = 4.dp),
            Alignment.Center,
        ) { Texto(nome(o), 14f, peso = 600, cor = if (sim) c.onAccent else c.inkPrimary, alinhar = TextAlign.Center) }
    }
}

@Composable
fun Anilhas(inicial: Double) {
    val c = cores
    var texto by remember { mutableStateOf(paraCampo(inicial)) }
    var alvo by remember { mutableDoubleStateOf(inicial) }
    var barra by remember { mutableStateOf(20) }
    fun mudar(v: Double) {
        alvo = v.coerceIn(barra.toDouble(), 400.0)
        texto = paraCampo(alvo)
    }
    Folha("Calculadora de anilhas", "Veja quanto colocar em cada lado da barra") {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                NomeDoCampo("Carga total desejada (kg)")
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    Passo("-5", "Tirar 5 kg") { mudar(alvo - 5) }
                    Campo(
                        texto,
                        { novo ->
                            texto = novo.filter { it.isDigit() || it == ',' || it == '.' }
                            alvo = (lerNumero(texto.trimEnd(',', '.')) ?: 0.0).coerceAtMost(400.0)
                        },
                        "Carga total desejada em kg", Modifier.weight(1f), tipo = KeyboardType.Decimal, limite = 6, tamanho = 22f, peso = 700, alinhar = TextAlign.Center,
                    )
                    Passo("+5", "Somar 5 kg") { mudar(alvo + 5) }
                }
            }
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                NomeDoCampo("Peso da barra")
                Escolher(BARRAS, barra, { "$it kg" }) { barra = it }
            }
            val anilhas = anilhasPorLado(alvo, barra)
            val lado = anilhas.sum()
            Column(Modifier.fillMaxWidth().fundo(c.bgSurface, 18).padding(16.dp), Arrangement.spacedBy(12.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Texto("Por lado", 13f, Modifier.weight(1f), peso = 600, cor = c.inkSecondary)
                    Texto("${decimal(lado, 2)} kg", 17f, peso = 700, cor = c.accent)
                }
                DesenhoDaBarra(anilhas, barra)
                val montado = barra + lado * 2
                Texto(
                    buildAnnotatedString {
                        append("Total montado: ")
                        withStyle(trecho(c.inkPrimary, 700)) { append("${decimal(montado, 2)} kg") }
                        if (abs(alvo - montado) >= 0.1) append(" · diferença de ${decimal(abs(alvo - montado), 2)} kg")
                    },
                    12.5f, Modifier.fillMaxWidth(), cor = c.inkSecondary, alinhar = TextAlign.Center,
                )
            }
        }
    }
}

@Composable
private fun Passo(texto: String, rotulo: String, aoTocar: () -> Unit) =
    Box(Modifier.toque(rotulo, aoTocar = aoTocar).fundo(cores.bgWell, 13).size(48.dp), Alignment.Center) { Texto(texto, 15f, peso = 700) }

@Composable
private fun DesenhoDaBarra(anilhas: List<Double>, barra: Int) {
    val c = cores
    Row(Modifier.fillMaxWidth().heightIn(min = 72.dp), Arrangement.Center, Alignment.CenterVertically) {
        Spacer(Modifier.size(40.dp, 12.dp).fundo(c.inkTertiary, 6))
        Spacer(Modifier.size(8.dp, 24.dp).fundo(c.inkSecondary, 2))
        if (anilhas.isEmpty()) {
            Texto("Apenas a barra ($barra kg)", 13f, Modifier.padding(horizontal = 12.dp), cor = c.inkSecondary)
        } else {
            Row(Modifier.weight(1f, false).padding(horizontal = 4.dp), Arrangement.spacedBy(3.dp), Alignment.CenterVertically) {
                for (a in anilhas) {
                    val altura = when {
                        a >= 20 -> 58
                        a >= 15 -> 52
                        a >= 10 -> 46
                        a >= 5 -> 38
                        a >= 2.5 -> 32
                        else -> 26
                    }
                    val (cor, letra) = when {
                        a >= 20 -> c.accent to c.onAccent
                        a >= 10 -> c.signalExercise to c.bgSurface
                        a >= 5 -> c.mealBreakfast to c.bgSurface
                        else -> c.inkSecondary to c.bgSurface
                    }
                    Box(Modifier.weight(1f, false).height(altura.dp).defaultMinSize(minWidth = 26.dp).fundo(cor, 5).padding(horizontal = 2.dp), Alignment.Center) {
                        Texto(numero(a, 2), 10.5f, peso = 700, cor = letra)
                    }
                }
            }
        }
        Spacer(Modifier.size(28.dp, 12.dp).fundo(c.inkTertiary, 6))
    }
}

/* Equipamentos e treino -------------------------------------------------------------------------- */

@Composable
fun PreferenciasDeTreino() {
    val loja = LocalLoja.current
    val p = loja.treino.preferencias
    val c = cores
    fun mudar(novas: PreferenciasTreino, vararg campos: Pair<String, Any?>) = loja.fazer { loja.treino.mudarPreferencias(novas, corpo(*campos)) }
    Folha("Equipamentos e treino", "Personalize descanso, equipamentos e integração com o Diário") {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Titulo("Descanso padrão entre séries", 13.5f)
                Escolher(listOf(60, 90, 120, 150), p.defaultRestSec, { "${it}s" }) { mudar(p.copy(defaultRestSec = it), "defaultRestSec" to it) }
            }
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Column {
                    Titulo("Equipamentos disponíveis", 13.5f)
                    Texto("Usados no filtro \"Meus equip.\" da biblioteca e ao gerar treino", 12f, cor = c.inkSecondary)
                }
                Varias(FILTRO_EQUIPAMENTOS.drop(1), p.availableEquipment) { mudar(p.copy(availableEquipment = it), "availableEquipment" to it) }
                Titulo("Também tenho", 13f, Modifier.padding(top = 4.dp))
                // A estrutura de academia já inclui os demais apoios.
                val apoios = if (Apoio.Academia.id in p.availableAccessories) listOf(Apoio.Academia) else Apoio.entries
                Varias(apoios.map { it.id to it.nome }, p.availableAccessories) { mudar(p.copy(availableAccessories = it), "availableAccessories" to it) }
            }
            ParaGerar(p) { novas, campos -> mudar(novas, *campos) }
            Column(Modifier.fillMaxWidth().fundo(c.bgSurface, 18)) {
                LinhaComChave("Lançar calorias no Diário", "Registra automaticamente o gasto ao concluir o treino", p.syncToDiary, Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) { mudar(p.copy(syncToDiary = it), "syncToDiary" to it) }
                Divisa()
                LinhaComChave("Alerta sonoro no descanso", "Sinal discreto e vibração quando o descanso termina", p.soundEnabled, Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) { mudar(p.copy(soundEnabled = it), "soundEnabled" to it) }
                Divisa()
                LinhaComChave("Exibir coluna RPE (esforço)", "Escala opcional de 6 a 10 para controle avançado", p.showRpe, Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) { mudar(p.copy(showRpe = it), "showRpe" to it) }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Varias(opcoes: List<Pair<String, String>>, marcadas: List<String>, aoMudar: (List<String>) -> Unit) =
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        for ((id, nome) in opcoes) {
            val sim = id in marcadas
            Etiqueta(nome, sim, tamanho = 13f, altura = 40.dp) { aoMudar(if (sim) marcadas - id else marcadas + id) }
        }
    }

/** Título que abre e fecha, com o resumo das respostas embaixo. */
@Composable
fun CabecaQueAbre(titulo: String, resumo: String?, aberto: Boolean, modifier: Modifier = Modifier, tamanho: Float = 14.5f, peso: Int = 500, aoTocar: () -> Unit) {
    val giro by animateFloatAsState(if (aberto) 180f else 0f, tween(220, easing = Suave), label = "seta")
    Row(
        modifier.fillMaxWidth().semantics { stateDescription = if (aberto) "Aberto" else "Fechado" }.toque(afunda = false, aoTocar = aoTocar)
            .heightIn(min = 60.dp).padding(horizontal = 16.dp, vertical = 12.dp),
        Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f)) {
            Texto(titulo, tamanho, peso = peso)
            if (resumo != null) Texto(resumo, 12.5f, Modifier.padding(top = 2.dp), cor = cores.inkSecondary)
        }
        Simbolo(Icones.caretDownBold, 13, cores.inkSecondary, Modifier.graphicsLayer { rotationZ = giro })
    }
}

fun resumoDoPerfilDeTreino(nivel: Nivel?, foco: Foco, minutos: Int) = "${nivel?.nome ?: "Conte a sua experiência"} · ${foco.nome} · $minutos\u00A0minutos"

@Composable
private fun ParaGerar(p: PreferenciasTreino, mudar: (PreferenciasTreino, Array<out Pair<String, Any?>>) -> Unit) {
    var aberto by remember { mutableStateOf(false) }
    val nivel = Nivel.entries.firstOrNull { it.id == p.trainingLevel }
    val foco = Foco.entries.firstOrNull { it.id == p.trainingGoal } ?: Foco.Saude
    val minutos = p.trainingMinutes ?: 45
    Column(Modifier.fillMaxWidth().fundo(cores.bgSurface, 18)) {
        CabecaQueAbre("Para gerar treinos", resumoDoPerfilDeTreino(nivel, foco, minutos), aberto) { aberto = !aberto }
        Desdobrar(aberto) {
            Column(Modifier.padding(start = 16.dp, end = 16.dp, bottom = 16.dp), Arrangement.spacedBy(16.dp)) {
                PerfilDeTreino(
                    nivel, foco, minutos, null,
                    { mudar(p.copy(trainingLevel = it.id), arrayOf("trainingLevel" to it.id)) },
                    { mudar(p.copy(trainingGoal = it.id), arrayOf("trainingGoal" to it.id)) },
                    { mudar(p.copy(trainingMinutes = it), arrayOf("trainingMinutes" to it)) },
                )
            }
        }
    }
}

/** Experiência, objetivo e tempo. A experiência nunca vem marcada. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun PerfilDeTreino(nivel: Nivel?, foco: Foco, minutos: Int, erro: String?, aoNivel: (Nivel) -> Unit, aoFoco: (Foco) -> Unit, aoMinutos: (Int) -> Unit) {
    val c = cores
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Titulo("Sua experiência com treino", 13.5f)
        Column(Modifier.fillMaxWidth().fundo(c.bgWell, 14)) {
            Nivel.entries.forEachIndexed { i, n ->
                if (i > 0) Divisa()
                val sim = n == nivel
                Row(
                    Modifier.fillMaxWidth().semantics { stateDescription = if (sim) "Marcado" else "Não marcado" }
                        .toque(papel = Role.RadioButton, afunda = false) { aoNivel(n) }.heightIn(min = 56.dp).padding(horizontal = 14.dp, vertical = 10.dp),
                    Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
                ) {
                    Column(Modifier.weight(1f)) {
                        Texto(n.nome, 14.5f, peso = 600, cor = if (sim) c.accent else c.inkPrimary)
                        Texto(n.detalhe, 12.5f, cor = c.inkSecondary)
                    }
                    Box(Modifier.width(16.dp)) { if (sim) Simbolo(Icones.checkBold, 15, c.accent) }
                }
            }
        }
        Erro(erro)
    }
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Titulo("Seu objetivo", 13.5f)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            for (f in Foco.entries) Etiqueta(f.nome, f == foco, comVisto = true) { aoFoco(f) }
        }
    }
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Titulo("Quantos minutos você tem", 13.5f)
        Segmentos(TEMPOS.map { it to "$it" }, minutos, "Quantos minutos você tem", aoMudar = aoMinutos)
    }
}

/* Treino concluído ------------------------------------------------------------------------------- */

private val DIA_INTEIRO = DateTimeFormatter.ofPattern("EEEE, d 'de' MMMM 'de' yyyy", Locale.forLanguageTag("pt-BR"))

private fun tempoDaSerie(s: Int) = if (s < 60) "$s s" else if (s % 60 == 0) "${s / 60} min" else "${s / 60} min ${s % 60} s"

private fun textoDaSerie(s: SerieFeita): String = listOfNotNull(
    s.weightKg?.takeIf { it > 0 }?.let { "${numero(it, 2)} kg" },
    s.reps?.takeIf { it > 0 }?.let { "$it reps" },
    s.distanceM?.takeIf { it > 0 }?.let { "${numero(it / 1000, 2)} km" },
    s.durationSec?.takeIf { it > 0 }?.let(::tempoDaSerie),
).joinToString(" · ").ifEmpty { "Sem registro" }

private val TIPOS = mapOf("warmup" to "Aquecimento", "drop" to "Drop", "failure" to "Falha")

@Composable
fun DetalheDoTreino(t: Treino) {
    val loja = LocalLoja.current
    val c = cores
    val fechar = fecharEsta()
    Folha(t.title, LocalDate.parse(t.logDate).format(DIA_INTEIRO), rodape = {
        Botao("Repetir treino") {
            fechar()
            loja.fazer { loja.treino.repetir(t) }
        }
    }) {
        Column(verticalArrangement = Arrangement.spacedBy(20.dp)) {
            Row(Modifier.height(IntrinsicSize.Min), Arrangement.spacedBy(10.dp)) {
                Numero("Duração", minutosDe(t.durationSec))
                Numero("Volume", "${inteiro(t.totalVolumeKg)} kg")
                Numero("Séries válidas", "${t.totalSets}")
            }
            for (ex in t.exercises) Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Titulo(ex.exerciseNamePt, 15f, Modifier.padding(horizontal = 4.dp))
                Column(Modifier.grupo()) {
                    ex.sets.forEachIndexed { i, s ->
                        if (i > 0) Divisa()
                        Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 10.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                            Texto("Série ${i + 1}${TIPOS[s.setType]?.let { " · $it" }.orEmpty()}", 13.5f, Modifier.weight(1f), cor = c.inkSecondary)
                            if (s.isPr) {
                                Simbolo(Icones.trophyDuotone, 13, c.mealBreakfast)
                                Texto("Recorde", 12f, peso = 600, cor = c.mealBreakfast)
                            }
                            Texto(textoDaSerie(s), 13.5f, peso = 600, alinhar = TextAlign.End)
                        }
                    }
                }
                if (!ex.notes.isNullOrEmpty()) Texto(ex.notes, 12.5f, Modifier.padding(horizontal = 4.dp), cor = c.inkSecondary)
            }
            if (!t.notes.isNullOrEmpty()) Texto(t.notes, 13f, Modifier.padding(horizontal = 4.dp), cor = c.inkSecondary)
        }
    }
}

@Composable
fun ResumoDoTreino() {
    val loja = LocalLoja.current
    val r = loja.treino.concluido ?: return
    val c = cores
    val fechar = fecharEsta()
    var salvando by remember { mutableStateOf(false) }
    var publicando by remember { mutableStateOf(false) }
    Folha("Treino concluído", r.session.title, rodape = { Botao("Concluir", aoTocar = fechar) }) {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Row(Modifier.height(IntrinsicSize.Min), Arrangement.spacedBy(10.dp)) {
                Numero("Duração", minutosDe(r.session.durationSec), 20f)
                Numero("Volume", "${inteiro(r.session.totalVolumeKg)} kg", 20f, c.accent)
                Numero("Séries", "${r.session.totalSets}", 20f)
            }
            if (r.kcalBurned > 0 && loja.treino.preferencias.syncToDiary) Row(
                Modifier.fillMaxWidth().fundo(c.signalExerciseSoft, 15).padding(horizontal = 14.dp, vertical = 10.dp),
                Arrangement.spacedBy(10.dp), Alignment.CenterVertically,
            ) {
                Simbolo(Icones.checkCircleDuotone, 18, c.signalExercise)
                Texto("+${inteiro(r.kcalBurned)} kcal registradas no card Exercício do Diário", 13f, peso = 600, cor = c.signalExercise)
            }
            if (r.prs.isNotEmpty()) Recordes(r.prs)
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                if (loja.treino.podeVirarFicha) {
                    BotaoCalmo(if (salvando) "Salvando..." else "Salvar como ficha reutilizável", icone = Icones.plusBold, fundo = c.bgSurface, borda = c.lineHairline, ligado = !salvando) {
                        salvando = true
                        loja.fazer {
                            loja.treino.salvarComoFicha()
                            salvando = false
                        }
                    }
                }
                BotaoCalmo(if (publicando) "Publicando..." else "Compartilhar no Meu Jornal", icone = Icones.usersThreeDuotone, cor = c.accent, ligado = !publicando) {
                    publicando = true
                    loja.fazer {
                        loja.treino.compartilharNoJornal()
                        publicando = false
                    }
                }
            }
        }
    }
}

@Composable
private fun Recordes(lista: List<Recorde>) {
    val c = cores
    Column(Modifier.fillMaxWidth().fundo(c.mealBreakfastSoft, 18).padding(14.dp), Arrangement.spacedBy(8.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
            Simbolo(Icones.trophyDuotone, 18, c.mealBreakfast)
            Titulo(if (lista.size == 1) "Novo recorde pessoal" else quantos(lista.size, "", "novos recordes pessoais"), 14f, peso = 700)
        }
        for (r in lista) Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Texto(r.exerciseNamePt, 13f, Modifier.weight(1f), peso = 600)
            Texto(r.valueLabel, 13f, peso = 700, cor = c.mealBreakfast, alinhar = TextAlign.End)
        }
    }
}

/* Treino gerado ---------------------------------------------------------------------------------- */

/** O que muda em relação ao exercício atual, em poucas palavras. */
private fun diferenca(o: ItemCatalogo): String = buildList {
    Equipamento.entries.firstOrNull { it.id == o.equipment }?.let { add(it.nome) }
    val apoios = Apoio.entries.filter { it.id in o.requirements }
    val soOsMaiores = when {
        Apoio.Academia in apoios -> listOf(Apoio.Academia)
        Apoio.BancoInclinado in apoios -> apoios - Apoio.Banco
        else -> apoios
    }
    soOsMaiores.mapTo(this) { it.nome.lowercase() }
    if (o.isUnilateral) add("um lado de cada vez")
}.joinToString(" · ")

@Composable
fun TrocarGerado(estado: EstadoGerador, slug: String) {
    val fechar = fecharEsta()
    val opcoes = remember { estado.opcoesPara(slug) }
    val atual = remember { estado.exercicio(slug)?.namePt }
    Folha("Trocar exercício", atual) {
        if (opcoes.isEmpty()) {
            Texto("Não há outra opção com o que você marcou. Volte em Escolhas e inclua mais um equipamento.", 14f, cor = cores.inkSecondary, altura = MEDIA)
        } else Column(Modifier.fillMaxWidth().fundo(cores.bgSurface, 18)) {
            opcoes.forEachIndexed { i, o ->
                val ex = estado.exercicio(o.slug) ?: return@forEachIndexed
                if (i > 0) Divisa()
                Row(
                    Modifier.fillMaxWidth().toque { fechar(); estado.trocarPor(slug, o) }.heightIn(min = 72.dp).padding(horizontal = 14.dp, vertical = 10.dp),
                    Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
                ) {
                    Miniatura(ex)
                    Column(Modifier.weight(1f)) {
                        Texto(o.namePt, 14.5f, peso = 600, altura = MEDIA)
                        Texto(diferenca(o), 12.5f, Modifier.padding(top = 2.dp), cor = cores.inkSecondary)
                    }
                }
            }
        }
    }
}

@Composable
fun SalvarGerado(estado: EstadoGerador, sugestao: String) {
    val loja = LocalLoja.current
    val salvar = lembrarSalvar()
    var nome by remember { mutableStateOf(sugestao) }
    fun gravar() {
        if (nome.isNotBlank()) salvar.agora({ loja.nav.fecharTelas() }) {
            estado.salvar(nome)
            true
        }
    }
    Folha("Salvar como ficha", rodape = { Botao("Salvar ficha", fase = salvar.fase, ligado = nome.isNotBlank(), aoTocar = ::gravar) }) {
        CampoComNome("Nome da ficha", nome, { nome = it }, limite = 100, tamanho = 15.5f, peso = 500, fundo = cores.bgWell, aoConcluir = ::gravar)
    }
}
