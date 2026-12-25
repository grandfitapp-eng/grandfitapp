package app.grandfit.ui.telas

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import app.grandfit.dados.IDADE_MAXIMA
import app.grandfit.dados.IDADE_MINIMA
import app.grandfit.dados.OBJETIVOS
import app.grandfit.dados.Pesagem
import app.grandfit.dados.ROTINAS
import app.grandfit.dados.Respostas
import app.grandfit.dados.atividadeDe
import app.grandfit.dados.corpo
import app.grandfit.dados.dataDeIso
import app.grandfit.dados.decimal
import app.grandfit.dados.idadeEm
import app.grandfit.dados.impedeEmagrecer
import app.grandfit.dados.isoDeData
import app.grandfit.dados.lerNumero
import app.grandfit.dados.mascaraData
import app.grandfit.dados.paraCampo
import app.grandfit.dados.pesosAdequados
import app.grandfit.dados.problemaDoPesoDesejado
import app.grandfit.estado.Loja
import app.grandfit.gerador.Apoio
import app.grandfit.gerador.Equipamento
import app.grandfit.gerador.Nivel
import app.grandfit.gerador.TEMPOS
import app.grandfit.ui.Barra
import app.grandfit.ui.Botao
import app.grandfit.ui.CURTA
import app.grandfit.ui.Campo
import app.grandfit.ui.Entrando
import app.grandfit.ui.Erro
import app.grandfit.ui.Escolhas
import app.grandfit.ui.EscolhasCurtas
import app.grandfit.ui.Etiqueta
import app.grandfit.ui.Fase
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.Opcao
import app.grandfit.ui.Pilula
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.cores
import app.grandfit.ui.janelas.MedidorImc
import app.grandfit.ui.janelas.NotaDoPlano
import app.grandfit.ui.janelas.ResumoDoPlano
import app.grandfit.ui.janelas.camposDoPlano
import app.grandfit.ui.trecho
import java.time.LocalDate

private enum class Passo(val titulo: String) {
    Sobre("Sobre você"),
    Corpo("Sua altura e seu peso"),
    Objetivo("O que você quer agora?"),
    PesoDesejado("Que peso você quer alcançar?"),
    Rotina("Como é o seu dia, fora do treino?"),
    Dias("Quantos dias por semana você quer treinar?"),
    Experiencia("Como é o seu treino?"),
    Lugar("Onde você treina?"),
    Resultado("Seu plano está pronto"),
}

private val EQUIPAMENTOS_DE_CASA = Equipamento.entries - Equipamento.Corpo

/** Sem rascunho, aproveita o que a pessoa já informou, nunca números de exemplo. */
private fun comeco(loja: Loja): Respostas {
    val p = loja.perfil
    val t = loja.treino.preferencias
    val base = Respostas(
        name = if (p.displayName == "Visitante") loja.conta?.displayName.orEmpty() else p.displayName,
        routine = p.dailyRoutine.orEmpty(), days = p.trainingDaysPerWeek, level = t.trainingLevel.orEmpty(), minutes = t.trainingMinutes ?: 45,
        place = if ("gym" in t.availableAccessories) "gym" else "",
        equipment = t.availableEquipment.filter { it != "bodyweight" }, accessories = t.availableAccessories.filter { it != "gym" },
    )
    if (p.onboardingCompleted) {
        return base.copy(
            birth = dataDeIso(p.birthDate), sex = p.sex, height = paraCampo(p.heightCm), weight = paraCampo(p.currentWeightKg),
            goal = p.goalType, target = paraCampo(p.targetWeightKg),
        )
    }
    val s = loja.simulacao ?: return base
    return base.copy(sex = s.sex, height = s.height, weight = s.weight, goal = s.goal, routine = s.routine, days = s.days)
}

/** Uma pergunta por vez, com rascunho guardado a cada resposta. */
@Composable
fun Configuracao() {
    val loja = LocalLoja.current
    var inicio by remember { mutableStateOf<Respostas?>(null) }
    LaunchedEffect(Unit) { inicio = loja.arquivos.ler<Respostas>(Loja.RESPOSTAS) ?: comeco(loja) }
    inicio?.let { Perguntas(it) }
}

