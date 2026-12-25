package app.grandfit.ui.janelas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.Spacer
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableDoubleStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import app.grandfit.dados.IDADE_MAXIMA
import app.grandfit.dados.IDADE_MINIMA
import app.grandfit.dados.Metas
import app.grandfit.dados.OBJETIVOS
import app.grandfit.dados.Perfil
import app.grandfit.dados.ROTINAS
import app.grandfit.dados.Respostas
import app.grandfit.dados.Tom
import app.grandfit.dados.arredondar
import app.grandfit.dados.atividadeDe
import app.grandfit.dados.calcularMetas
import app.grandfit.dados.corpo
import app.grandfit.dados.decimal
import app.grandfit.dados.faixasImc
import app.grandfit.dados.idadeEm
import app.grandfit.dados.imcDe
import app.grandfit.dados.impedeEmagrecer
import app.grandfit.dados.inteiro
import app.grandfit.dados.lerNumero
import app.grandfit.dados.paraCampo
import app.grandfit.dados.pesosAdequados
import app.grandfit.dados.problemaDoPesoDesejado
import app.grandfit.dados.quilosPorSemana
import app.grandfit.dados.tempoAte
import app.grandfit.estado.Entrar
import app.grandfit.estado.Janela
import app.grandfit.ui.Botao
import app.grandfit.ui.Chave
import app.grandfit.ui.Desdobrar
import app.grandfit.ui.Divisa
import app.grandfit.ui.Erro
import app.grandfit.ui.Fase
import app.grandfit.ui.Folha
import app.grandfit.ui.JUSTA
import app.grandfit.ui.LadoALado
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.NomeDoCampo
import app.grandfit.ui.Pilula
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Seletor
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.cores
import app.grandfit.ui.fecharEsta
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.trecho
import java.time.LocalDate
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/** Índice de massa corporal: o nome da faixa vai sempre escrito, nunca só pela cor. */
@Composable
fun MedidorImc(alturaCm: Double, pesoKg: Double, idade: Int) {
    val c = cores
    val imc = imcDe(alturaCm, pesoKg)
    val faixas = faixasImc(idade)
    val adequado = pesosAdequados(alturaCm, idade)
    Column(Modifier.fillMaxWidth().fundo(c.bgWell, 16).padding(14.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Texto("Seu IMC", 13.5f, Modifier.weight(1f).alignByBaseline(), peso = 600)
            Texto(decimal(imc), 22f, Modifier.alignByBaseline(), peso = 700, altura = JUSTA)
            faixas?.first { imc < it.ate }?.let { Texto(it.nome, 13.5f, Modifier.alignByBaseline(), peso = 600) }
        }
        if (faixas != null && adequado != null) {
            val onde = ((imc - 15) / 25).coerceIn(0.0, 1.0).toFloat()
            Row(
                Modifier.padding(top = 14.dp, bottom = 6.dp).fillMaxWidth().drawWithContent {
                    drawContent()
                    val r = 8.dp.toPx()
                    val centro = Offset((size.width * onde).coerceIn(r, size.width - r), size.height / 2)
                    drawCircle(c.bgSurface, r, centro)
                    drawCircle(c.inkPrimary, r - 3.dp.toPx(), centro)
                },
                Arrangement.spacedBy(3.dp),
            ) {
                var antes = 15.0
                for (f in faixas) {
                    val fim = min(f.ate, 40.0)
                    val cor = when (f.tom) {
                        Tom.Agua -> c.signalWater
                        Tom.Bom -> c.signalExercise
                        Tom.Atencao -> c.mealBreakfast
                        Tom.Acima -> c.signalOver
                    }
                    Spacer(Modifier.weight((fim - antes).toFloat()).height(8.dp).fundo(cor, Pilula))
                    antes = fim
                }
            }
            Texto(
                "Para a sua altura, o peso adequado vai de ${decimal(adequado.start)} a ${decimal(adequado.endInclusive)} kg. O IMC não separa músculo de gordura.",
                13f, Modifier.padding(top = 6.dp), cor = c.inkSecondary, altura = MEDIA,
            )
        } else {
            Texto(
                "Antes dos 18 anos, o IMC depende da idade. Quem avalia é um profissional de saúde.",
                13f, Modifier.padding(top = 8.dp), cor = c.inkSecondary, altura = MEDIA,
            )
        }
    }
}

