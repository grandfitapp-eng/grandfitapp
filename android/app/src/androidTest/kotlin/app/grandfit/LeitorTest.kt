package app.grandfit

import android.Manifest
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import androidx.test.platform.app.InstrumentationRegistry
import app.grandfit.sistema.LeitorDeCodigo
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Test

class LeitorTest : NaTela() {
    @Before
    fun permitirCamera() {
        val i = InstrumentationRegistry.getInstrumentation()
        i.uiAutomation.grantRuntimePermission(i.targetContext.packageName, Manifest.permission.CAMERA)
    }

    @Test
    fun decifraUmaEmbalagem() {
        for (codigo in listOf("7891000100103", "7894900011517")) {
            val lido = LeitorDeCodigo.novoLeitor().read(desenhar(codigo)).firstOrNull()?.text?.filter(Char::isDigit)
            assertEquals(codigo, lido)
        }
    }

    @Test
    fun produtoDesconhecidoViraCadastro() {
        contaNova()
        aba("Diário")
        tocar("Adicionar alimento em Jantar")
        tocar("Escanear código de barras")
        ver("Lanterna")
        conferir("leitor")
        tocar("Digitar código")
        escrever("Código de barras", DESCONHECIDO)
        tocar("Buscar")
        ver("Produto ainda não cadastrado", 40_000)
        semTeclado()
        conferir("leitor-sem-cadastro")
        tocar("Cadastrar produto")
        ver("Salvar e adicionar")
        escrever("Nome do alimento", "Produto da feira")
        escrever("Calorias (kcal)", "90")
        tocar("Salvar e adicionar")
        esperar("voltar ao diário") { loja.nav.tela == null }

        // Agora o código já é conhecido.
        tocar("Adicionar alimento em Jantar")
        tocar("Escanear código de barras")
        tocar("Digitar código")
        escrever("Código de barras", DESCONHECIDO)
        tocar("Buscar")
        ver("Produto da feira", 40_000)
        semTeclado()
        conferir("leitor-produto")
        tocar("Adicionar em Jantar")
        esperar("dois registros") { loja.diario.hoje.meals.sumOf { it.entries.size } == 2 && loja.nav.tela == null }
        semTeclado()
        semTextoCortado()
    }

    private companion object {
        /** O servidor consulta um catálogo mundial: precisa ser um número que ninguém usa. */
        const val DESCONHECIDO = "29988776655443"
    }

    private fun desenhar(codigo: String): Bitmap {
        val l = listOf("0001101", "0011001", "0010011", "0111101", "0100011", "0110001", "0101111", "0111011", "0110111", "0001011")
        val paridade = listOf("LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG", "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL")
        fun direita(d: Int) = l[d].map { if (it == '0') '1' else '0' }.joinToString("")
        val n = codigo.map(Char::digitToInt)
        val barras = buildString {
            append("101")
            for (i in 1..6) append(if (paridade[n[0]][i - 1] == 'L') l[n[i]] else direita(n[i]).reversed())
            append("01010")
            for (i in 7..12) append(direita(n[i]))
            append("101")
        }
        val foto = Bitmap.createBitmap(640, 480, Bitmap.Config.ARGB_8888)
        val tela = Canvas(foto).apply { drawColor(Color.WHITE) }
        val tinta = Paint().apply { color = Color.BLACK }
        barras.forEachIndexed { i, b -> if (b == '1') tela.drawRect(120f + i * 4, 140f, 124f + i * 4, 340f, tinta) }
        return foto
    }
}
