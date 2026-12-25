package app.grandfit

import app.grandfit.dados.ItemRefeicao
import app.grandfit.dados.Diario
import app.grandfit.dados.Perfil
import app.grandfit.dados.REFEICOES_INICIAIS
import app.grandfit.dados.atividadeDe
import app.grandfit.dados.calcularMetas
import app.grandfit.dados.casasDoMes
import app.grandfit.dados.comOrdem
import app.grandfit.dados.idadeEm
import app.grandfit.dados.impedeEmagrecer
import app.grandfit.dados.isoDeData
import app.grandfit.dados.json
import app.grandfit.dados.lerNumero
import app.grandfit.dados.mascaraData
import app.grandfit.dados.medidaEmPortugues
import app.grandfit.dados.movido
import app.grandfit.dados.novoId
import app.grandfit.dados.paraCampo
import app.grandfit.dados.problemaDoPesoDesejado
import app.grandfit.dados.reordenadas
import app.grandfit.dados.semanaDe
import app.grandfit.dados.sequencia
import app.grandfit.dados.somado
import app.grandfit.dados.tempoAte
import app.grandfit.dados.umaRepeticao
import kotlinx.serialization.Serializable
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.time.LocalDate

class ContasTest {
    @Serializable
    private data class Esperado(
        val tmb: Int, val tdee: Int, val dailyKcalTarget: Int, val proteinGTarget: Int, val carbsGTarget: Int,
        val fatGTarget: Int, val waterMlTarget: Int,
    )

    @Serializable
    private data class Caso(
        val sex: String, val age: Int, val heightCm: Double, val weightKg: Double, val activityLevel: String,
        val goalType: String, val expected: Esperado,
    )

    /** O mesmo arquivo que confere o servidor e o app do navegador. */
    @Test
    fun metasIguaisAsDoServidor() {
        val casos = json.decodeFromString<List<Caso>>(File("../../backend/tests/fixtures/plan_cases.json").readText())
        assertTrue(casos.size > 100)
        for (c in casos) {
            val m = calcularMetas(c.sex, c.age, c.heightCm, c.weightKg, c.activityLevel, c.goalType)
            assertEquals("$c", c.expected, Esperado(m.tmb, m.tdee, m.kcal, m.proteina, m.carbo, m.gordura, m.agua))
        }
    }

    @Test
    fun medidasEmPortugues() {
        val casos = mapOf(
            "1 portion (100 g)" to "1 porção (100 g)",
            "2 portions (60g)" to "2 porções (60 g)",
            "100gm" to "100 g",
            "30.0g" to "30 g",
            "12.5 g" to "12,5 g",
            "200ML" to "200 ml",
            "1 cup (200ml)" to "1 xícara (200 ml)",
            "3 slices" to "3 fatias",
            "serving" to "porção",
            "1 porção (170 g)" to "1 porção (170 g)",
            "1 colher de sopa (15 g)" to "1 colher de sopa (15 g)",
            "1 lata (350 ml)" to "1 lata (350 ml)",
        )
        for ((de, para) in casos) assertEquals(para, medidaEmPortugues(de))
    }

    @Test
    fun datasENumerosDigitados() {
        assertEquals("15/04/1997", mascaraData("15041997"))
        assertEquals("15/0", mascaraData("150"))
        assertEquals("1997-04-15", isoDeData("15/04/1997"))
        assertNull(isoDeData("31/02/2000"))
        assertEquals(78.4, lerNumero(" 78,4 ")!!, 0.0)
        assertNull(lerNumero("78,"))
        assertEquals("62,5", paraCampo(62.5))
        assertEquals("60", paraCampo(60.0))
        assertEquals(17, idadeEm("2009-12-26", LocalDate.of(2026, 12, 25)) + 1)
        assertEquals(17, idadeEm("2009-12-25", LocalDate.of(2026, 12, 25)))
    }

