package app.grandfit

import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.input.TextFieldValue
import app.grandfit.dados.Alimento
import app.grandfit.dados.Medida
import app.grandfit.dados.haQuanto
import app.grandfit.dados.jsonCompleto
import app.grandfit.dados.mascaraData
import app.grandfit.dados.porcao
import app.grandfit.estado.Ingrediente
import app.grandfit.estado.RascunhoAlimento
import app.grandfit.ui.cursorDepois
import app.grandfit.ui.telas.caminhoDoPeso
import kotlinx.serialization.json.encodeToJsonElement
import kotlinx.serialization.json.jsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import java.time.Instant

class CadastroTest {
    private val aveia = Alimento("a", "taco", name = "Aveia", kcalPer100 = 400.0, proteinPer100 = 14.0, servings = listOf(Medida("m", "3 colheres", 50.0, true)))

    @Test
    fun `alimento só salva com o que o servidor aceita`() {
        val r = RascunhoAlimento()
        assertEquals("Informe o nome do alimento.", r.problema())
        r.nome = "Pão da casa"
        assertNull(r.problema())
        r.codigo = "789"
        assertEquals("O código de barras tem de 8 a 14 números.", r.problema())
        r.codigo = "7891000100103"
        assertNull(r.problema())
        r.gramas = "0"
        assertEquals("Informe o peso da porção maior que zero.", r.problema())
        r.gramas = "5001"
        assertEquals("O peso da porção vai até 5.000 g.", r.problema())
        r.gramas = "62,5"
        r.kcal = "1.2.3"
        assertEquals("Confira os números: use só algarismos e vírgula.", r.problema())
    }

    @Test
    fun `o que vai ao servidor leva também os valores iguais ao padrão`() {
        val item = aveia.copy(id = "local-taco-07").porcao("i", "slot-lunch", 50.0, "3 colheres", 1.0)
        val dados = jsonCompleto.encodeToJsonElement(item).jsonObject
        assertEquals("1.0", dados.getValue("quantity").toString())
        assertEquals("0.0", dados.getValue("sodiumMg").toString())
        assertEquals("200.0", dados.getValue("kcal").toString())
    }

    @Test
    fun `o cursor acompanha as barras da data`() {
        fun depois(texto: String, cursor: Int) = cursorDepois(TextFieldValue(texto, TextRange(cursor)), mascaraData(texto))
        assertEquals(4, depois("150", 3))
        assertEquals(7, depois("15/041", 6))
        // Corrigindo no meio: fica logo depois do número digitado.
        assertEquals(1, depois("25/04/1997", 1))
    }

    @Test
    fun `receita divide pelas porções e combo soma tudo`() {
        val r = RascunhoAlimento(receita = true)
        r.nomeDaReceita = "Mingau"
        assertEquals("Adicione pelo menos um ingrediente.", r.problema())
        r.ingredientes += Ingrediente(aveia)
        assertEquals("50", r.ingredientes.first().gramas)
        assertNull(r.problema())
        assertEquals(100.0, r.totais()[0], 0.001)
        assertEquals(3.5, r.totais()[1], 0.001)
        r.combo = true
        assertEquals(200.0, r.totais()[0], 0.001)
    }

    @Test
    fun `quando foi publicado`() {
        val agora = Instant.parse("2026-12-20T15:00:00Z")
        fun antes(segundos: Long) = haQuanto(agora.minusSeconds(segundos).toString(), agora)
        assertEquals("agora", antes(20))
        assertEquals("há 5 min", antes(300))
        assertEquals("há 3 h", antes(3 * 3600))
        assertEquals("17 dez", antes(3 * 86_400))
        assertEquals("", haQuanto("", agora))
    }

    @Test
    fun `caminho até o peso desejado`() {
        assertEquals(0.5f, caminhoDoPeso(80.0, 75.0, 70.0), 0.001f)
        assertEquals(0.5f, caminhoDoPeso(60.0, 65.0, 70.0), 0.001f)
        assertEquals(1f, caminhoDoPeso(70.0, 70.0, 70.0), 0.001f)
        assertEquals(1f, caminhoDoPeso(80.0, 69.0, 70.0), 0.001f)
    }
}
