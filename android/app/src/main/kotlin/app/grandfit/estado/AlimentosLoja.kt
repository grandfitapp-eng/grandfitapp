package app.grandfit.estado

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.grandfit.dados.Alimento
import app.grandfit.dados.ItemReceita
import app.grandfit.dados.ItemRefeicao
import app.grandfit.dados.Medida
import app.grandfit.dados.PaginaAlimentos
import app.grandfit.dados.RecusaApi
import app.grandfit.dados.Receita
import app.grandfit.dados.SemConexao
import app.grandfit.dados.arredondar
import app.grandfit.dados.corpo
import app.grandfit.dados.novoId
import app.grandfit.dados.porcao
import app.grandfit.dados.semAcento
import app.grandfit.dados.umaCasa
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.net.URLEncoder
import kotlin.math.max

enum class Filtro(val id: String, val nome: String) {
    Todos("all", "Todos"),
    Recentes("recent", "Recentes"),
    Frequentes("frequent", "Mais usados"),
    Favoritos("favorites", "Favoritos"),
    Receitas("recipes", "Receitas"),
}

data class ReceitaNova(
    val combo: Boolean,
    val nome: String,
    val rende: Double,
    val itens: List<Pair<Alimento, Double>>,
)

/** Busca, favoritos, alimentos próprios e receitas. */
class AlimentosLoja(private val loja: Loja) {
    private val conhecidos = LinkedHashMap<String, Alimento>()
    var resultados by mutableStateOf(emptyList<Alimento>())
        private set
    var buscando by mutableStateOf(false)
        private set
    var texto by mutableStateOf("")
        private set
    var filtro by mutableStateOf(Filtro.Todos)
        private set
    var recentes by mutableStateOf(emptyList<String>())
        private set
    var receitas by mutableStateOf(emptyList<Receita>())
        private set
    private var espera: Job? = null

    suspend fun abrir() {
        loja.arquivos.ler<List<Alimento>>(GUARDADOS)?.forEach { conhecidos[it.id] = it }
        if (conhecidos.isEmpty()) iniciais().forEach { conhecidos[it.id] = it }
        receitas = loja.arquivos.ler<List<Receita>>(RECEITAS).orEmpty()
        recentes = loja.arquivos.ler<List<String>>(TERMOS).orEmpty()
        resultados = locais()
    }

    private suspend fun iniciais(): List<Alimento> = loja.treino.semente("alimentos.json")

    suspend fun zerar() {
        conhecidos.clear()
        receitas = emptyList()
        recentes = emptyList()
        texto = ""
        filtro = Filtro.Todos
        abrir()
    }

    suspend fun receber(novas: List<Receita>, alimentos: List<Alimento>) {
        receitas = novas
        loja.arquivos.guardarLogo(RECEITAS, novas)
        juntar(alimentos)
        if (texto.isBlank()) resultados = locais()
    }

    private suspend fun juntar(novos: List<Alimento>) {
        if (novos.isEmpty()) return
        for (a in novos) conhecidos[a.id] = a
        // O alimento da tabela, com o número do servidor, substitui o que veio dentro do app.
        val daTabela = novos.mapTo(HashSet()) { semAcento(it.name) }
        conhecidos.values.removeAll { it.id.startsWith("local-taco") && semAcento(it.name) in daTabela }
        loja.arquivos.guardarLogo(GUARDADOS, conhecidos.values.toList().takeLast(LIMITE))
    }

    fun aoAbrirBusca() {
        texto = ""
        filtro = Filtro.Todos
        buscarAgora()
    }

    fun escrever(novo: String) {
        texto = novo
        resultados = locais() // aparece na hora; o servidor completa depois
        espera?.cancel()
        espera = loja.escopo.launch {
            delay(180)
            buscar()
        }
    }

    fun filtrar(novo: Filtro) {
        filtro = novo
        buscarAgora()
    }

    private fun buscarAgora() {
        resultados = locais()
        espera?.cancel()
        espera = loja.escopo.launch { buscar() }
    }

    private fun locais(): List<Alimento> {
        val alvo = semAcento(texto)
        val achados = conhecidos.values.filter { a ->
            (filtro != Filtro.Favoritos || a.isFavorite) &&
                (alvo.isEmpty() || alvo in semAcento(a.name) || alvo in semAcento(a.brand.orEmpty()) || a.barcode.orEmpty().contains(alvo))
        }
        if (filtro != Filtro.Recentes) return achados
        val usados = loja.diario.dias.values
            .flatMap { d -> d.meals.filter { it.id == loja.diario.alvo.id }.flatMap { it.entries } }
            .mapTo(HashSet()) { semAcento(it.foodName) }
        return achados.sortedByDescending { semAcento(it.name) in usados }
    }

