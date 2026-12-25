package app.grandfit.velocidade

import androidx.benchmark.macro.CompilationMode
import androidx.benchmark.macro.FrameTimingMetric
import androidx.benchmark.macro.StartupMode
import androidx.benchmark.macro.StartupTimingMetric
import androidx.benchmark.macro.junit4.MacrobenchmarkRule
import org.junit.Rule
import org.junit.Test

/** Abertura e rolagem da versão enxuta, a mesma que é entregue. */
class Velocidade {
    @get:Rule
    val regra = MacrobenchmarkRule()

    @Test
    fun abrir() = regra.measureRepeated(
        APP, listOf(StartupTimingMetric()), CompilationMode.Partial(), StartupMode.COLD, iterations = 5, setupBlock = { prepararConta(); killProcess() },
    ) { startActivityAndWait() }

    @Test
    fun usar() = regra.measureRepeated(
        APP, listOf(FrameTimingMetric()), CompilationMode.Partial(), StartupMode.WARM, iterations = 3, setupBlock = { prepararConta(); pressHome() },
    ) {
        startActivityAndWait()
        usarOApp()
    }
}
