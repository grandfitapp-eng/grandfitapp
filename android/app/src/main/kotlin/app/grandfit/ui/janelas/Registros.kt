package app.grandfit.ui.janelas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import app.grandfit.dados.Atividade
import app.grandfit.dados.Pesagem
import app.grandfit.dados.arredondar
import app.grandfit.dados.decimal
import app.grandfit.dados.inteiro
import app.grandfit.dados.lerNumero
import app.grandfit.dados.paraCampo
import app.grandfit.dados.porcento
import app.grandfit.dados.tituloDoDia
import app.grandfit.dados.umaCasa
import app.grandfit.ui.Barra
import app.grandfit.ui.Botao
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.Campo
import app.grandfit.ui.Detalhes
import app.grandfit.ui.Divisa
import app.grandfit.ui.Folha
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalEscuro
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.NomeDoCampo
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Seletor
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.contorno
import app.grandfit.ui.cores
import app.grandfit.ui.fecharEsta
import app.grandfit.ui.fundo
import app.grandfit.ui.trecho
import java.time.LocalDate
import kotlin.math.max
import kotlin.math.min

@Composable
fun Agua() {
    val loja = LocalLoja.current
    val c = cores
    val d = loja.diario.hoje
    val parte = min(100, porcento(d.waterMl.toDouble(), d.waterTargetMl.toDouble()))
    fun beber(ml: Int) = loja.fazer { loja.diario.beber(ml) }
    Folha("Hidratação", "Meta diária: ${inteiro(d.waterTargetMl)} ml") {
        Column(verticalArrangement = Arrangement.spacedBy(20.dp)) {
            Column(Modifier.fillMaxWidth().fundo(c.signalWaterSoft, 18).padding(16.dp), Arrangement.spacedBy(10.dp), Alignment.CenterHorizontally) {
                Texto(
                    buildAnnotatedString {
                        append(inteiro(d.waterMl))
                        withStyle(trecho(peso = 600, tamanho = 15f)) { append(" ml") }
                    },
                    34f, Modifier.semantics { liveRegion = LiveRegionMode.Polite }, peso = 700, cor = c.signalWater,
                )
                Barra(parte / 100f, c.signalWater, fundo = if (LocalEscuro.current) Color.Black.copy(alpha = 0.25f) else Color.White.copy(alpha = 0.5f), altura = 8.dp)
                Texto("$parte% da meta diária", 13f, peso = 600, cor = c.signalWater)
            }
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                for (ml in listOf(200, 250, 500)) {
                    BotaoCalmo("+$ml ml", Modifier.weight(1f), fundo = c.bgSurface, borda = c.lineHairline, altura = 52.dp, tamanho = 15f, raio = 14) { beber(ml) }
                }
            }
            if (d.waterMl > 0) BotaoCalmo("Corrigir (-250 ml)", cor = c.inkSecondary, altura = 44.dp, raio = 14) { beber(-250) }
        }
    }
}

