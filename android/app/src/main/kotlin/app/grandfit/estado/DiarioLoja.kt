package app.grandfit.estado

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.grandfit.dados.Alimento
import app.grandfit.dados.Copiados
import app.grandfit.dados.Diario
import app.grandfit.dados.DiasDoMes
import app.grandfit.dados.ExercicioFeito
import app.grandfit.dados.ItemRefeicao
import app.grandfit.dados.REFEICOES_INICIAIS
import app.grandfit.dados.RecusaApi
import app.grandfit.dados.Refeicao
import app.grandfit.dados.SemConexao
import app.grandfit.dados.arredondar
import app.grandfit.dados.comOrdem
import app.grandfit.dados.comPorcao
import app.grandfit.dados.corpo
import app.grandfit.dados.jsonCompleto
import app.grandfit.dados.novoId
import app.grandfit.dados.porcao
import app.grandfit.dados.quantos
import app.grandfit.dados.reordenadas
import app.grandfit.dados.semAlimentos
import app.grandfit.dados.semanaDe
import app.grandfit.dados.sequencia
import app.grandfit.dados.somado
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.encodeToJsonElement
import kotlinx.serialization.json.jsonObject
import java.time.LocalDate
import java.time.LocalTime
import kotlin.math.max

/** O dia na tela e tudo o que se registra nele. */
class DiarioLoja(private val loja: Loja) {
    var dia: LocalDate by mutableStateOf(LocalDate.now())
        private set
    var hoje by mutableStateOf(vazio(LocalDate.now(), REFEICOES_INICIAIS))
        private set
    var diasDoMes by mutableStateOf(emptySet<String>())
        private set

    /** Refeição que recebe o que for adicionado. */
    var alvoId by mutableStateOf("slot-lunch")
        private set
    val alvo: Refeicao
        get() = hoje.refeicoes.let { l -> l.firstOrNull { it.id == alvoId } ?: l.getOrNull(1) ?: l.first() }

    /** Todos os dias guardados neste aparelho. */
    val dias = HashMap<String, Diario>()
    private var ordem = REFEICOES_INICIAIS

    suspend fun abrir() {
        loja.arquivos.ler<List<Refeicao>>(ORDEM)?.takeIf { it.isNotEmpty() }?.let { ordem = it }
        loja.arquivos.ler<Diario>(arquivo(dia.toString()))?.let { dias[it.date] = it }
        mostrar(guardado(dia))
    }

    /** Os outros dias são lidos depois da primeira tela. */
    suspend fun abrirHistorico() {
        for (d in loja.arquivos.lerTodos<Diario>(PASTA)) dias.putIfAbsent(d.date, d)
        if (loja.conta == null || !loja.internet.ligada) mostrar(guardado(dia))
    }

    fun zerar() {
        dias.clear()
        ordem = REFEICOES_INICIAIS
        dia = LocalDate.now()
        diasDoMes = emptySet()
        hoje = vazio(dia, ordem)
    }

    private fun vazio(data: LocalDate, refeicoes: List<Refeicao>) =
        Diario(date = data.toString(), weekDays = semanaDe(data), meals = refeicoes).somado(loja.perfil)

    private fun registrados(): Set<String> = dias.values.filter { it.consumedKcal > 0 }.mapTo(HashSet()) { it.date }

    private fun guardado(data: LocalDate): Diario {
        val salvo = dias[data.toString()] ?: return vazio(data, ordem).comSemana(data)
        return salvo.copy(meals = comOrdem(salvo.meals, ordem)).somado(loja.perfil).comSemana(data)
    }

    private fun Diario.comSemana(data: LocalDate): Diario {
        val com = registrados()
        // O servidor conhece dias que este aparelho ainda não baixou.
        val doServidor = weekDays.filter { it.hasLogs && it.date != date }.map { it.date }
        return copy(
            weekDays = semanaDe(data, com + doServidor),
            streakDays = max(sequencia(com, data), if (date in com) streakDays else 0),
        )
    }

    /**
     * Troca o dia na tela. As refeições têm outro identificador depois de entrar na conta: a refeição
     * aberta e a escolhida para receber o alimento continuam sendo as mesmas.
     */
    private fun mostrar(novo: Diario) {
        val anteriores = hoje.meals
        val visiveis = novo.refeicoes
        fun mesma(id: String): String? {
            if (visiveis.any { it.id == id }) return id
            val tipo = anteriores.firstOrNull { it.id == id }?.slug
            return visiveis.firstOrNull { it.slug == tipo }?.id
        }
        for ((i, j) in loja.nav.janelas.withIndex()) {
            if (j is Janela.Refeicao) mesma(j.id)?.let { loja.nav.janelas[i] = Janela.Refeicao(it) }
        }
        alvoId = mesma(alvoId) ?: visiveis.getOrNull(1)?.id ?: visiveis.first().id
        hoje = novo
        ordem = novo.meals.semAlimentos()
    }