/** Proteína, carbo, gordura e água lado a lado. */
@Composable
fun Nutrientes(proteina: Int, carbo: Int, gordura: Int, agua: Int) {
    val c = cores
    Column(Modifier.padding(top = 14.dp), Arrangement.spacedBy(12.dp)) {
        Divisa()
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            for ((nome, valor, cor) in listOf(
                Triple("Proteína", "$proteina g", c.macroProtein), Triple("Carbo", "$carbo g", c.macroCarb),
                Triple("Gordura", "$gordura g", c.macroFat), Triple("Água", "${inteiro(agua)} ml", c.signalWater),
            )) Column(Modifier.weight(1f).semantics(true) { }, horizontalAlignment = Alignment.CenterHorizontally) {
                Texto(nome, 11.5f, cor = c.inkSecondary)
                Texto(valor, 14.5f, peso = 700, cor = cor, alinhar = TextAlign.Center)
            }
        }
    }
}

@Composable
fun ResumoDoPlano(sexo: String, idade: Int, alturaCm: Double, pesoKg: Double, atividade: String, objetivo: String, desejado: Double? = null) {
    val c = cores
    val m: Metas = remember(sexo, idade, alturaCm, pesoKg, atividade, objetivo) { calcularMetas(sexo, idade, alturaCm, pesoKg, atividade, objetivo) }
    val ritmo = quilosPorSemana(m.tdee, m.kcal)
    val tempo = if (desejado != null && objetivo != "maintain") tempoAte(abs(desejado - pesoKg), ritmo) else null
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp)) {
        Titulo("Sua meta diária", 14.5f)
        Row(Modifier.padding(top = 4.dp), Arrangement.spacedBy(6.dp)) {
            Texto(inteiro(m.kcal), 36f, Modifier.alignByBaseline(), peso = 700, altura = JUSTA, espaco = -0.03f)
            Texto("kcal por dia", 13.5f, Modifier.alignByBaseline(), peso = 500, cor = c.inkSecondary)
        }
        Texto(
            if (objetivo == "maintain") "É o que você gasta por dia, com a sua rotina e os treinos."
            else "Você gasta cerca de ${inteiro(m.tdee)} kcal por dia. Nesse ritmo, ${if (objetivo == "lose") "perde" else "ganha"} por volta de ${decimal(ritmo)} kg por semana" +
                (if (tempo != null && desejado != null) " e chega a ${decimal(desejado)} kg em $tempo." else "."),
            13.5f, Modifier.padding(top = 8.dp), cor = c.inkSecondary, altura = MEDIA,
        )
        Nutrientes(m.proteina, m.carbo, m.gordura, m.agua)
    }
}

@Composable
fun NotaDoPlano() = Texto(
    "São estimativas para adultos saudáveis. Em caso de gravidez, amamentação, doença ou transtorno alimentar, converse com um profissional de saúde antes de seguir.",
    12.5f, Modifier.padding(horizontal = 4.dp), cor = cores.inkSecondary, altura = MEDIA,
)

private val DIAS_DE_TREINO = (0..7).map { it to if (it == 0) "Nenhum" else "$it" }
private val SEXOS = listOf("female" to "Feminino", "male" to "Masculino")

