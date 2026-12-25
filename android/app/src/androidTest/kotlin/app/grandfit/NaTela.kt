package app.grandfit

import android.graphics.Bitmap
import android.os.SystemClock
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.SemanticsNode
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasScrollToNodeAction
import androidx.compose.ui.test.hasSetTextAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.isEnabled
import androidx.compose.ui.test.isNotEnabled
import androidx.compose.ui.test.junit4.v2.createAndroidComposeRule
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.onLast
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.test.performSemanticsAction
import androidx.compose.ui.test.performTextInput
import androidx.compose.ui.test.performTextReplacement
import androidx.compose.ui.text.TextLayoutResult
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Before
import org.junit.Rule
import org.junit.rules.TestWatcher
import org.junit.runner.Description
import java.io.File
import java.util.concurrent.atomic.AtomicReference

/** O app de verdade, aberto num celular, falando com o servidor de teste. */
abstract class NaTela {
    private val aparelho = InstrumentationRegistry.getInstrumentation()

    /** Por dentro da regra da tela, para fotografar antes de o app fechar. */
    @get:Rule(order = 2)
    val aoFalhar = object : TestWatcher() {
        override fun failed(e: Throwable?, d: Description) = fotografar("falha-${d.methodName}".replace(' ', '-'))
    }

    @get:Rule(order = 1)
    val tela = createAndroidComposeRule<MainActivity>()

    /** Um teste que falhou não atrapalha o seguinte. */
    @Before
    fun comecarSemJanelas() = fecharTudo()

    protected val loja get() = (tela.activity.application as GrandFitApp).loja

    /* Esperar e tocar */

    fun esperar(oQue: String, ms: Long = 20_000, condicao: () -> Boolean) {
        val fim = SystemClock.uptimeMillis() + ms
        while (true) {
            tela.waitForIdle()
            if (tela.runOnUiThread(condicao)) return
            if (SystemClock.uptimeMillis() > fim) throw AssertionError("Não aconteceu: $oQue. Na tela: ${textos().take(60)}")
            SystemClock.sleep(40)
        }
    }

    private fun existe(m: SemanticsMatcher) = tela.onAllNodes(m).fetchSemanticsNodes(false).isNotEmpty()

    private fun esperarNo(oQue: String, m: SemanticsMatcher, ms: Long = 20_000) {
        val fim = SystemClock.uptimeMillis() + ms
        while (!existe(m)) {
            if (SystemClock.uptimeMillis() > fim) throw AssertionError("Não apareceu: $oQue. Na tela: ${textos().take(60)}")
            SystemClock.sleep(40)
        }
    }

    private fun com(texto: String, parte: Boolean = false) = hasText(texto, parte) or hasContentDescription(texto, parte)

    fun ver(texto: String, ms: Long = 20_000) = esperarNo("\"$texto\"", com(texto, true), ms)

    fun naoVer(texto: String) = esperar("sumir \"$texto\"") { true }.also {
        val fim = SystemClock.uptimeMillis() + 10_000
        while (existe(com(texto, true))) {
            if (SystemClock.uptimeMillis() > fim) throw AssertionError("Continua na tela: \"$texto\"")
            SystemClock.sleep(40)
        }
    }

    /** Numa lista comprida, o que está longe só existe depois de rolar. */
    private fun rolarAte(m: SemanticsMatcher): Boolean {
        val listas = tela.onAllNodes(hasScrollToNodeAction())
        return (0 until listas.fetchSemanticsNodes(false).size).any { i -> runCatching { listas[i].performScrollToNode(m) }.isSuccess }
    }

    /** Aciona o botão com este nome, mesmo que a tela precise rolar até ele. */
    fun tocar(texto: String, parte: Boolean = false) {
        val m = com(texto, parte) and hasClickAction() and isEnabled()
        val fim = SystemClock.uptimeMillis() + 5_000
        while (!existe(m) && !rolarAte(m) && SystemClock.uptimeMillis() < fim) SystemClock.sleep(100)
        esperarNo("botão \"$texto\"", m)
        tela.onAllNodes(m).onLast().performSemanticsAction(SemanticsActions.OnClick)
        tela.waitForIdle()
    }