@Composable
fun Atividade() {
    val loja = LocalLoja.current
    val c = cores
    val d = loja.diario.hoje
    val fechar = fecharEsta()
    val salvar = lembrarSalvar()
    var atividades by remember { mutableStateOf(emptyList<Atividade>()) }
    LaunchedEffect(Unit) { atividades = loja.treino.semente("atividades.json") }
    var manual by remember { mutableStateOf(false) }
    var qual by remember { mutableStateOf("musculacao-moderada") }
    var minutos by remember { mutableStateOf("45") }
    var nome by remember { mutableStateOf("Treino / Smartwatch") }
    var kcal by remember { mutableStateOf("300") }
    val ehHoje = loja.diario.dia >= LocalDate.now()
    val escolhida = atividades.firstOrNull { it.slug == qual } ?: atividades.firstOrNull()
    val tempo = max(1, arredondar(lerNumero(minutos) ?: 0.0)).coerceAtMost(600)
    val estimadas = escolhida?.let { max(1, arredondar(it.metValue * loja.perfil.currentWeightKg * tempo / 60.0)) } ?: 0

    Folha(
        "Outra atividade", "${inteiro(d.exerciseKcal)} kcal gastas ${if (ehHoje) "hoje" else "neste dia"}",
        rodape = {
            Botao("Registrar atividade", fase = salvar.fase, trabalhando = "Registrando...", feito = "Registrado") {
                salvar.agora(fechar) {
                    val gastas = arredondar(lerNumero(kcal) ?: 0.0)
                    if (!manual && escolhida != null) loja.diario.registrarExercicio(escolhida.name, escolhida.metValue, tempo, null)
                    else if (manual && nome.isNotBlank() && gastas in 1..5000) loja.diario.registrarExercicio(nome.trim(), null, null, gastas)
                    else return@agora false
                    true
                }
            }
        },
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                val t = tituloDoDia(loja.diario.dia)
                fun mudar(dias: Long) = loja.fazer { loja.diario.escolher(loja.diario.dia.plusDays(dias)) }
                BotaoIcone(Icones.arrowLeftBold, "Dia anterior", tamanho = 14, cor = c.inkPrimary, fundo = c.bgWell) { mudar(-1) }
                Texto("${t.titulo} · ${t.detalhe}", 14.5f, Modifier.weight(1f).semantics { liveRegion = LiveRegionMode.Polite }, peso = 600, alinhar = TextAlign.Center)
                BotaoIcone(Icones.caretRightBold, "Próximo dia", tamanho = 14, cor = if (ehHoje) c.inkTertiary else c.inkPrimary, fundo = c.bgWell, ligado = !ehHoje) { mudar(1) }
            }
            if (d.exercises.isNotEmpty()) {
                Column(Modifier.fillMaxWidth().fundo(c.bgSurface, 16).contorno(c.lineHairline, 16)) {
                    d.exercises.forEachIndexed { i, e ->
                        if (i > 0) Divisa()
                        Row(Modifier.padding(start = 14.dp, end = 6.dp, top = 8.dp, bottom = 8.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Texto(e.activityName, 14.5f, peso = 600)
                                Texto("${e.durationMin?.let { "$it min · " }.orEmpty()}${inteiro(e.kcalBurned)} kcal", 12f, cor = c.inkSecondary)
                            }
                            BotaoIcone(Icones.trashDuotone, "Remover ${e.activityName}", tamanho = 16, cor = c.signalOver) { loja.fazer { loja.diario.removerExercicio(e.id) } }
                        }
                    }
                }
            }
            Segmentos(listOf(false to "Por atividade", true to "Calorias manuais"), manual, "Modo de registro de exercício") { manual = it }
            if (!manual) {
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    NomeDoCampo("Atividade")
                    Seletor(atividades.map { it.slug to it.name }, escolhida?.slug.orEmpty(), "Atividade") { qual = it }
                }
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    NomeDoCampo("Duração (minutos)")
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        Campo(minutos, { minutos = it }, "Duração em minutos", Modifier.weight(1f), tipo = KeyboardType.Number, limite = 3, peso = 600, raio = 14)
                        for (m in listOf(20, 30, 45, 60)) Atalho("$m", minutos == "$m", c.signalExercise, c.signalExerciseSoft) { minutos = "$m" }
                    }
                }
                Row(Modifier.fillMaxWidth().fundo(c.signalExerciseSoft, 14).padding(horizontal = 16.dp, vertical = 12.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                    Simbolo(Icones.personSimpleRunDuotone, 17, c.signalExercise)
                    Texto("Gasto estimado", 13.5f, Modifier.weight(1f), peso = 600, cor = c.signalExercise)
                    Texto("${inteiro(estimadas)} kcal", 18f, peso = 700, cor = c.signalExercise)
                }
            } else {
                CampoComNome("Nome do treino", nome, { nome = it }, limite = 80)
                CampoComNome("Calorias gastas (kcal)", kcal, { kcal = it }, tipo = KeyboardType.Number, limite = 4, tamanho = 18f, peso = 700)
            }
        }
    }
}

