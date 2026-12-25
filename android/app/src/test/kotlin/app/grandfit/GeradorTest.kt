package app.grandfit

import app.grandfit.dados.json
import app.grandfit.gerador.Apoio
import app.grandfit.gerador.Contexto
import app.grandfit.gerador.Equipamento
import app.grandfit.gerador.Escolhas
import app.grandfit.gerador.Foco
import app.grandfit.gerador.ItemCatalogo
import app.grandfit.gerador.Nivel
import app.grandfit.gerador.Observacao
import app.grandfit.gerador.Parte
import app.grandfit.gerador.alternativas
import app.grandfit.gerador.gerar
import kotlinx.serialization.Serializable
import org.junit.Assert.assertEquals
import org.junit.Test

/** O gerador do Android monta exatamente os mesmos treinos do app do navegador. */
class GeradorTest {
    @Serializable
    private data class E(
        val parts: List<String>, val equipment: List<String>, val accessories: List<String>,
        val level: String, val goal: String, val minutes: Int,
    )

    @Serializable
    private data class C(
        val lastDone: Map<String, Int>, val lastTrained: Map<String, Int>, val favorites: List<String>,
        val justShown: List<String>, val isMinor: Boolean,
    )

    @Serializable
    private data class I(
        val slug: String, val part: String, val sets: Int, val repsMin: Int, val repsMax: Int, val rest: Int,
        val byTime: Boolean, val isUnilateral: Boolean,
    )

    @Serializable
    private data class O(
        val kind: String, val parts: List<String> = emptyList(), val include: String? = null,
        val add: List<String> = emptyList(), val days: Int = -1,
    )

    @Serializable
    private data class P(val fullBody: Boolean, val items: List<I>, val seconds: Int, val notices: List<O>)

    @Serializable
    private data class Caso(val choices: E, val context: C, val seed: Int, val plan: P, val swaps: List<String>)

    private fun ler(nome: String) = checkNotNull(javaClass.getResource("/$nome")).readText()

    @Test
    fun mesmosTreinosDoNavegador() {
        val catalogo = json.decodeFromString<List<ItemCatalogo>>(ler("catalogo.json"))
        val casos = json.decodeFromString<List<Caso>>(ler("treinos_gerados.json"))
        assertEquals(240, casos.size)
        for ((n, caso) in casos.withIndex()) {
            val escolhas = Escolhas(
                partes = caso.choices.parts.map { Parte.de(it)!! }.toSet(),
                equipamentos = Equipamento.entries.filter { it.id in caso.choices.equipment }.toSet(),
                apoios = Apoio.entries.filter { it.id in caso.choices.accessories }.toSet(),
                nivel = Nivel.entries.first { it.id == caso.choices.level },
                foco = Foco.entries.first { it.id == caso.choices.goal },
                minutos = caso.choices.minutes,
            )
            val contexto = Contexto(
                ultimaVez = caso.context.lastDone,
                ultimoTreino = caso.context.lastTrained.mapKeys { Parte.de(it.key)!! },
                favoritos = caso.context.favorites.toSet(),
                recemMostrados = caso.context.justShown.toSet(),
                menorDeIdade = caso.context.isMinor,
            )
            val plano = gerar(catalogo, escolhas, contexto, caso.seed)
            val feito = P(
                plano.corpoInteiro,
                plano.itens.map {
                    I(it.slug, it.parte.id, it.dose.series, it.dose.repsMin, it.dose.repsMax, it.dose.descanso, it.porTempo, it.umLado)
                },
                plano.segundos,
                plano.observacoes.map(::observacao),
            )
            assertEquals("caso $n", caso.plan, feito)
            val trocas = plano.itens.firstOrNull()
                ?.let { alternativas(catalogo, escolhas, plano, it.slug, contexto).map { a -> a.slug } }.orEmpty()
            assertEquals("trocas do caso $n", caso.swaps, trocas)
        }
    }

    private fun observacao(o: Observacao): O = when (o) {
        is Observacao.Falta -> O("missing", o.partes.map { it.id }, include = o.incluir?.id)
        is Observacao.SemTempo -> O("noTime", o.partes.map { it.id })
        is Observacao.MaisCurto -> O("shorter", add = o.somar.map { it.id })
        Observacao.ForcaPedeCarga -> O("strengthNeedsLoad")
        is Observacao.TreinadaHaPouco -> O("trainedRecently", o.partes.map { it.id }, days = o.dias)
    }
}