    suspend fun receber(novo: Diario) {
        dias[novo.date] = novo
        if (novo.date == dia.toString()) mostrar(novo)
        loja.arquivos.guardarLogo(arquivo(novo.date), novo)
        loja.arquivos.guardarLogo(ORDEM, ordem)
    }

    /** Soma de novo com o perfil atual. */
    suspend fun resomar() = mudar { it }

    private suspend fun mudar(como: (Diario) -> Diario) {
        val feito = como(hoje).somado(loja.perfil)
        dias[feito.date] = feito
        hoje = feito.comSemana(LocalDate.parse(feito.date))
        dias[feito.date] = hoje
        ordem = hoje.meals.semAlimentos()
        loja.progresso.refazer()
        loja.arquivos.guardarLogo(arquivo(feito.date), hoje)
        loja.arquivos.guardarLogo(ORDEM, ordem)
    }

    private suspend fun mudarItens(refeicaoId: String, como: (List<ItemRefeicao>) -> List<ItemRefeicao>) = mudar { d ->
        d.copy(meals = d.meals.map { if (it.id == refeicaoId) it.copy(entries = como(it.entries)) else it })
    }

    /** O dia virou com o app aberto. */
    suspend fun conferirData(antes: LocalDate) {
        if (dia == antes && antes != LocalDate.now()) escolher(LocalDate.now())
    }

    suspend fun escolher(data: LocalDate) {
        dia = data
        mostrar(guardado(data))
        if (loja.conta == null || !loja.internet.ligada) return
        try {
            loja.enviar()
            val marca = loja.fila.marca
            val remoto = loja.api.ler<Diario>("/diary?date=$data")
            if (dia != data) return
            if (loja.fila.pendentes > 0 || loja.fila.marca != marca) loja.buscarOutraVez() else receber(remoto)
        } catch (_: SemConexao) {
        } catch (_: RecusaApi) {
        }
    }

    suspend fun buscarMes(ano: Int, mes: Int) {
        val inicio = "%04d-%02d-".format(ano, mes)
        val locais = registrados().filterTo(HashSet()) { it.startsWith(inicio) }
        diasDoMes = locais
        if (loja.conta == null || !loja.internet.ligada) return
        try {
            diasDoMes = locais + loja.api.ler<DiasDoMes>("/diary/month-days?year=$ano&month=$mes").loggedDates
        } catch (_: SemConexao) {
        } catch (_: RecusaApi) {
        }
    }

    /* Refeições ---------------------------------------------------------------------------------- */

    fun mirar(refeicaoId: String) {
        alvoId = refeicaoId
    }

    fun abrirRefeicao(id: String) {
        mirar(id)
        loja.nav.abrir(Janela.Refeicao(id))
    }

    fun abrirBusca(refeicaoId: String) {
        mirar(refeicaoId)
        loja.nav.abrir(Tela.Busca(refeicaoId))
        loja.alimentos.aoAbrirBusca()
    }

    /** A lupa escolhe a refeição da hora. */
    fun abrirBuscaDaHora() {
        val hora = LocalTime.now().hour
        val tipo = if (hora < 11) "breakfast" else if (hora < 15) "lunch" else if (hora < 19) "snacks" else "dinner"
        val refeicoes = hoje.refeicoes
        abrirBusca((refeicoes.firstOrNull { it.slug == tipo } ?: refeicoes.first()).id)
    }

    private fun nomeDe(id: String) = hoje.meals.firstOrNull { it.id == id }?.name ?: "Refeição"

    /** Antes da primeira sincronização as refeições não têm o identificador do servidor: vai o tipo junto. */
    private fun referencia(id: String): Array<Pair<String, Any?>> =
        arrayOf("mealSlotId" to id, "mealSlug" to hoje.meals.firstOrNull { it.id == id }?.slug)

