package app.grandfit.dados

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import kotlinx.serialization.SerializationException
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.intOrNull
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.serializer
import okhttp3.Cookie
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import java.io.IOException

val json = Json {
    ignoreUnknownKeys = true
    explicitNulls = false
    coerceInputValues = true
}

/** Para o que sai do aparelho: o servidor precisa receber também os valores iguais ao padrão. */
val jsonCompleto = Json(json) { encodeDefaults = true }

/** Monta o corpo de um pedido. Um valor nulo vai como nulo: significa apagar o campo. */
fun corpo(vararg campos: Pair<String, Any?>): JsonObject = JsonObject(campos.associate { (nome, v) -> nome to elemento(v) })

fun elemento(valor: Any?): JsonElement = when (valor) {
    null -> JsonNull
    is JsonElement -> valor
    is String -> JsonPrimitive(valor)
    is Boolean -> JsonPrimitive(valor)
    is Number -> JsonPrimitive(valor)
    is Iterable<*> -> JsonArray(valor.map(::elemento))
    else -> error("Tipo sem conversão: ${valor::class}")
}

/** O servidor respondeu que não. [message] já vem pronta para a pessoa ler. [esperar]: segundos até poder repetir. */
class RecusaApi(val status: Int, val codigo: String, mensagem: String, val esperar: Int? = null) : Exception(mensagem) {
    /** Repetir mais tarde pode dar certo. */
    val passageira: Boolean get() = status >= 500 || status == 429 || status == 408
}

/** Sem internet ou sem resposta do servidor. */
class SemConexao(causa: Throwable? = null) :
    Exception("Sem internet agora. Verifique a conexão e tente de novo.", causa)

class Api(val servidor: String, private val http: OkHttpClient, private val sessao: Sessao) {
    private val renovando = Mutex()

    /** Chamado quando o servidor encerra a sessão. */
    var aoEncerrar: () -> Unit = {}

    suspend inline fun <reified T> ler(caminho: String): T = decodificar(pedir("GET", caminho))

    suspend inline fun <reified T> enviar(
        metodo: String,
        caminho: String,
        corpo: JsonElement? = null,
        chave: String? = null,
    ): T = decodificar(pedir(metodo, caminho, corpo?.toString(), chave))

    inline fun <reified T> decodificar(texto: String): T = json.decodeFromString(serializer<T>(), texto)

    /** Endereço completo de uma imagem do servidor. */
    fun imagem(caminho: String?): String? = caminho?.let { if (it.startsWith("/")) servidor + it else it }

    suspend fun pedir(metodo: String, caminho: String, corpo: String? = null, chave: String? = null): String =
        withContext(Dispatchers.IO) {
            if (sessao.acesso == null && sessao.conectada) renovar(null)
            val usado = sessao.acesso
            try {
                executar(metodo, caminho, corpo, chave, usado)
            } catch (e: RecusaApi) {
                if (e.status != 401 || !sessao.conectada) throw e
                renovar(usado)
                executar(metodo, caminho, corpo, chave, sessao.acesso)
            }
        }

    /** Entrar, criar conta e código por e-mail: a resposta abre a sessão neste aparelho. */
    suspend fun abrirSessao(caminho: String, corpo: JsonObject): Entrada = withContext(Dispatchers.IO) {
        val pedido = Request.Builder().url("$servidor/api/v1/auth/$caminho")
            .post(corpo.toString().toRequestBody(JSON)).build()
        chamar(pedido).use { guardarSessao(it) }
    }

    /** O e-mail da conta mudou: o servidor troca o código desta sessão. */
    suspend fun confirmarNovoEmail(codigo: String): Entrada = withContext(Dispatchers.IO) {
        renovando.withLock {
            val pedido = Request.Builder().url("$servidor/api/v1/auth/email/change/confirm")
                .header("Authorization", "Bearer ${sessao.acesso}")
                .header("Cookie", "$COOKIE=${sessao.renovacao()}")
                .post(corpo("code" to codigo).toString().toRequestBody(JSON)).build()
            chamar(pedido).use { guardarSessao(it) }
        }
    }