/** IMC e calorias por dia para quem não tem conta. Nada é guardado. */
@Composable
fun Simulacao() {
    val loja = LocalLoja.current
    val c = cores
    var sexo by remember { mutableStateOf("") }
    var idade by remember { mutableStateOf("") }
    var altura by remember { mutableStateOf("") }
    var peso by remember { mutableStateOf("") }
    var objetivo by remember { mutableStateOf("maintain") }
    var rotina by remember { mutableStateOf("seated") }
    var dias by remember { mutableIntStateOf(3) }
    val anos = lerNumero(idade)?.toInt() ?: 0
    val cm = lerNumero(altura) ?: 0.0
    val kg = lerNumero(peso) ?: 0.0
    val idadeCerta = anos in IDADE_MINIMA..IDADE_MAXIMA
    val alturaCerta = cm in 100.0..250.0
    val pesoCerto = kg in 25.0..350.0
    val pronto = idadeCerta && alturaCerta && pesoCerto
    val impedido = if (pronto && objetivo == "lose") impedeEmagrecer(anos, cm, kg) else null
    val problema = when {
        idade.length > 1 && !idadeCerta -> "A simulação é para quem tem de $IDADE_MINIMA a $IDADE_MAXIMA anos."
        altura.length > 2 && !alturaCerta -> "Informe a altura em centímetros, como 176."
        peso.length > 2 && !pesoCerto -> "Informe o peso em quilos, como 78,4."
        else -> null
    }
    val fechar = fecharEsta()
    Folha(
        "Simular IMC e calorias", "Nada fica guardado",
        rodape = {
            Botao("Criar conta com estes dados") {
                loja.simulacao = Respostas(sex = sexo, height = altura, weight = peso, goal = if (impedido != null) "" else objetivo, routine = rotina, days = dias)
                fechar()
                loja.nav.abrir(Janela.Conta(Entrar.CriarConta))
            }
        },
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Segmentos(SEXOS, sexo, "Sexo biológico") { sexo = it }
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.Bottom) {
                CampoComNome("Idade", idade, { idade = it }, Modifier.weight(1f), "29", KeyboardType.Number, 3)
                CampoComNome("Altura (cm)", altura, { altura = it }, Modifier.weight(1f), "176", KeyboardType.Decimal, 6)
                CampoComNome("Peso (kg)", peso, { peso = it }, Modifier.weight(1f), "78,4", KeyboardType.Decimal, 6)
            }
            Erro(problema)
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                NomeDoCampo("Seu dia, fora do treino")
                Seletor(ROTINAS.map { it.valor to it.titulo }, rotina, "Seu dia, fora do treino") { rotina = it }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                NomeDoCampo("Dias de treino por semana", Modifier.weight(1f))
                Seletor(DIAS_DE_TREINO, dias, "Dias de treino por semana", Modifier.weight(0.7f)) { dias = it }
            }
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                NomeDoCampo("Objetivo para o peso")
                Segmentos(listOf("lose" to "Perder", "maintain" to "Manter", "gain" to "Ganhar"), objetivo, "Objetivo para o peso") { objetivo = it }
            }
            Column(Modifier.semantics { liveRegion = LiveRegionMode.Polite }, Arrangement.spacedBy(12.dp)) {
                if (pronto) {
                    MedidorImc(cm, kg, anos)
                    if (sexo.isEmpty()) {
                        Texto("Escolha o sexo biológico para ver as calorias.", 13.5f, cor = c.inkSecondary)
                    } else {
                        if (impedido != null) Texto("$impedido Mostramos as calorias para manter o peso.", 13.5f, cor = c.inkSecondary, altura = MEDIA)
                        ResumoDoPlano(sexo, anos, cm, kg, atividadeDe(rotina, dias), if (impedido != null) "maintain" else objetivo)
                    }
                    NotaDoPlano()
                } else if (problema == null) {
                    Texto("Preencha idade, altura e peso para ver o resultado.", 13.5f, cor = c.inkSecondary)
                }
            }
        }
    }
}

