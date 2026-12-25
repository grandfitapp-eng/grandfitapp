package app.grandfit.dados

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Deferred
import kotlinx.coroutines.async
import kotlinx.serialization.json.JsonObject

/**
 * Tudo o que a pessoa registra passa por aqui antes de ir ao servidor. Fica gravado no aparelho até o
 * servidor confirmar, então nada se perde sem internet. Usada só na linha principal.
 */
class Fila(private val arquivos: Arquivos, private val api: Api, private val escopo: CoroutineScope) {
    private val itens = mutableListOf<Alteracao>()
    private var envio: Deferred<Unit>? = null

    /** Muda a cada registro novo: uma resposta do servidor pedida antes disso já está velha. */
    var marca = 0L
        private set
    var pendentes by mutableIntStateOf(0)
        private set
    var enviando by mutableStateOf(false)
        private set

    /** Conta que está usando o aparelho. */
    var dono: String? = null
        set(valor) {
            field = valor
            contar()
        }

    /** Um registro novo foi recusado de vez pelo servidor. */
    var aoRecusar: (Int) -> Unit = {}

    suspend fun abrir() {
        itens += arquivos.lerTodos<Alteracao>(PASTA).filter { salvo -> itens.none { it.idempotencyKey == salvo.idempotencyKey } }
        itens.sortBy { it.createdAt }
        marca = maxOf(marca, itens.lastOrNull()?.createdAt ?: 0)
        contar()
    }

    suspend fun registrar(op: String, dados: JsonObject) {
        // Sempre crescente: o alimento criado agora precisa subir antes da refeição que o usa.
        marca = maxOf(System.currentTimeMillis(), marca + 1)
        val item = Alteracao(novoId(), op, dados, marca, ownerId = dono)
        itens += item
        contar()
        arquivos.guardar("$PASTA/${item.idempotencyKey}.json", item)
    }

    /** Envia a fila inteira. Chamadas simultâneas esperam o mesmo envio. */
    suspend fun enviar() {
        val atual = envio?.takeIf { it.isActive } ?: escopo.async { esvaziar() }.also { envio = it }
        atual.await()
    }

    /** Tira da fila o que [quem] escolher. */
    suspend fun descartar(quem: (Alteracao) -> Boolean) {
        for (item in itens.filter(quem)) remover(item)
    }

    private suspend fun esvaziar() {
        if (minhas().isEmpty()) return
        val tentadas = mutableSetOf<String>()
        var recusadas = 0
        enviando = true
        try {
            while (true) {
                // Relê a cada lote para incluir o que foi registrado durante o envio.
                val lote = proximoLote(tentadas)
                if (lote.isEmpty()) break
                val pedido = corpo(
                    "mutations" to lote.map { corpo("idempotencyKey" to it.idempotencyKey, "op" to it.op, "payload" to it.payload) },
                )
                val respostas = api.enviar<LoteEnviado>("POST", "/sync/batch", pedido).results.associateBy { it.idempotencyKey }
                for (item in lote) {
                    tentadas += item.idempotencyKey
                    val r = respostas[item.idempotencyKey]
                    val feito = r?.feito == true
                    if (feito || r?.retryable == false || item.retries >= TENTATIVAS) {
                        remover(item)
                        // Alterar algo que já não existe não é perda. Um registro novo recusado é.
                        if (!feito && CRIACAO.containsMatchIn(item.op)) recusadas += 1
                    } else {
                        val outra = item.copy(retries = item.retries + 1)
                        val i = itens.indexOf(item)
                        if (i >= 0) itens[i] = outra
                        arquivos.guardar("$PASTA/${item.idempotencyKey}.json", outra)
                    }
                }
            }
        } catch (e: CancellationException) {
            throw e
        } catch (_: SemConexao) {
            // A fila continua guardada para a próxima tentativa.
        } catch (_: RecusaApi) {
        } finally {
            enviando = false
            contar()
        }
        if (recusadas > 0) aoRecusar(recusadas)
    }

    private fun proximoLote(tentadas: Set<String>): List<Alteracao> {
        val lote = mutableListOf<Alteracao>()
        var tamanho = 0
        for (item in minhas()) {
            if (item.idempotencyKey in tentadas) continue
            tamanho += item.payload.toString().length
            if (lote.size == ITENS_POR_LOTE || (lote.isNotEmpty() && tamanho > BYTES_POR_LOTE)) break
            lote += item
        }
        return lote
    }

    private fun minhas() = itens.filter { it.ownerId == null || it.ownerId == dono }

    private suspend fun remover(item: Alteracao) {
        itens.removeAll { it.idempotencyKey == item.idempotencyKey }
        contar()
        arquivos.apagar("$PASTA/${item.idempotencyKey}.json")
    }

    private fun contar() {
        pendentes = minhas().size
    }

    companion object {
        const val PASTA = "fila"
        private const val ITENS_POR_LOTE = 50
        private const val BYTES_POR_LOTE = 1_200_000
        private const val TENTATIVAS = 20
        private val CRIACAO = Regex("\\.(create|add|upsert|finish)$")
    }
}
