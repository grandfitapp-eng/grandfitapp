package app.grandfit

import android.os.SystemClock
import app.grandfit.dados.Alteracao
import app.grandfit.dados.Diario
import app.grandfit.dados.Treino
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.FixMethodOrder
import org.junit.Test
import org.junit.runners.MethodSorters

/**
 * Nada registrado sem internet pode se perder. Entre a primeira e a segunda parte
 * o app é encerrado à força: `esteira-android.yml` roda uma de cada vez.
 */
@FixMethodOrder(MethodSorters.NAME_ASCENDING)
class SemInternetTest : NaTela() {
    @Test
    fun parte1_registrarSemInternet() {
        contaNova()
        internet(false)
        aba("Diário")
        tocar("Adicionar alimento em Almoço")
        esperar("alimentos guardados no aparelho") { loja.alimentos.resultados.isNotEmpty() }
        val alimento = loja.alimentos.resultados.first()
        tocar("Adicionar ${alimento.name} em Almoço")
        esperar("alimento no diário") { loja.diario.hoje.consumedKcal > 0 }
        fecharTudo()
        tocar("Abrir detalhes de hidratação")
        tocar("+250 ml")
        tocar("+200 ml")
        fecharTudo()
        fazer { loja.treino.comecarLivre() }
        tocar("Adicionar exercício")
        tocar("Selecionar", true)
        ver("Concluir série 1")
        fazer { loja.treino.mudarSerie(0, 0) { it.copy(weightKg = 20.0, reps = 12) } }
        tocar("Concluir série 1", true)
        tocar("Finalizar", true)
        ver("Treino concluído")
        fecharTudo()
        aba("Perfil")
        ver("a enviar")
        conferir("sem-internet-perfil")
        val naFila = loja.fila.pendentes
        assertTrue("havia $naFila na fila", naFila >= 4)
        assertEquals("tudo gravado no aparelho", naFila, fazer { loja.arquivos.lerTodos<Alteracao>("fila") }.size)
        semTextoCortado()
    }

    @Test
    fun parte2_reabrirSemInternetEDepoisConectar() {
        assertTrue("a conta continua aberta", loja.temConta)
        assertEquals(450, loja.diario.hoje.waterMl)
        assertTrue(loja.diario.hoje.consumedKcal > 0)
        esperar("fila lida do aparelho") { loja.fila.pendentes >= 4 }
        val kcal = loja.diario.hoje.consumedKcal
        internet(true)
        tudoEnviado()
        esperar("sincronizar", 60_000) { loja.sincronizacoes > 0 && !loja.sincronizando }
        val dia = fazer { loja.api.ler<Diario>("/diary?date=${loja.diario.dia}") }
        assertEquals(450, dia.waterMl)
        assertEquals(kcal, dia.consumedKcal, 0.5)
        assertEquals(1, dia.meals.sumOf { it.entries.size })
        val treinos = fazer { loja.api.ler<List<Treino>>("/workouts/sessions?limit=5") }
        assertEquals(1, treinos.size)
        assertEquals(240.0, treinos.first().totalVolumeKg, 0.01)
    }

    private fun internet(ligar: Boolean) {
        // Modo avião: desligando só o Wi-Fi e os dados, o Android 16 religa sozinho.
        comando("cmd connectivity airplane-mode ${if (ligar) "disable" else "enable"}")
        // A volta da rede liga e desliga em seguida: só vale depois de firmar.
        var desde = SystemClock.uptimeMillis()
        esperar(if (ligar) "voltar a internet" else "ficar sem internet", 90_000) {
            if (loja.internet.ligada != ligar) desde = SystemClock.uptimeMillis()
            SystemClock.uptimeMillis() - desde > 3_000
        }
    }
}