    suspend fun criarRefeicao(nome: String) {
        val limpo = nome.trim()
        if (limpo.isEmpty()) return
        val apagada = hoje.meals.firstOrNull { it.isArchived && it.name.equals(limpo, ignoreCase = true) }
        if (apagada != null) return trazerDeVolta(apagada.id)
        val id = novoId()
        mudar { d -> d.copy(meals = d.meals + Refeicao(id, "custom", limpo, d.meals.maxOf { it.sortOrder } + 1)) }
        loja.registrar("meal_slot.create", corpo("id" to id, "name" to limpo))
        loja.avisar("Refeição \"$limpo\" criada", 2400)
    }

    suspend fun renomearRefeicao(id: String, nome: String) {
        val limpo = nome.trim()
        if (limpo.isEmpty() || limpo == nomeDe(id)) return
        mudar { d -> d.copy(meals = d.meals.map { if (it.id == id) it.copy(name = limpo) else it }) }
        for ((data, d) in dias.toMap()) dias[data] = d.copy(meals = comOrdem(d.meals, ordem))
        loja.registrar("meal_slot.rename", corpo(*referencia(id), "name" to limpo))
        loja.avisar("Refeição renomeada para \"$limpo\"", 2400)
    }

    private suspend fun arquivar(id: String, apagada: Boolean) {
        mudar { d -> d.copy(meals = d.meals.map { if (it.id == id) it.copy(isArchived = apagada) else it }) }
        loja.registrar("meal_slot.archive", corpo(*referencia(id), "isArchived" to apagada))
    }

    suspend fun apagarRefeicao(id: String) {
        val refeicao = hoje.meals.firstOrNull { it.id == id } ?: return
        if (hoje.meals.count { !it.isArchived } < 2) return
        arquivar(id, true)
        loja.avisar(
            if (refeicao.entries.isEmpty()) "${refeicao.name} apagada"
            else "${refeicao.name} apagada. Neste dia ela continua, porque tem alimentos.",
            6000,
            "Desfazer",
        ) { loja.fazer { trazerDeVolta(id) } }
    }

    suspend fun trazerDeVolta(id: String) {
        arquivar(id, false)
        loja.avisar("${nomeDe(id)} voltou para o diário", 2400)
    }

    suspend fun ordenarRefeicoes(ids: List<String>) {
        mudar { d -> d.copy(meals = reordenadas(d.meals, ids)) }
        loja.registrar(
            "meal_slot.reorder",
            corpo("meals" to hoje.meals.map { corpo("mealSlotId" to it.id, "mealSlug" to it.slug) }),
        )
    }

    /* Alimentos ---------------------------------------------------------------------------------- */

    private suspend fun registrarItem(item: ItemRefeicao) {
        val dados = jsonCompleto.encodeToJsonElement(item).jsonObject
        loja.registrar(
            "diary_entry.create",
            JsonObject(dados + corpo("logDate" to dia.toString(), *referencia(item.mealSlotId), "foodId" to item.foodId)),
        )
    }

    suspend fun incluir(itens: List<ItemRefeicao>) {
        for ((refeicaoId, novos) in itens.groupBy { it.mealSlotId }) mudarItens(refeicaoId) { it + novos }
        for (item in itens) registrarItem(item)
    }

    suspend fun adicionar(
        alimento: Alimento,
        refeicaoId: String = alvo.id,
        gramas: Double? = null,
        medida: String? = null,
        quantidade: Double = 1.0,
        silencioso: Boolean = false,
    ) {
        val padrao = alimento.medidaPadrao
        val total = gramas ?: padrao?.amountInBase ?: 100.0
        val rotulo = medida ?: padrao?.label ?: "${arredondar(total)} ${alimento.baseUnit}"
        incluir(listOf(alimento.porcao(novoId(), refeicaoId, total, rotulo, quantidade)))
        if (!silencioso) loja.avisar("Adicionado em ${nomeDe(refeicaoId)}")
    }

    suspend fun adicionarVarios(alimentos: List<Alimento>, refeicaoId: String = alvo.id) {
        for (a in alimentos) adicionar(a, refeicaoId, silencioso = true)
        loja.nav.fecharTelas()
        loja.avisar(
            "${quantos(alimentos.size, "item adicionado", "itens adicionados")} em ${nomeDe(refeicaoId)}",
            2800,
        )
    }

    suspend fun mudarPorcao(item: ItemRefeicao, medida: String, quantidade: Double, gramas: Double) {
        mudarItens(item.mealSlotId) { l ->
            l.map { if (it.id == item.id) it.comPorcao(medida, quantidade, gramas) else it }
        }
        loja.avisar("Porção atualizada", 2200)
        loja.registrar(
            "diary_entry.update",
            corpo("id" to item.id, "servingLabel" to medida, "quantity" to quantidade, "gramsTotal" to gramas),
        )
    }