    /** Toque de dedo, no lugar onde a aba está. */
    fun aba(nome: String) {
        val m = nomeDeAba(nome) and hasClickAction()
        esperarNo("aba \"$nome\"", m)
        tela.onAllNodes(m).onLast().performClick()
        tela.waitForIdle()
    }

    private fun nomeDeAba(nome: String) = hasText(nome) and SemanticsMatcher.expectValue(SemanticsProperties.Role, Role.Tab)

    fun semAba(vararg nomes: String) {
        for (nome in nomes) if (existe(nomeDeAba(nome))) throw AssertionError("A aba \"$nome\" não funciona sem conta e não deveria aparecer")
    }

    /** Passa pelas abas, como a pessoa faz: um título, uma frase ou um botão não pode aparecer em duas. */
    fun semRepeticao(vararg abas: String) {
        val vistos = mutableMapOf<String, String>()
        val repetidos = mutableListOf<String>()
        for (nome in abas) {
            aba(nome)
            for (t in textos().map { it.trim() }.filter { ' ' in it && it.none(Char::isDigit) }.distinct()) {
                val antes = vistos.putIfAbsent(t, nome)
                if (antes != null) repetidos += "\"$t\" em $antes e $nome"
            }
        }
        if (repetidos.isNotEmpty()) throw AssertionError("Repetido entre as abas:\n" + repetidos.joinToString("\n"))
    }

    fun escrever(campo: String, valor: String) {
        val m = hasContentDescription(campo) and hasSetTextAction()
        esperarNo("campo \"$campo\"", m)
        tela.onAllNodes(m).onFirst().performTextReplacement(valor)
        tela.waitForIdle()
    }

    /** Uma tecla por vez, como no teclado: o cursor tem de acompanhar. */
    fun digitar(campo: String, teclas: String) {
        val m = hasContentDescription(campo) and hasSetTextAction()
        esperarNo("campo \"$campo\"", m)
        for (tecla in teclas) {
            tela.onAllNodes(m).onFirst().performTextInput(tecla.toString())
            tela.waitForIdle()
        }
    }

    fun desligado(texto: String) = esperarNo("\"$texto\" desligado", com(texto) and isNotEnabled())

    /** Roda na linha principal, como uma ação da pessoa, e espera terminar. */
    fun <T> fazer(oQue: String = "ação", ms: Long = 30_000, acao: suspend () -> T): T {
        val fim = AtomicReference<Result<T>?>(null)
        tela.runOnUiThread { loja.fazer { fim.set(runCatching { acao() }) } }
        esperar(oQue, ms) { fim.get() != null }
        return fim.get()!!.getOrThrow()
    }

    fun fecharTudo() {
        tela.runOnUiThread { loja.nav.fecharTelas() }
        tela.waitForIdle()
    }

    /** Uma conta própria para cada teste, com um plano pronto. */
    fun contaNova(nome: String = "Marina Teste") {
        fazer("sair da conta anterior") { if (loja.temConta) loja.sair() }
        fazer("criar conta") { loja.criarConta(nome, "teste-${System.nanoTime()}@exemplo.com", SENHA) }
        tela.runOnUiThread { loja.terminarConfiguracao(true) }
        esperar("conta sincronizada") { loja.temConta && !loja.sincronizando && loja.fila.pendentes == 0 }
    }

    /** O teclado não pode ficar por cima de uma tela que não tem campo. */
    fun semTeclado() = esperar("fechar o teclado") {
        ViewCompat.getRootWindowInsets(tela.activity.window.decorView)?.isVisible(WindowInsetsCompat.Type.ime()) != true
    }

    fun tudoEnviado() = esperar("enviar tudo para a conta", 60_000) { loja.fila.pendentes == 0 && !loja.fila.enviando }

