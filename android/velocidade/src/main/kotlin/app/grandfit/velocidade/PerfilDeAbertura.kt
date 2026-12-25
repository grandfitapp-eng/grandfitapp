package app.grandfit.velocidade

import androidx.benchmark.macro.junit4.BaselineProfileRule
import org.junit.Rule
import org.junit.Test

/** Gera `app/src/main/baseline-prof.txt`: o que o Android deixa pronto antes da primeira abertura. */
class PerfilDeAbertura {
    @get:Rule
    val regra = BaselineProfileRule()

    @Test
    fun gerar() = regra.collect(APP, maxIterations = 6, stableIterations = 2, includeInStartupProfile = true, filterPredicate = { true }) {
        prepararConta()
        killProcess()
        startActivityAndWait()
        usarOApp()
    }
}