/** Dados da pessoa e objetivo. Muda a meta diária. */
@Composable
fun MeusDados() {
    val loja = LocalLoja.current
    val c = cores
    val p = remember { loja.perfil }
    val fechar = fecharEsta()
    val salvar = lembrarSalvar()
    var nome by remember { mutableStateOf(p.displayName) }
    var objetivo by remember { mutableStateOf(p.goalType) }
    var sexo by remember { mutableStateOf(p.sex) }
    var altura by remember { mutableStateOf(paraCampo(p.heightCm)) }
    var peso by remember { mutableStateOf(paraCampo(p.currentWeightKg)) }
    var desejado by remember { mutableStateOf(paraCampo(p.targetWeightKg ?: p.currentWeightKg)) }
    var nascimento by remember { mutableStateOf(LocalDate.parse(p.birthDate)) }
    var rotina by remember { mutableStateOf(p.dailyRoutine.orEmpty()) }
    var dias by remember { mutableIntStateOf(p.trainingDaysPerWeek ?: -1) }

    val idade = idadeEm(nascimento.toString())
    val cm = lerNumero(altura) ?: 0.0
    val kg = lerNumero(peso) ?: 0.0
    val alvo = lerNumero(desejado)
    val atividade = if (rotina.isNotEmpty() && dias >= 0) atividadeDe(rotina, dias) else p.activityLevel
    val problema = when {
        idade !in IDADE_MINIMA..IDADE_MAXIMA -> "Confira a data de nascimento: a idade vai de $IDADE_MINIMA a $IDADE_MAXIMA anos."
        cm !in 100.0..250.0 -> "Informe a altura em centímetros, como 176."
        kg !in 25.0..350.0 -> "Informe o peso em quilos, como 78,4."
        else -> (if (objetivo == "lose") impedeEmagrecer(idade, cm, kg) else null) ?: problemaDoPesoDesejado(objetivo, idade, cm, kg, alvo)
    }
    val m = calcularMetas(sexo, idade, if (cm > 0) cm else 175.0, if (kg > 0) kg else 75.0, atividade, objetivo)

    Folha(
        "Dados e objetivo", "Calculamos sua meta diária automaticamente",
        rodape = {
            Botao("Aplicar plano", fase = salvar.fase, trabalhando = "Calculando...", feito = "Plano aplicado", ligado = problema == null) {
                salvar.agora(fechar) {
                    val novo = p.copy(
                        displayName = nome.trim().ifEmpty { "Visitante" }, goalType = objetivo, sex = sexo, heightCm = cm, currentWeightKg = kg,
                        targetWeightKg = if (objetivo == "maintain") kg else alvo, birthDate = nascimento.toString(), age = idade, activityLevel = atividade,
                        dailyRoutine = rotina.ifEmpty { null }, trainingDaysPerWeek = dias.takeIf { it >= 0 }, onboardingCompleted = true,
                    )
                    val salvo = loja.mudarPerfil(novo, corpo(*camposDoPlano(novo)), recalcular = true)
                    if (salvo) loja.avisar("Plano nutricional atualizado")
                    salvo
                }
            }
        },
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            CampoComNome("Como prefere ser chamado", nome, { nome = it }, limite = 40)
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                NomeDoCampo("Objetivo")
                Segmentos(OBJETIVOS.map { it.valor to if (it.valor == "maintain") "Manter" else it.titulo }, objetivo, "Objetivo nutricional") { objetivo = it }
            }
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                NomeDoCampo("Sexo biológico")
                Segmentos(SEXOS.reversed(), sexo, "Sexo biológico para o cálculo") { sexo = it }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.Bottom) {
                CampoComNome("Altura (cm)", altura, { altura = it }, Modifier.weight(1f), tipo = KeyboardType.Decimal, limite = 6, altura = 46.dp)
                CampoComNome("Peso (kg)", peso, { peso = it }, Modifier.weight(1f), tipo = KeyboardType.Decimal, limite = 6, altura = 46.dp)
                CampoComNome("Meta (kg)", desejado, { desejado = it }, Modifier.weight(1f), tipo = KeyboardType.Decimal, limite = 6, altura = 46.dp, ligado = objetivo != "maintain")
            }
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                NomeDoCampo("Nascimento")
                CampoData("Nascimento", nascimento, ate = LocalDate.now(), altura = 46.dp) { nascimento = it }
            }
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                NomeDoCampo("Seu dia, fora do treino")
                Seletor((if (p.dailyRoutine == null) listOf("" to "Escolha") else emptyList()) + ROTINAS.map { it.valor to it.titulo }, rotina, "Seu dia, fora do treino") { rotina = it }
            }
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                NomeDoCampo("Dias de treino por semana")
                Seletor((if (p.trainingDaysPerWeek == null) listOf(-1 to "Escolha") else emptyList()) + DIAS_DE_TREINO, dias, "Dias de treino por semana") { dias = it }
            }
            Erro(problema)
            Column(Modifier.fillMaxWidth().fundo(c.accentSoft, 16).padding(14.dp), Arrangement.spacedBy(4.dp)) {
                Row {
                    Texto("Meta sugerida", 13f, Modifier.weight(1f).alignByBaseline(), peso = 600, cor = c.accent)
                    Texto("${inteiro(m.kcal)} kcal/dia", 20f, Modifier.alignByBaseline(), peso = 700, cor = c.accent)
                }
                Texto("Proteína ${m.proteina} g · Carbo ${m.carbo} g · Gordura ${m.gordura} g · Água ${inteiro(m.agua)} ml", 12.5f, cor = c.accent)
            }
        }
    }
}