    @Test
    fun limitesDeSeguranca() {
        assertNotNull(impedeEmagrecer(17, 170.0, 80.0))
        assertNotNull(impedeEmagrecer(30, 170.0, 52.0))
        assertNull(impedeEmagrecer(30, 170.0, 80.0))
        assertNotNull(problemaDoPesoDesejado("lose", 30, 170.0, 80.0, 45.0))
        assertNull(problemaDoPesoDesejado("lose", 30, 170.0, 80.0, 65.0))
        assertNotNull(problemaDoPesoDesejado("gain", 30, 170.0, 80.0, 79.0))
        assertNull(problemaDoPesoDesejado("maintain", 30, 170.0, 80.0, null))
    }

    @Test
    fun atividadeJuntaRotinaETreino() {
        assertEquals("sedentary", atividadeDe("seated", 1))
        assertEquals("light", atividadeDe("seated", 3))
        assertEquals("very_active", atividadeDe("heavy", 6))
        assertEquals("cerca de 1 semana", tempoAte(0.4, 0.4))
        assertEquals("cerca de 3 meses", tempoAte(5.0, 0.4))
        assertNull(tempoAte(0.0, 0.4))
    }

    @Test
    fun calendario() {
        // 1º de dezembro de 2026 é terça: duas casas vazias, contando do domingo.
        val casas = casasDoMes(2026, 12)
        assertEquals(listOf(null, null, LocalDate.of(2026, 12, 1)), casas.take(3))
        assertEquals(33, casas.size)
        val semana = semanaDe(LocalDate.of(2026, 12, 27), setOf("2026-12-25"))
        assertEquals("2026-12-21", semana.first().date)
        assertEquals(listOf("2026-12-25"), semana.filter { it.hasLogs }.map { it.date })
        assertEquals(2, sequencia(setOf("2026-12-24", "2026-12-23", "2026-12-20"), LocalDate.of(2026, 12, 25)))
    }

    @Test
    fun ordemDasRefeicoes() {
        val apagada = REFEICOES_INICIAIS.map { if (it.slug == "snacks") it.copy(isArchived = true) else it }
        val ids = apagada.filterNot { it.isArchived }.map { it.id }
        assertEquals(listOf("slot-dinner", "slot-breakfast", "slot-lunch"), ids.movido(2, 0))
        assertEquals(
            listOf("slot-dinner", "slot-breakfast", "slot-snacks", "slot-lunch"),
            reordenadas(apagada, ids.movido(2, 0)).map { it.id },
        )
        // Depois de entrar na conta, o identificador muda e o que foi registrado continua na refeição.
        val item = ItemRefeicao("i", "slot-lunch", null, "Arroz", "100 g", 1.0, 100.0, 130.0, 2.5)
        val guardadas = REFEICOES_INICIAIS.map { if (it.id == "slot-lunch") it.copy(entries = listOf(item)) else it }
        val daConta = REFEICOES_INICIAIS.map { it.copy(id = "conta-${it.slug}") }
        val juntas = comOrdem(guardadas, daConta)
        assertEquals("conta-lunch", juntas.single { it.entries.isNotEmpty() }.entries.single().mealSlotId)
    }

    @Test
    fun somaDoDia() {
        val item = ItemRefeicao("i", "slot-lunch", null, "Frango", "100 g", 1.0, 100.0, 1200.4, 40.0, 0.0, 10.0)
        val dia = Diario("2026-12-26", waterMl = 3000, meals = REFEICOES_INICIAIS.map { if (it.slug == "lunch") it.copy(entries = listOf(item)) else it })
        val perfil = Perfil(dailyKcalTarget = 2000, weekendKcalTarget = 2200, proteinGTarget = 150.0, waterMlTarget = 2500)
        val soma = dia.somado(perfil)
        assertEquals(2200, soma.effectiveKcalTarget) // sábado
        assertEquals(1000.0, soma.remainingKcal, 0.0)
        assertEquals("Faltam 110 g de proteína hoje — boa hora para uma opção proteica.", soma.insight)
    }

    @Test
    fun identificadorEmOrdem() {
        val a = novoId(1_700_000_000_000)
        val b = novoId(1_700_000_000_001)
        assertTrue(a < b)
        assertEquals('7', a[14])
        assertTrue(a[19] in "89ab")
        assertEquals(80.0, umaRepeticao(60.0, 10)!!, 0.001)
    }
}
