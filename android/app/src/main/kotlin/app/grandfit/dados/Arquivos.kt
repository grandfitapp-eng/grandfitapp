package app.grandfit.dados

import android.content.Context
import android.util.AtomicFile
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.NonCancellable
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.serialization.serializer
import java.io.File
import java.io.IOException

/**
 * O que fica guardado no aparelho, para abrir na hora e sem internet. Cada arquivo é trocado por inteiro:
 * se o celular desligar no meio, vale a versão anterior. Uma gravação por vez, na ordem em que foi pedida.
 */
class Arquivos(context: Context) {
    val pasta = File(context.filesDir, "conta")
    val disco = Dispatchers.IO.limitedParallelism(1)
    private val leitura = Dispatchers.IO.limitedParallelism(4)
    private val escopo = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)

    suspend inline fun <reified T> ler(nome: String): T? = withContext(Dispatchers.Default) {
        lerTexto(nome)?.let { abrir<T>(it) }
    }

    /** Todos os arquivos de uma pasta. */
    suspend inline fun <reified T> lerTodos(nome: String): List<T> = nomes(nome).mapNotNull { ler<T>("$nome/$it") }

    suspend inline fun <reified T> guardar(nome: String, valor: T) =
        guardarTexto(nome) { json.encodeToString(serializer<T>(), valor) }

    /**
     * Grava sem esperar, na ordem dos pedidos. Quem muda algo na tela registra a mudança na fila no
     * mesmo instante: uma resposta do servidor não cai no meio e esconde o que a pessoa acabou de fazer.
     */
    inline fun <reified T> guardarLogo(nome: String, valor: T) = logo { guardar(nome, valor) }

    fun apagarLogo(nome: String) = logo { apagar(nome) }

    /** A pasta passa a ter só estes arquivos. */
    inline fun <reified T> trocarTodosLogo(nome: String, novos: Map<String, T>) =
        logo { trocarTextos(nome, novos.mapValues { (_, valor) -> { json.encodeToString(serializer<T>(), valor) } }) }

    fun logo(acao: suspend () -> Unit) {
        escopo.launch { acao() }
    }

    /** Um arquivo de outra versão do app não impede a abertura: os dados voltam do servidor. */
    inline fun <reified T> abrir(texto: String): T? =
        runCatching { json.decodeFromString(serializer<T>(), texto) }.getOrNull()

    suspend fun nomes(nome: String): List<String> = withContext(leitura) {
        File(pasta, nome).list()?.filterNot { it.endsWith(".new") || it.endsWith(".bak") }.orEmpty()
    }

    suspend fun lerTexto(nome: String): String? = withContext(leitura) {
        try {
            AtomicFile(File(pasta, nome)).readFully().toString(Charsets.UTF_8)
        } catch (_: IOException) {
            null
        }
    }

    suspend fun trocarTextos(nome: String, novos: Map<String, () -> String>) = withContext(disco + NonCancellable) {
        File(pasta, nome).list()?.filter { it !in novos }?.forEach { AtomicFile(File(pasta, "$nome/$it")).delete() }
        for ((arquivo, texto) in novos) escrever("$nome/$arquivo", texto)
    }

    suspend fun guardarTexto(nome: String, texto: () -> String) = withContext(disco + NonCancellable) { escrever(nome, texto) }

    private fun escrever(nome: String, texto: () -> String) {
        val destino = File(pasta, nome)
        destino.parentFile?.mkdirs()
        val arquivo = AtomicFile(destino)
        val saida = arquivo.startWrite()
        try {
            saida.write(texto().toByteArray(Charsets.UTF_8))
            arquivo.finishWrite(saida)
        } catch (e: IOException) {
            arquivo.failWrite(saida)
            throw e
        }
    }

    suspend fun apagar(nome: String) = withContext(disco + NonCancellable) {
        val alvo = File(pasta, nome)
        if (alvo.isDirectory) alvo.deleteRecursively() else AtomicFile(alvo).delete()
        Unit
    }

    /** Apaga tudo o que é da conta, menos as pastas de [manter]. */
    suspend fun limpar(manter: Set<String> = emptySet()) = withContext(disco + NonCancellable) {
        pasta.listFiles()?.filter { it.name !in manter }?.forEach { it.deleteRecursively() }
        Unit
    }
}