    /* Conferir a tela */

    private fun nos(): List<SemanticsNode> =
        tela.onAllNodes(SemanticsMatcher("qualquer") { true }, useUnmergedTree = true).fetchSemanticsNodes(false)

    private fun textos(): List<String> = nos().flatMap { it.config.getOrNull(SemanticsProperties.Text).orEmpty().map { t -> t.text } }

    /** Nenhum texto pode ficar cortado, sair da tela ou ter uma palavra quebrada no meio. */
    private fun problemasDeTexto(): List<String> = tela.runOnIdle {
        val largura = tela.activity.window.decorView.width
        nos().flatMap { no ->
            val acao = no.config.getOrNull(SemanticsActions.GetTextLayoutResult)?.action
            if (acao == null || SemanticsActions.SetText in no.config || !no.layoutInfo.isPlaced) return@flatMap emptyList()
            val r = mutableListOf<TextLayoutResult>().also { acao(it) }.firstOrNull() ?: return@flatMap emptyList()
            val texto = r.layoutInput.text.text
            buildList {
                // A medida pode ser mais larga que o texto: o que vale é cada linha caber no espaço que ele ganhou.
                val linhas = (0 until r.lineCount).maxOfOrNull { r.multiParagraph.getLineWidth(it) } ?: 0f
                // Uma linha quebrada conta também o espaço que ficou no fim dela.
                val folga = if (r.lineCount == 1) 1f else r.multiParagraph.getLineHeight(0) * 0.3f
                if (r.multiParagraph.didExceedMaxLines || r.multiParagraph.height > no.size.height + 1 || linhas > no.size.width + folga) add("cortado: \"$texto\"")
                if ('@' !in texto) for (linha in 0 until r.lineCount - 1) {
                    val fim = r.getLineEnd(linha)
                    if (fim in 1 until texto.length && texto[fim - 1].isLetterOrDigit() && texto[fim].isLetterOrDigit()) add("palavra partida: \"$texto\"")
                }
                if (!dentroDeTira(no)) {
                    val x = no.positionInRoot.x
                    if (x < -1 || x + no.size.width > largura + 1) add("fora da tela: \"$texto\"")
                }
            }
        }.distinct()
    }

    /** Tiras que rolam para o lado podem continuar fora da tela. */
    private fun dentroDeTira(no: SemanticsNode): Boolean =
        generateSequence(no.parent) { it.parent }.any { SemanticsProperties.HorizontalScrollAxisRange in it.config }

    /** Guarda uma foto da tela e confere os textos. */
    fun conferir(nome: String) {
        tela.waitForIdle()
        fotografar(nome)
        val problemas = problemasDeTexto()
        if (problemas.isNotEmpty()) TEXTOS_RUINS += "$nome → ${problemas.joinToString("; ")}"
    }

    fun semTextoCortado() {
        val todos = TEXTOS_RUINS.toList()
        TEXTOS_RUINS.clear()
        if (todos.isNotEmpty()) throw AssertionError("Textos com problema:\n" + todos.joinToString("\n"))
    }

    private fun fotografar(nome: String) {
        SystemClock.sleep(500) // a tela de verdade desenha depois do teste, e o celular virtual é lento
        val foto = aparelho.uiAutomation.takeScreenshot() ?: return
        val pasta = File(aparelho.targetContext.externalMediaDirs.first(), "capturas").apply { mkdirs() }
        val prefixo = InstrumentationRegistry.getArguments().getString("prefixo").orEmpty()
        File(pasta, "$prefixo$nome.png").outputStream().use { foto.compress(Bitmap.CompressFormat.PNG, 100, it) }
    }

    fun comando(linha: String) {
        android.os.ParcelFileDescriptor.AutoCloseInputStream(aparelho.uiAutomation.executeShellCommand(linha)).use { it.readBytes() }
    }

    companion object {
        const val SENHA = "senha-de-teste-123"
        private val TEXTOS_RUINS = mutableListOf<String>()
    }
}