@Composable
fun Peso() {
    val loja = LocalLoja.current
    val c = cores
    val fechar = fecharEsta()
    val salvar = lembrarSalvar()
    val base = remember { loja.perfil.currentWeightKg }
    val de = max(25.0, umaCasa(base - 5))
    val ate = min(350.0, umaCasa(base + 5))
    var peso by remember { mutableStateOf(paraCampo(base)) }
    var dia by remember { mutableStateOf(LocalDate.now()) }
    var medidas by remember { mutableStateOf(false) }
    var cintura by remember { mutableStateOf("") }
    var quadril by remember { mutableStateOf("") }
    var braco by remember { mutableStateOf("") }
    var gordura by remember { mutableStateOf("") }
    val quilos = lerNumero(peso)
    fun medida(t: String) = lerNumero(t)?.takeIf { it > 0 }
    Folha(
        "Registrar peso", "Atualiza sua curva de evolução e IMC",
        rodape = {
            Botao("Salvar registro", fase = salvar.fase, feito = "Registrado", ligado = quilos != null && quilos in 25.0..350.0) {
                salvar.agora(fechar) {
                    loja.progresso.registrarPeso(
                        Pesagem("", dia.toString(), quilos ?: return@agora false, waistCm = medida(cintura), hipCm = medida(quadril), armCm = medida(braco), bodyFatPct = medida(gordura)),
                    )
                    true
                }
            }
        },
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                CampoComNome("Peso (kg)", peso, { peso = it }, Modifier.weight(1f), tipo = KeyboardType.Decimal, limite = 6, tamanho = 20f, peso = 700, altura = 50.dp)
                Column(Modifier.weight(1f), Arrangement.spacedBy(6.dp)) {
                    NomeDoCampo("Data")
                    CampoData("Data", dia, ate = LocalDate.now()) { dia = it }
                }
            }
            Column(Modifier.fillMaxWidth().fundo(c.bgWell, 16).padding(horizontal = 14.dp, vertical = 10.dp)) {
                Row {
                    Texto("${decimal(de)} kg", 12f, Modifier.weight(1f), cor = c.inkSecondary)
                    Texto("Ajuste fino", 12f, peso = 600)
                    Texto("${decimal(ate)} kg", 12f, Modifier.weight(1f), cor = c.inkSecondary, alinhar = androidx.compose.ui.text.style.TextAlign.End)
                }
                Regua((quilos ?: base).coerceIn(de, ate), de, ate, 0.1, "Ajuste fino de peso em quilos", "$peso kg") { peso = paraCampo(umaCasa(it)) }
            }
            Column {
                Divisa()
                Detalhes(
                    medidas, { medidas = it }, "Adicionar",
                    resumo = {
                        Texto(
                            buildAnnotatedString {
                                append("Medidas corporais ")
                                withStyle(trecho(c.inkSecondary, 400)) { append("(opcional)") }
                            },
                            13.5f, peso = 600,
                        )
                    },
                ) {
                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        CampoComNome("Cintura (cm)", cintura, { cintura = it }, Modifier.weight(1f), "82,0", KeyboardType.Decimal, 5, altura = 46.dp)
                        CampoComNome("Quadril (cm)", quadril, { quadril = it }, Modifier.weight(1f), "96,0", KeyboardType.Decimal, 5, altura = 46.dp)
                    }
                    Row(Modifier.padding(top = 12.dp), Arrangement.spacedBy(12.dp)) {
                        CampoComNome("Braço (cm)", braco, { braco = it }, Modifier.weight(1f), "34,0", KeyboardType.Decimal, 5, altura = 46.dp)
                        CampoComNome("Gordura (%)", gordura, { gordura = it }, Modifier.weight(1f), "16,5", KeyboardType.Decimal, 5, altura = 46.dp)
                    }
                }
            }
        }
    }
}