    /** No aparelho a saída vale na hora. No servidor, assim que houver internet. */
    suspend fun sair() {
        withContext(Dispatchers.IO) { sessao.sair() }
        concluirSaida()
    }

    suspend fun concluirSaida() = withContext(Dispatchers.IO) {
        val codigo = sessao.saidaPendente() ?: return@withContext
        try {
            chamar(comRenovacao("logout", codigo)).close()
            sessao.concluirSaida()
        } catch (_: SemConexao) {
        } catch (e: RecusaApi) {
            if (!e.passageira) sessao.concluirSaida()
        }
    }

    /** Uma renovação por vez: usar o mesmo código duas vezes encerraria a sessão. */
    private suspend fun renovar(acessoVencido: String?) = renovando.withLock {
        if (sessao.acesso != null && sessao.acesso != acessoVencido) return@withLock
        val renovacao = sessao.renovacao()
            ?: throw RecusaApi(401, "UNAUTHORIZED", "Entre na sua conta para continuar.")
        try {
            chamar(comRenovacao("refresh", renovacao)).use { guardarSessao(it) }
        } catch (e: RecusaApi) {
            if (e.status == 401) {
                sessao.encerrar()
                aoEncerrar()
            }
            throw e
        }
    }

    private fun comRenovacao(caminho: String, renovacao: String) =
        Request.Builder().url("$servidor/api/v1/auth/$caminho")
            .header("Cookie", "$COOKIE=$renovacao")
            .post(ByteArray(0).toRequestBody(null)).build()

    private fun guardarSessao(resposta: Response): Entrada {
        Cookie.parseAll(resposta.request.url, resposta.headers)
            .firstOrNull { it.name == COOKIE && it.value.isNotEmpty() }
            ?.let { sessao.guardar(it.value) }
        val entrada = decodificar<Entrada>(resposta.body.string())
        sessao.acesso = entrada.accessToken
        return entrada
    }

    private fun executar(metodo: String, caminho: String, corpo: String?, chave: String?, acesso: String?): String {
        val pedido = Request.Builder().url("$servidor/api/v1$caminho")
        if (acesso != null) pedido.header("Authorization", "Bearer $acesso")
        if (chave != null) pedido.header("Idempotency-Key", chave)
        // Senha, e-mail e aparelhos conectados: o servidor precisa saber qual é esta sessão, para não encerrá-la.
        if (caminho.startsWith("/auth/")) sessao.renovacao()?.let { pedido.header("Cookie", "$COOKIE=$it") }
        pedido.method(metodo, corpo?.toRequestBody(JSON) ?: if (metodo in COM_CORPO) ByteArray(0).toRequestBody(null) else null)
        return chamar(pedido.build()).use { it.body.string() }
    }

    private fun chamar(pedido: Request): Response {
        val resposta = try {
            http.newCall(pedido).execute()
        } catch (e: IOException) {
            throw SemConexao(e)
        }
        if (resposta.isSuccessful) return resposta
        throw resposta.use { recusa(it.code, runCatching { it.body.string() }.getOrDefault("")) }
    }

    private fun recusa(status: Int, texto: String): RecusaApi {
        val erro = try {
            json.parseToJsonElement(texto).jsonObject["error"]?.jsonObject
        } catch (_: SerializationException) {
            null
        } catch (_: IllegalArgumentException) {
            null
        }
        return RecusaApi(
            status,
            erro?.get("code")?.jsonPrimitive?.content ?: "HTTP_$status",
            erro?.get("message")?.jsonPrimitive?.content ?: "O servidor não respondeu como esperado. Tente de novo em instantes.",
            (erro?.get("details") as? JsonObject)?.get("retryAfter")?.jsonPrimitive?.intOrNull,
        )
    }

    private companion object {
        const val COOKIE = "grandfit_refresh"
        val JSON = "application/json; charset=utf-8".toMediaType()
        val COM_CORPO = setOf("POST", "PUT", "PATCH")
    }
}