    /** Sugestões para montar uma receita, do que já está neste aparelho. */
    fun ingredientes(texto: String): List<Alimento> {
        val alvo = semAcento(texto.trim())
        return conhecidos.values.asSequence().filter { alvo.isEmpty() || alvo in semAcento(it.name) }.take(6).toList()
    }

    private suspend fun buscar() {
        val pedido = texto
        val escopoAtual = filtro
        if (pedido.trim().length >= 2) lembrar(pedido.trim())
        if (escopoAtual == Filtro.Receitas) {
            resultados = emptyList()
            return
        }
        if (!loja.internet.ligada) return
        buscando = true
        try {
            val busca = semAcento(pedido)
            val caminho = when (escopoAtual) {
                Filtro.Favoritos -> "/foods/favorites"
                Filtro.Recentes -> "/foods/recent?mealSlotId=${loja.diario.alvo.id}"
                Filtro.Frequentes -> "/foods/frequent"
                else -> null
            }
            val achados = if (caminho != null) {
                loja.api.ler<List<Alimento>>(caminho).also { juntar(it) }.filter { busca.isEmpty() || busca in semAcento(it.name) }
            } else {
                val termo = URLEncoder.encode(pedido, "UTF-8")
                val dados = loja.api.ler<PaginaAlimentos>("/foods/search?q=$termo&filter=all&page=1&pageSize=30").data
                // O servidor não conhece os alimentos ainda não enviados.
                val vindos = dados.mapTo(HashSet()) { it.id }
                val meus = locais().filter { it.source in PROPRIOS && it.id !in vindos }
                juntar(dados)
                meus + dados
            }
            if (texto == pedido && filtro == escopoAtual) resultados = achados
        } catch (_: SemConexao) {
        } catch (_: RecusaApi) {
        } finally {
            buscando = false
        }
    }

    private suspend fun lembrar(termo: String) {
        recentes = (listOf(termo) + recentes.filterNot { it.equals(termo, ignoreCase = true) }).take(6)
        loja.arquivos.guardarLogo(TERMOS, recentes)
    }

    fun repetirBusca(termo: String) {
        texto = termo
        buscarAgora()
    }

    /** Nulo quando ninguém conhece o código. */
    suspend fun porCodigo(codigo: String): Alimento? {
        val limpo = codigo.filter(Char::isDigit)
        if (limpo.length < 8) return null
        if (loja.internet.ligada) {
            try {
                return loja.api.ler<Alimento>("/foods/barcode/$limpo").also { juntar(listOf(it)) }
            } catch (_: SemConexao) {
            } catch (_: RecusaApi) {
            }
        }
        return conhecidos.values.firstOrNull { it.barcode == limpo }
    }

    suspend fun favoritar(alimento: Alimento) {
        val novo = alimento.copy(isFavorite = !alimento.isFavorite)
        juntar(listOf(novo))
        resultados = resultados.map { if (it.id == novo.id) novo else it }
        if (!alimento.soDoAparelho) {
            loja.registrar("food.favorite", corpo("id" to alimento.id, "isFavorite" to novo.isFavorite))
        }
    }

    suspend fun avisarErro(alimento: Alimento, motivo: String) {
        if (!alimento.soDoAparelho) loja.registrar("food.report", corpo("id" to alimento.id, "reason" to motivo))
        loja.avisar("Obrigado! Revisaremos os dados nutricionais.", 3200)
    }

    /** Valores por porção. [refeicaoId] vazio: só cria, sem adicionar ao diário. */
    suspend fun criarAlimento(
        nome: String, marca: String, codigo: String, unidade: String, medida: String, gramas: Double,
        kcal: Double, proteina: Double, carbo: Double, gordura: Double, compartilhar: Boolean, refeicaoId: String?,
    ) {
        val porCem = 100 / max(gramas, 1.0)
        val rotulo = medida.trim().ifEmpty { "${arredondar(gramas)} $unidade" }
        val criado = Alimento(
            id = novoId(),
            source = if (compartilhar) "community" else "private",
            barcode = codigo.trim().ifEmpty { null },
            name = nome.trim(),
            brand = marca.trim().ifEmpty { null },
            category = "Personalizado",
            baseUnit = unidade,
            kcalPer100 = umaCasa(kcal * porCem),
            proteinPer100 = umaCasa(proteina * porCem),
            carbsPer100 = umaCasa(carbo * porCem),
            fatPer100 = umaCasa(gordura * porCem),
            servings = listOf(Medida(novoId(), rotulo, gramas, true)),
        )
        loja.registrar(
            "food.create",
            corpo(
                "id" to criado.id, "name" to criado.name, "brand" to criado.brand, "barcode" to criado.barcode,
                "baseUnit" to unidade, "servingLabel" to rotulo, "servingGrams" to gramas, "kcalPerServing" to kcal,
                "proteinPerServing" to proteina, "carbsPerServing" to carbo, "fatPerServing" to gordura,
                "shareWithCommunity" to compartilhar,
            ),
        )
        juntar(listOf(criado))
        if (refeicaoId != null) loja.diario.adicionar(criado, refeicaoId, gramas, rotulo)
        loja.nav.irPara(Aba.Diario)
    }