    suspend fun remover(item: ItemRefeicao) {
        mudarItens(item.mealSlotId) { l -> l.filterNot { it.id == item.id } }
        loja.registrar("diary_entry.delete", corpo("id" to item.id))
        loja.avisar("Removido de ${nomeDe(item.mealSlotId)}", 5000, "Desfazer") { loja.fazer { restaurar(item) } }
    }

    private suspend fun restaurar(item: ItemRefeicao) {
        mudarItens(item.mealSlotId) { it + item }
        loja.registrar("diary_entry.restore", corpo("id" to item.id))
        loja.avisar("Item restaurado", 2200)
    }

    suspend fun duplicar(item: ItemRefeicao) {
        incluir(listOf(item.copy(id = novoId())))
        loja.avisar("Item duplicado", 2200)
    }

    suspend fun copiarDeOntem(refeicaoId: String) {
        val ontem = LocalDate.parse(hoje.date).minusDays(1).toString()
        var copiados = 0
        if (loja.conta != null && loja.internet.ligada) {
            try {
                loja.enviar()
                copiados = loja.api.enviar<Copiados>(
                    "POST",
                    "/diary/copy-meal",
                    corpo(
                        "fromDate" to ontem, "fromMealSlotId" to refeicaoId,
                        "toDate" to hoje.date, "toMealSlotId" to refeicaoId,
                    ),
                ).copiedCount
                if (copiados > 0) escolher(dia)
                return avisarCopia(copiados)
            } catch (_: SemConexao) {
            } catch (_: RecusaApi) {
            }
        }
        val itens = dias[ontem]?.meals?.firstOrNull { it.id == refeicaoId }?.entries.orEmpty()
        incluir(itens.map { it.copy(id = novoId()) })
        avisarCopia(itens.size)
    }

    private fun avisarCopia(n: Int) = loja.avisar(
        if (n == 0) "Nenhum item registrado ontem nessa refeição"
        else "${quantos(n, "item copiado", "itens copiados")} de ontem",
    )

    /* Água e exercícios -------------------------------------------------------------------------- */

    suspend fun beber(ml: Int) {
        mudar { it.copy(waterMl = max(0, it.waterMl + ml)) }
        if (ml > 0) {
            loja.avisar("+$ml ml registrados", 4000, "Desfazer") { loja.fazer { beber(-ml) } }
        } else {
            loja.avisar("$ml ml ajustados", 4000)
        }
        loja.registrar("water.add", corpo("id" to novoId(), "logDate" to dia.toString(), "amountMl" to ml))
    }

    /** [kcal] vazio: calcula pela atividade, pelo tempo e pelo peso. */
    suspend fun registrarExercicio(nome: String, met: Double?, minutos: Int?, kcal: Int?) {
        val gastas = kcal ?: max(1, arredondar((met ?: 5.0) * loja.perfil.currentWeightKg * ((minutos ?: 30) / 60.0)))
        val feito = ExercicioFeito(novoId(), nome, minutos, gastas, if (kcal != null) "manual" else "met")
        mudar { it.copy(exercises = it.exercises + feito) }
        loja.avisar("$nome · $gastas kcal")
        loja.registrar(
            "exercise.add",
            corpo(
                "id" to feito.id, "logDate" to dia.toString(), "activityName" to nome,
                "metValue" to met, "durationMin" to minutos, "kcalBurned" to kcal,
            ),
        )
    }

    suspend fun removerExercicio(id: String) {
        mudar { d -> d.copy(exercises = d.exercises.filterNot { it.id == id }) }
        loja.registrar("exercise.delete", corpo("id" to id))
        loja.avisar("Exercício removido", 2200)
    }

    /** O treino concluído aparece no dia dele. O servidor já criou o registro. */
    suspend fun receberTreino(feito: ExercicioFeito, data: String) {
        if (data == hoje.date) {
            if (hoje.exercises.none { it.id == feito.id }) mudar { it.copy(exercises = it.exercises + feito) }
            return
        }
        val outro = dias[data] ?: return
        if (outro.exercises.any { it.id == feito.id }) return
        val novo = outro.copy(exercises = outro.exercises + feito).somado(loja.perfil)
        dias[data] = novo
        loja.arquivos.guardarLogo(arquivo(data), novo)
    }

    private companion object {
        const val PASTA = "dias"
        const val ORDEM = "refeicoes.json"
        fun arquivo(data: String) = "$PASTA/$data.json"
    }
}
