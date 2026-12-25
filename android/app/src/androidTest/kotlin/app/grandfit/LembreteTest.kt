package app.grandfit

import android.app.NotificationManager
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalTime
import java.time.format.DateTimeFormatter

/** O aviso sai na hora marcada, pelo próprio celular. */
class LembreteTest : NaTela() {
    @Test
    fun tocaNaHora() {
        contaNova()
        val avisos = InstrumentationRegistry.getInstrumentation().targetContext.getSystemService(NotificationManager::class.java)
        avisos.cancelAll()
        // Dez segundos de folga para marcar antes de o minuto virar.
        val hora = LocalTime.now().plusSeconds(70).format(DateTimeFormatter.ofPattern("HH:mm"))
        fazer { loja.lembretes.ligar() }
        fazer { loja.lembretes.adicionar("Ceia da Marina", hora, "all") }
        assertTrue(loja.lembretes.ligados)
        esperar("aviso das $hora", 150_000) { avisos.activeNotifications.isNotEmpty() }
        val aviso = avisos.activeNotifications.single().notification
        assertEquals("Ceia da Marina", aviso.extras.getCharSequence("android.title").toString())
        avisos.cancelAll()

        // Removido no celular, some também da conta.
        val salvo = loja.lembretes.lista.first { it.mealName == "Ceia da Marina" }
        assertTrue("guardado na conta", !salvo.soDoAparelho)
        fazer { loja.lembretes.remover(salvo) }
        tudoEnviado()
        fazer { loja.lembretes.buscar() }
        assertTrue(loja.lembretes.lista.none { it.mealName == "Ceia da Marina" })
        fazer { loja.lembretes.desligar() }
    }
}