@Composable
private fun Perguntas(inicio: Respostas) {
    val loja = LocalLoja.current
    val c = cores
    var a by remember { mutableStateOf(inicio) }
    var erros by remember { mutableStateOf(emptyMap<String, String>()) }
    var fase by remember { mutableStateOf(Fase.Parado) }
    LaunchedEffect(a) { if (a !== inicio && fase == Fase.Parado) loja.arquivos.guardar(Loja.RESPOSTAS, a) }

    val passo = Passo.entries.getOrElse(a.passo) { Passo.Sobre }
    val passos = Passo.entries.filter {
        when (it) {
            Passo.PesoDesejado -> a.goal != "maintain"
            Passo.Experiencia, Passo.Lugar -> a.days != 0
            else -> true
        }
    }
    val posicao = passos.indexOf(passo).coerceAtLeast(0)
    val altura = lerNumero(a.height)?.takeIf { it in 100.0..250.0 }
    val peso = lerNumero(a.weight)?.takeIf { it in 25.0..350.0 }
    val desejado = lerNumero(a.target)
    val nascimento = isoDeData(a.birth)
    val idade = nascimento?.let { idadeEm(it) }
    val impedido = if (idade != null && altura != null && peso != null) impedeEmagrecer(idade, altura, peso) else null

    fun conferir(qual: Passo): Map<String, String> = buildMap {
        when (qual) {
            Passo.Sobre -> {
                if (a.name.isBlank()) put("name", "Escreva como quer ser chamado.")
                if (idade == null) put("birth", "Escreva a data completa, como 15/04/1997.")
                else if (idade < IDADE_MINIMA) put("birth", "O GrandFit é para quem tem $IDADE_MINIMA anos ou mais.")
                else if (idade > IDADE_MAXIMA) put("birth", "Confira o ano de nascimento.")
                if (a.sex.isEmpty()) put("sex", "Escolha uma opção. O gasto de calorias muda com o sexo biológico.")
            }
            Passo.Corpo -> {
                if (altura == null) put("height", "Informe a altura em centímetros, como 176.")
                if (peso == null) put("weight", "Informe o peso em quilos, como 78,4.")
            }
            Passo.Objetivo -> if (a.goal.isEmpty() || a.goal == "lose" && impedido != null) put("goal", "Escolha uma opção para continuar.")
            Passo.PesoDesejado -> if (idade != null && altura != null && peso != null && a.goal.isNotEmpty()) {
                problemaDoPesoDesejado(a.goal, idade, altura, peso, desejado)?.let { put("target", it) }
            }
            Passo.Rotina -> if (a.routine.isEmpty()) put("routine", "Escolha a opção mais parecida com o seu dia.")
            Passo.Dias -> if (a.days == null) put("days", "Escolha quantos dias. Pode ser nenhum.")
            Passo.Experiencia -> if (a.level.isEmpty()) put("level", "Escolha sua experiência para continuar.")
            Passo.Lugar -> if (a.place.isEmpty()) put("place", "Escolha onde você treina.")
            Passo.Resultado -> Unit
        }
    }

    fun ir(para: Passo) {
        a = a.copy(passo = para.ordinal)
        erros = emptyMap()
    }

    fun terminar() {
        // Um rascunho antigo pode ter um passo incompleto: volta para ele.
        val pendente = passos.firstOrNull { conferir(it).isNotEmpty() }
        if (pendente != null) {
            ir(pendente)
            erros = conferir(pendente)
            return
        }
        val dias = a.days ?: return
        if (nascimento == null || idade == null || altura == null || peso == null) return
        fase = Fase.Trabalhando
        loja.fazer {
            val novo = loja.perfil.copy(
                displayName = a.name.trim(), sex = a.sex, birthDate = nascimento, age = idade, heightCm = altura, currentWeightKg = peso,
                targetWeightKg = if (a.goal == "maintain") peso else desejado, goalType = a.goal, dailyRoutine = a.routine,
                trainingDaysPerWeek = dias, activityLevel = atividadeDe(a.routine, dias), onboardingCompleted = true,
            )
            if (!loja.mudarPerfil(novo, corpo(*camposDoPlano(novo)), recalcular = true)) {
                fase = Fase.Parado
                return@fazer
            }
            if (dias > 0) {
                val academia = a.place == "gym"
                val t = loja.treino.preferencias
                val novas = t.copy(
                    trainingLevel = a.level, trainingMinutes = a.minutes,
                    trainingGoal = t.trainingGoal ?: if (a.goal == "gain") "muscle" else "health",
                    availableEquipment = listOf("bodyweight") + if (academia) EQUIPAMENTOS_DE_CASA.map { it.id } else a.equipment,
                    availableAccessories = if (academia) listOf("gym") else a.accessories,
                )
                loja.treino.mudarPreferencias(
                    novas,
                    corpo(
                        "trainingLevel" to novas.trainingLevel, "trainingMinutes" to novas.trainingMinutes, "trainingGoal" to novas.trainingGoal,
                        "availableEquipment" to novas.availableEquipment, "availableAccessories" to novas.availableAccessories,
                    ),
                )
            }
            // O primeiro ponto do gráfico de peso.
            if (loja.progresso.pesagens.isEmpty()) loja.progresso.registrarPeso(Pesagem("", LocalDate.now().toString(), peso))
            loja.arquivos.apagar(Loja.RESPOSTAS)
            loja.simulacao = null
            loja.terminarConfiguracao(true)
            loja.avisar("Plano salvo na sua conta")
        }
    }

    fun continuar() {
        if (passo == Passo.Resultado) return terminar()
        erros = conferir(passo)
        if (erros.isEmpty()) ir(passos[posicao + 1])
    }

    BackHandler { if (posicao > 0) ir(passos[posicao - 1]) else loja.terminarConfiguracao(false) }

    Column(
        Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().imePadding(), horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Column(Modifier.widthIn(max = 430.dp).weight(1f).padding(horizontal = 16.dp)) {
            Row(Modifier.fillMaxWidth().padding(top = 8.dp), Arrangement.SpaceBetween, Alignment.CenterVertically) {
                if (posicao > 0) Pilula("Voltar", icone = Icones.arrowLeftBold, tamanhoIcone = 14, cor = c.inkSecondary, tamanho = 14.5f, lados = 0.dp) { ir(passos[posicao - 1]) } else Box(Modifier)
                Pilula("Continuar depois", cor = c.inkSecondary, tamanho = 14.5f, lados = 0.dp) { loja.terminarConfiguracao(false) }
            }
            Barra((posicao + 1f) / passos.size, c.accent, Modifier.padding(top = 6.dp))
            key(passo) {
                Column(Modifier.weight(1f).verticalScroll(rememberScrollState())) {
                    Entrando {
                        Column(Modifier.fillMaxWidth().padding(vertical = 20.dp), Arrangement.spacedBy(20.dp)) {
                            Column(Modifier.semantics(true) { liveRegion = LiveRegionMode.Polite }) {
                                Texto("Passo ${posicao + 1} de ${passos.size}", 13f, peso = 600, cor = c.accent)
                                Titulo(passo.titulo, 25f, Modifier.padding(top = 2.dp), peso = 700, altura = CURTA, espaco = -0.025f)
                            }
                            when (passo) {
                                Passo.Sobre -> {
                                    Pergunta("Como quer ser chamado", a.name, "Seu nome", KeyboardType.Text, erros["name"], 40) { a = a.copy(name = it); erros = erros - "name" }
                                    Pergunta("Data de nascimento", a.birth, "dd/mm/aaaa", KeyboardType.Number, erros["birth"]) { a = a.copy(birth = mascaraData(it)); erros = erros - "birth" }
                                    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                        Texto("Sexo biológico", 14f, peso = 600)
                                        Segmentos(listOf("female" to "Feminino", "male" to "Masculino"), a.sex, "Sexo biológico") { a = a.copy(sex = it); erros = erros - "sex" }
                                        Erro(erros["sex"])
                                    }
                                }
                                Passo.Corpo -> {
                                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                                        Pergunta("Altura (cm)", a.height, "176", KeyboardType.Decimal, erros["height"], modifier = Modifier.weight(1f)) { a = a.copy(height = it); erros = erros - "height" }
                                        Pergunta("Peso (kg)", a.weight, "78,4", KeyboardType.Decimal, erros["weight"], modifier = Modifier.weight(1f)) { a = a.copy(weight = it); erros = erros - "weight" }
                                    }
                                    if (altura != null && peso != null && idade != null) MedidorImc(altura, peso, idade)
                                }
                                Passo.Objetivo -> {
                                    Column {
                                        Escolhas(
                                            OBJETIVOS.map { Opcao(it.valor, it.titulo, it.detalhe, it.valor != "lose" || impedido == null) },
                                            a.goal.takeIf { it != "lose" || impedido == null },
                                        ) { a = a.copy(goal = it); erros = emptyMap() }
                                        Erro(erros["goal"], Modifier.padding(top = 6.dp))
                                    }
                                    if (impedido != null) Texto(impedido, 13.5f, cor = c.inkSecondary, altura = MEDIA)
                                }
                                Passo.PesoDesejado -> {
                                    Pergunta("Peso desejado (kg)", a.target, if (a.goal == "gain") "82" else "72", KeyboardType.Decimal, erros["target"]) { a = a.copy(target = it); erros = erros - "target" }
                                    if (peso != null && altura != null && idade != null) {
                                        val adequado = pesosAdequados(altura, idade)
                                        Texto(
                                            "Hoje você pesa ${decimal(peso)} kg." +
                                                adequado?.let { " Para a sua altura, o peso adequado vai de ${decimal(it.start)} a ${decimal(it.endInclusive)} kg." }.orEmpty(),
                                            13.5f, cor = c.inkSecondary, altura = MEDIA,
                                        )
                                    }
                                }
                                Passo.Rotina -> Column {
                                    Escolhas(ROTINAS.map { Opcao(it.valor, it.titulo, it.detalhe) }, a.routine) { a = a.copy(routine = it); erros = emptyMap() }
                                    Erro(erros["routine"], Modifier.padding(top = 6.dp))
                                }
                                Passo.Dias -> {
                                    Column {
                                        EscolhasCurtas((0..7).map { Opcao(it, if (it == 0) "Nenhum" else "$it") }, a.days) { a = a.copy(days = it); erros = emptyMap() }
                                        Erro(erros["days"], Modifier.padding(top = 6.dp))
                                    }
                                    Texto("Pense numa semana comum. Vira sua meta de treinos na aba Treino e entra na conta das calorias.", 13.5f, cor = c.inkSecondary, altura = MEDIA)
                                }
                                Passo.Experiencia -> {
                                    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                        Titulo("Sua experiência", 14f)
                                        Escolhas(Nivel.entries.map { Opcao(it.id, it.nome, it.detalhe) }, a.level) { a = a.copy(level = it); erros = emptyMap() }
                                        Erro(erros["level"])
                                    }
                                    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                        Titulo("Minutos por treino", 14f)
                                        Segmentos(TEMPOS.map { it to "$it" }, a.minutes, "Minutos por treino") { a = a.copy(minutes = it) }
                                    }
                                }
                                Passo.Lugar -> {
                                    Column {
                                        Escolhas(
                                            listOf(
                                                Opcao("gym", "Academia completa", "Máquinas, barras, halteres e polias"),
                                                Opcao("other", "Em casa ou outro lugar", "Só com o corpo ou com o que você tiver"),
                                            ),
                                            a.place,
                                        ) { a = a.copy(place = it); erros = emptyMap() }
                                        Erro(erros["place"], Modifier.padding(top = 6.dp))
                                    }
                                    if (a.place == "other") Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                        Texto(
                                            buildAnnotatedString {
                                                append("O que você tem? ")
                                                withStyle(trecho(c.inkSecondary, 400)) { append("Pode ser nada.") }
                                            },
                                            14f, peso = 600,
                                        )
                                        Marcar(EQUIPAMENTOS_DE_CASA.map { it.id to it.nome }, a.equipment) { a = a.copy(equipment = it) }
                                        Titulo("E de apoio?", 14f, Modifier.padding(top = 8.dp))
                                        Marcar((Apoio.entries - Apoio.Academia).map { it.id to it.nome }, a.accessories) { a = a.copy(accessories = it) }
                                    }
                                }
                                Passo.Resultado -> {
                                    val dias = a.days
                                    if (altura != null && peso != null && idade != null && dias != null && a.goal.isNotEmpty() && a.routine.isNotEmpty() && a.sex.isNotEmpty()) {
                                        ResumoDoPlano(a.sex, idade, altura, peso, atividadeDe(a.routine, dias), a.goal, desejado)
                                        MedidorImc(altura, peso, idade)
                                    }
                                    Texto("Você pode mudar tudo depois em Perfil.", 13.5f, Modifier.padding(horizontal = 4.dp), altura = MEDIA)
                                    NotaDoPlano()
                                }
                            }
                        }
                    }
                }
            }
            Botao(if (passo == Passo.Resultado) "Salvar e começar" else "Continuar", Modifier.padding(vertical = 12.dp), fase, aoTocar = ::continuar)
        }
    }
}

@Composable
private fun Pergunta(nome: String, valor: String, dica: String, tipo: KeyboardType, erro: String?, limite: Int = 10, modifier: Modifier = Modifier, aoMudar: (String) -> Unit) =
    Column(modifier, Arrangement.spacedBy(6.dp)) {
        Texto(nome, 14f, peso = 600)
        Campo(valor, aoMudar, nome, dica = dica, tipo = tipo, limite = limite, tamanho = 17f, altura = 52.dp, raio = 14, erro = erro != null)
        Erro(erro)
    }

/** Várias opções ao mesmo tempo. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun Marcar(opcoes: List<Pair<String, String>>, marcadas: List<String>, aoMudar: (List<String>) -> Unit) =
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        for ((id, nome) in opcoes) {
            val sim = id in marcadas
            Etiqueta(nome, sim, comVisto = true, tamanho = 14f) { aoMudar(if (sim) marcadas - id else marcadas + id) }
        }
    }
