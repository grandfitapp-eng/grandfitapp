package app.grandfit

import android.content.res.Configuration
import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.LaunchedEffect
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import app.grandfit.sistema.Avisos
import app.grandfit.ui.Raiz
import app.grandfit.ui.Tema
import app.grandfit.ui.temaEscuro
import java.time.LocalDate

class MainActivity : ComponentActivity() {
    private val loja get() = (application as GrandFitApp).loja
    private var ultimoDia = LocalDate.now()

    override fun onCreate(savedInstanceState: Bundle?) {
        val abertura = installSplashScreen()
        super.onCreate(savedInstanceState)
        loja.abrir()
        // Antes do primeiro quadro: relógio e bateria já nascem legíveis e a tela não pula de lugar.
        val noite = resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK == Configuration.UI_MODE_NIGHT_YES
        pintarBarras(if (loja.tema == "system") noite else loja.tema == "dark")
        abertura.setKeepOnScreenCondition { !loja.pronta }
        setContent {
            val escuro = temaEscuro(loja)
            LaunchedEffect(escuro) { pintarBarras(escuro) }
            Tema(loja, escuro) { if (loja.pronta) Raiz() }
        }
    }

    private fun pintarBarras(escuro: Boolean) {
        val barra = if (escuro) SystemBarStyle.dark(Color.TRANSPARENT) else SystemBarStyle.light(Color.TRANSPARENT, Color.TRANSPARENT)
        enableEdgeToEdge(barra, barra)
        window.isNavigationBarContrastEnforced = false
    }

    override fun onStart() {
        super.onStart()
        Avisos.naTela = true
        val antes = ultimoDia
        ultimoDia = LocalDate.now()
        if (antes != ultimoDia) loja.fazer { loja.diario.conferirData(antes) }
        loja.lembretes.conferirPermissao()
        loja.aoVoltar()
    }

    override fun onStop() {
        Avisos.naTela = false
        super.onStop()
    }
}
