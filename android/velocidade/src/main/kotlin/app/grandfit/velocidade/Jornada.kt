package app.grandfit.velocidade

import androidx.benchmark.macro.MacrobenchmarkScope
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.By
import androidx.test.uiautomator.BySelector
import androidx.test.uiautomator.Direction
import androidx.test.uiautomator.UiObject2
import androidx.test.uiautomator.Until
import java.io.File

const val APP = "app.grandfit.medida"

private fun MacrobenchmarkScope.achar(s: BySelector, ms: Long = 120_000): UiObject2 =
    device.wait(Until.findObject(s), ms) ?: run {
        // Uma foto e a lista do que estava na tela dizem o motivo.
        val pasta = InstrumentationRegistry.getInstrumentation().context.externalMediaDirs.first()
        val nome = "falha-${System.currentTimeMillis()}"
        device.takeScreenshot(File(pasta, "$nome.png"))
        device.dumpWindowHierarchy(File(pasta, "$nome.xml"))
        error("Não apareceu: $s")
    }

/** O nome do campo chega como uma parte de dentro dele. */
private fun MacrobenchmarkScope.campo(nome: String) = achar(By.clazz("android.widget.EditText").hasDescendant(By.desc(nome)))

/** Cria uma conta pela tela, se ainda não houver, e deixa o Diário pronto. */
fun MacrobenchmarkScope.prepararConta() {
    pressHome()
    startActivityAndWait()
    if (device.wait(Until.hasObject(By.text("Refeições")), 10_000)) return
    achar(By.text("Criar conta")).click()
    campo("Seu nome").text = "Marina"
    campo("E-mail").text = "medida-${System.nanoTime()}@exemplo.com"
    campo("Senha (mínimo 8 caracteres)").text = "senha-de-teste-123"
    achar(By.text("Criar conta e continuar")).click()
    achar(By.text("Confirmar depois")).click()
    achar(By.text("Continuar depois")).click()
    achar(By.text("Refeições"))
}

/** O caminho de todo dia: abrir, rolar o Diário, buscar um alimento e olhar os exercícios. */
fun MacrobenchmarkScope.usarOApp() {
    achar(By.text("Refeições"))
    rolar()
    aba("Treino")
    achar(By.text("Exercícios")).click()
    achar(By.desc("Buscar exercícios"))
    rolar()
    device.pressBack()
    for (nome in listOf("Progresso", "Comunidade", "Perfil", "Diário")) aba(nome)
}

fun MacrobenchmarkScope.aba(nome: String) {
    achar(By.text(nome).pkg(APP))
    device.findObjects(By.text(nome)).maxBy { it.visibleBounds.top }.click()
    device.waitForIdle()
}

fun MacrobenchmarkScope.rolar() {
    val lista = achar(By.scrollable(true))
    lista.setGestureMargin(device.displayWidth / 5)
    repeat(2) {
        lista.fling(Direction.DOWN)
        device.waitForIdle()
    }
    lista.fling(Direction.UP)
}