    /** Os alimentos que vêm no app não existem na conta: a receita usa uma cópia própria. */
    private suspend fun daConta(alimento: Alimento): Alimento {
        if (!alimento.soDoAparelho) return alimento
        conhecidos.values.firstOrNull {
            it.source == "private" && it.name == alimento.name && it.kcalPer100 == alimento.kcalPer100
        }?.let { return it }
        val copia = alimento.copy(id = novoId(), source = "private", isVerified = false)
        loja.registrar(
            "food.create",
            corpo(
                "id" to copia.id, "name" to copia.name, "brand" to copia.brand, "baseUnit" to copia.baseUnit,
                "servingLabel" to "100 ${copia.baseUnit}", "servingGrams" to 100, "kcalPerServing" to copia.kcalPer100,
                "proteinPerServing" to copia.proteinPer100, "carbsPerServing" to copia.carbsPer100,
                "fatPerServing" to copia.fatPer100, "fiberPerServing" to copia.fiberPer100,
                "sodiumMgPerServing" to copia.sodiumMgPer100,
            ),
        )
        juntar(listOf(copia))
        return copia
    }

    suspend fun criarReceita(nova: ReceitaNova, refeicaoId: String?) {
        val itens = nova.itens.map { (a, gramas) -> daConta(a) to gramas }.map { (a, gramas) ->
            val p = a.porcao("", "", gramas, "", 1.0)
            ItemReceita(novoId(), a.id, a.name, gramas, p.kcal, p.proteinG, p.carbsG, p.fatG)
        }
        val rende = max(0.1, nova.rende)
        val salva = Receita(
            id = novoId(),
            kind = if (nova.combo) "combo" else "recipe",
            name = nova.nome.trim(),
            servingsYield = rende,
            totalGrams = umaCasa(itens.sumOf { it.gramsTotal }),
            kcalPerServing = umaCasa(itens.sumOf { it.kcal } / rende),
            proteinPerServing = umaCasa(itens.sumOf { it.proteinG } / rende),
            carbsPerServing = umaCasa(itens.sumOf { it.carbsG } / rende),
            fatPerServing = umaCasa(itens.sumOf { it.fatG } / rende),
            items = itens,
        )
        loja.registrar(
            "recipe.create",
            corpo(
                "id" to salva.id, "kind" to salva.kind, "name" to salva.name, "servingsYield" to rende,
                "items" to itens.map { corpo("foodId" to it.foodId, "gramsTotal" to it.gramsTotal) },
            ),
        )
        receitas = listOf(salva) + receitas
        loja.arquivos.guardarLogo(RECEITAS, receitas)
        if (refeicaoId != null) lancar(salva, refeicaoId)
        loja.nav.irPara(Aba.Diario)
    }

    /** Um combo entra item por item; uma receita, como um prato só. */
    suspend fun lancar(receita: Receita, refeicaoId: String = loja.diario.alvo.id, porcoes: Double = 1.0) {
        val itens = if (receita.kind == "combo") {
            receita.items.map {
                ItemRefeicao(
                    novoId(), refeicaoId, it.foodId, it.foodName, "${arredondar(it.gramsTotal * porcoes)} g", porcoes,
                    it.gramsTotal * porcoes, umaCasa(it.kcal * porcoes), umaCasa(it.proteinG * porcoes),
                    umaCasa(it.carbsG * porcoes), umaCasa(it.fatG * porcoes),
                )
            }
        } else {
            val gramas = arredondar(receita.totalGrams / max(0.1, receita.servingsYield) * porcoes)
            listOf(
                ItemRefeicao(
                    novoId(), refeicaoId, null, receita.name, "1 porção ($gramas g)", porcoes, max(1, gramas).toDouble(),
                    umaCasa(receita.kcalPerServing * porcoes), umaCasa(receita.proteinPerServing * porcoes),
                    umaCasa(receita.carbsPerServing * porcoes), umaCasa(receita.fatPerServing * porcoes),
                ),
            )
        }
        loja.diario.incluir(itens)
        loja.avisar("${receita.name} lançado no diário")
    }

    suspend fun apagarReceita(receita: Receita) {
        receitas = receitas - receita
        loja.arquivos.guardarLogo(RECEITAS, receitas)
        loja.registrar("recipe.delete", corpo("id" to receita.id))
        loja.avisar("Receita removida", 2200)
    }

    private companion object {
        const val GUARDADOS = "alimentos.json"
        const val RECEITAS = "receitas.json"
        const val TERMOS = "buscas.json"
        const val LIMITE = 1500
        val PROPRIOS = setOf("private", "community")
    }
}