/** O que a pessoa informa. As metas quem calcula é o servidor. */
fun camposDoPlano(p: Perfil): Array<Pair<String, Any?>> = listOfNotNull(
    "displayName" to p.displayName, "sex" to p.sex, "birthDate" to p.birthDate, "heightCm" to p.heightCm,
    "currentWeightKg" to p.currentWeightKg, "targetWeightKg" to p.targetWeightKg, "activityLevel" to p.activityLevel,
    p.dailyRoutine?.let { "dailyRoutine" to it }, p.trainingDaysPerWeek?.let { "trainingDaysPerWeek" to it },
    "goalType" to p.goalType, "onboardingCompleted" to true,
).toTypedArray()

/** Calorias, macros, água e fim de semana. */
@Composable
fun Metas() {
    val loja = LocalLoja.current
    val c = cores
    val fechar = fecharEsta()
    val salvar = lembrarSalvar()
    val p = remember { loja.perfil }
    var kcal by remember { mutableStateOf("${p.dailyKcalTarget}") }
    var emGramas by remember { mutableStateOf(false) }
    // O valor de verdade é sempre em gramas; a porcentagem é outra forma de escrever.
    var gramas by remember { mutableStateOf(listOf(p.proteinGTarget, p.carbsGTarget, p.fatGTarget).map { arredondar(it) }) }
    var partes by remember { mutableStateOf(partesDe(gramas)) }
    var textos by remember { mutableStateOf(partes.map { "$it" }) }
    var agua by remember { mutableStateOf("${p.waterMlTarget}") }
    var variar by remember { mutableStateOf(p.weekendKcalTarget != null) }
    var fimDeSemana by remember { mutableStateOf("${p.weekendKcalTarget ?: min(8000, p.dailyKcalTarget + 300)}") }
    var somar by remember { mutableStateOf(p.addExerciseToGoal) }
    val meta = lerNumero(kcal)?.let(::arredondar) ?: 0
    val metaFim = lerNumero(fimDeSemana)?.let(::arredondar) ?: 0
    val ml = lerNumero(agua)?.let(::arredondar) ?: 0

    fun pelasPartes(novaMeta: Int = meta) {
        gramas = partes.mapIndexed { i, parte -> max(if (i == 2) 15 else 20, arredondar(novaMeta * parte / 100.0 / CALORIAS[i])) }
    }
    fun mudarMeta(novo: String) {
        kcal = novo
        if (!emGramas) lerNumero(novo)?.let { pelasPartes(arredondar(it)) }
    }
    fun mudarMacro(i: Int, texto: String) {
        textos = textos.toMutableList().also { it[i] = texto }
        val n = lerNumero(texto)?.let(::arredondar) ?: return
        if (emGramas) {
            gramas = gramas.toMutableList().also { it[i] = n }
            partes = partesDe(gramas)
        } else {
            partes = partes.toMutableList().also { it[i] = n }
            pelasPartes()
        }
    }
    fun trocarUnidade(paraGramas: Boolean) {
        if (paraGramas == emGramas) return
        emGramas = paraGramas
        textos = (if (paraGramas) gramas else partes).map { "$it" }
    }
    val problema = when {
        meta !in 1000..8000 -> "A meta vai de 1.000 a 8.000 kcal."
        variar && metaFim !in 1000..8000 -> "A meta do fim de semana vai de 1.000 a 8.000 kcal."
        !emGramas && partes.sum() != 100 -> "Os três juntos precisam somar 100%."
        ml !in 500..10000 -> "A meta de água vai de 500 a 10.000 ml."
        else -> null
    }

    Folha(
        "Meta diária", "Calibre calorias, macros e rotina semanal",
        rodape = {
            Botao("Salvar metas", fase = salvar.fase, feito = "Metas salvas", ligado = problema == null) {
                salvar.agora(fechar) {
                    val fim = metaFim.takeIf { variar }
                    val salvo = loja.mudarPerfil(
                        loja.perfil.copy(
                            dailyKcalTarget = meta, weekendKcalTarget = fim, proteinGTarget = gramas[0].toDouble(), carbsGTarget = gramas[1].toDouble(),
                            fatGTarget = gramas[2].toDouble(), waterMlTarget = ml, addExerciseToGoal = somar,
                        ),
                        corpo(
                            "dailyKcalTarget" to meta, "weekendKcalTarget" to fim, "proteinGTarget" to gramas[0], "carbsGTarget" to gramas[1],
                            "fatGTarget" to gramas[2], "waterMlTarget" to ml, "addExerciseToGoal" to somar,
                        ),
                    )
                    if (salvo) loja.avisar("Meta diária atualizada", 2400)
                    salvo
                }
            }
        },
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            LadoALado(espaco = 10.dp, entreLinhas = 10.dp, fatia = 0.355f, alinhar = Alignment.Bottom) {
                CampoComNome(
                    if (variar) "Calorias base (seg–sex)" else "Meta de calorias (kcal)", kcal, ::mudarMeta, Modifier.fillMaxWidth(),
                    tipo = KeyboardType.Number, limite = 4, tamanho = 20f, peso = 700, altura = 50.dp,
                )
                BotaoCalmo("Recalcular", fundo = c.accentSoft, cor = c.accent, altura = 50.dp, tamanho = 13f, raio = 14, ligado = salvar.fase == Fase.Parado) {
                    loja.fazer {
                        if (loja.mudarPerfil(loja.perfil, corpo(), recalcular = true)) {
                            val novo = loja.perfil
                            kcal = "${novo.dailyKcalTarget}"
                            agua = "${novo.waterMlTarget}"
                            gramas = listOf(novo.proteinGTarget, novo.carbsGTarget, novo.fatGTarget).map { arredondar(it) }
                            partes = partesDe(gramas)
                            textos = (if (emGramas) gramas else partes).map { "$it" }
                            loja.avisar("Metas recalculadas automaticamente", 2400)
                        }
                    }
                }
            }
            val tom = if (meta <= 1700) c.signalExercise else if (meta >= 2900) c.mealBreakfast else c.accent
            Column(Modifier.fillMaxWidth().fundo(c.bgWell, 16).padding(horizontal = 14.dp, vertical = 10.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    Texto("1.200", 11.5f, cor = c.inkSecondary)
                    Texto(
                        "${inteiro(meta)} kcal · ${if (meta <= 1700) "Déficit focado" else if (meta >= 2900) "Superávit ativo" else "Faixa equilibrada"}",
                        11.5f, Modifier.weight(1f), peso = 600, cor = tom, alinhar = TextAlign.Center,
                    )
                    Texto("4.000", 11.5f, cor = c.inkSecondary)
                }
                Regua(meta.toDouble().coerceIn(1200.0, 4000.0), 1200.0, 4000.0, 50.0, "Ajuste deslizante da meta de calorias", "${inteiro(meta)} kcal", tom) { mudarMeta("${arredondar(it)}") }
            }
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Row {
                    Texto("Divisão de macros", 13.5f, Modifier.weight(1f), peso = 600)
                    Texto(
                        if (emGramas) "Total: ${inteiro(gramas[0] * 4 + gramas[1] * 4 + gramas[2] * 9)} kcal" else "Total: ${partes.sum()}%",
                        12f, peso = 600, cor = if (!emGramas && partes.sum() != 100) c.signalOver else c.inkSecondary,
                    )
                }
                Segmentos(listOf(false to "Porcentagem (%)", true to "Gramas (g)"), emGramas, "Unidade dos macronutrientes", aoMudar = ::trocarUnidade)
                val tons = listOf(c.macroProtein, c.macroCarb, c.macroFat)
                Row(Modifier.fillMaxWidth().height(8.dp).fundo(c.bgWell, Pilula), Arrangement.spacedBy(2.dp)) {
                    for (i in 0..2) Spacer(Modifier.weight(max(1, partes[i]).toFloat()).height(8.dp).fundo(tons[i], 0))
                }
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    for (i in 0..2) Column(Modifier.weight(1f)) {
                        CampoComNome(
                            "${MACROS[i]} (${if (emGramas) "g" else "%"})", textos[i], { mudarMacro(i, it) }, tipo = KeyboardType.Number,
                            limite = if (emGramas) 4 else 2, peso = 600, altura = 46.dp, cor = tons[i],
                        )
                        Texto(if (emGramas) "${partes[i]}%" else "${gramas[i]} g", 11.5f, Modifier.padding(start = 4.dp, top = 4.dp), cor = c.inkTertiary)
                    }
                }
            }
            Column(Modifier.fillMaxWidth().grupo().padding(14.dp)) {
                LinhaComChave("Variar no fim de semana", "Mais flexibilidade no sábado e domingo", variar) { variar = it }
                Desdobrar(variar) {
                    Column(Modifier.padding(top = 12.dp), Arrangement.spacedBy(8.dp)) {
                        Divisa()
                        CampoComNome("Meta de sábado e domingo (kcal)", fimDeSemana, { fimDeSemana = it }, tipo = KeyboardType.Number, limite = 4, peso = 600, altura = 46.dp, fundo = c.bgCanvas)
                        Texto(
                            buildAnnotatedString {
                                append("Média semanal equilibrada: ")
                                withStyle(trecho(c.inkPrimary, 700)) { append("${inteiro(arredondar((meta * 5 + metaFim * 2) / 7.0))} kcal/dia") }
                            },
                            12f, cor = c.inkSecondary,
                        )
                    }
                }
            }
            Column(Modifier.fillMaxWidth().grupo().padding(16.dp)) {
                LinhaComChave("Somar exercícios à meta", "O que você gasta no treino aumenta a meta do dia", somar) { somar = it }
            }
            CampoComNome("Meta de água (ml)", agua, { agua = it }, tipo = KeyboardType.Number, limite = 5, peso = 600, cor = c.signalWater)
            Erro(problema)
        }
    }
}

private val MACROS = listOf("Proteína", "Carbo", "Gordura")
private val CALORIAS = listOf(4, 4, 9)

private fun partesDe(gramas: List<Int>): List<Int> {
    val total = max(1, gramas[0] * 4 + gramas[1] * 4 + gramas[2] * 9).toDouble()
    val p = arredondar(gramas[0] * 4 / total * 100)
    val g = arredondar(gramas[2] * 9 / total * 100)
    return listOf(p, max(0, 100 - p - g), g)
}

@Composable
fun LinhaComChave(titulo: String, detalhe: String?, ligada: Boolean, modifier: Modifier = Modifier, aoMudar: (Boolean) -> Unit) = Row(
    modifier.fillMaxWidth(), Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
) {
    Column(Modifier.weight(1f)) {
        Texto(titulo, 14.5f, peso = 600)
        if (detalhe != null) Texto(detalhe, 12f, cor = cores.inkSecondary)
    }
    Chave(ligada, titulo, aoMudar = aoMudar)
}
