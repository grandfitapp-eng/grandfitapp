package app.grandfit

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
        abertura.setKeepOnScreenCondition { !loja.pronta }
        setContent {
            val escuro = temaEscuro(loja)
            LaunchedEffect(escuro) {
                val barra = if (escuro) SystemBarStyle.dark(Color.TRANSPARENT) else SystemBarStyle.light(Color.TRANSPARENT, Color.TRANSPARENT)
                enableEdgeToEdge(barra, barra)
                window.isNavigationBarContrastEnforced = false
            }
            Tema(loja, escuro) { if (loja.pronta) Raiz() }
        }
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
