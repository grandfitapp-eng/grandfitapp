package app.grandfit.estado

import android.app.Application
import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.core.content.edit
import app.grandfit.dados.Api
import app.grandfit.dados.Arquivos
import app.grandfit.dados.CodigoEnviado
import app.grandfit.dados.Conta
import app.grandfit.dados.ContaConfirmada
import app.grandfit.dados.Diario
import app.grandfit.dados.Entrada
import app.grandfit.dados.Fila
import app.grandfit.dados.Internet
import app.grandfit.dados.PaginaAlimentos
import app.grandfit.dados.Perfil
import app.grandfit.dados.RecusaApi
import app.grandfit.dados.Receita
import app.grandfit.dados.Respostas
import app.grandfit.dados.Resumo
import app.grandfit.dados.SemConexao
import app.grandfit.dados.Sessao
import app.grandfit.dados.corpo
import app.grandfit.dados.elemento
import app.grandfit.dados.json
import app.grandfit.dados.jsonCompleto
import app.grandfit.dados.recalculado
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.encodeToJsonElement
import java.time.Instant
import kotlin.math.min

data class Aviso(
    val texto: String,
    val duracaoMs: Int = 5000,
    val acao: String? = null,
    val aoTocar: () -> Unit = {},
)

/**
 * O estado do app inteiro. Cada assunto tem a própria parte; aqui ficam a conta, o perfil, a
 * sincronização e os avisos. Vive enquanto o processo existir e só muda na linha principal.
 */
class Loja(app: Application, val api: Api, val arquivos: Arquivos, private val sessao: Sessao) {
    val escopo = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val aparelho = app.getSharedPreferences("aparelho", Context.MODE_PRIVATE)

    val internet = Internet(app, escopo)
    val fila = Fila(arquivos, api, escopo)
    val nav = Navegacao()

    /** O que estava guardado já foi lido. A tela de abertura espera por isto. */
    var pronta by mutableStateOf(false)
        private set
    var conta by mutableStateOf<Conta?>(null)
        private set
    var perfil by mutableStateOf(Perfil().recalculado())
        private set
    var tema by mutableStateOf(aparelho.getString(TEMA, null) ?: "system")
        private set
    var aviso by mutableStateOf<Aviso?>(null)
        private set
    var sincronizando by mutableStateOf(false)
        private set

    /** Aumenta quando a conta termina de sincronizar. */
    var sincronizacoes by mutableIntStateOf(0)
        private set

    /** Respostas da simulação, só na memória: quem cria a conta em seguida não digita de novo. */
    var simulacao: Respostas? = null
    private var configuracaoPendente by mutableStateOf(false)
    private var configuracaoAdiada by mutableStateOf(false)

    val temConta: Boolean get() = conta != null

    /** Sem conta, só as abas que funcionam. O convite para entrar fica no Perfil e em nenhum outro lugar. */
    val abas: List<Aba> get() = if (temConta) Aba.entries else listOf(Aba.Treino, Aba.Perfil)
    val aba: Aba get() = nav.aba.takeIf { it in abas } ?: Aba.Perfil
    val jaUsouConta: Boolean get() = aparelho.contains(ULTIMA_CONTA)

    /** A primeira configuração espera a pessoa terminar o que estiver fazendo. */
    val configurar: Boolean
        get() = configuracaoPendente && !configuracaoAdiada && conta != null &&
            nav.janelas.isEmpty() && nav.telas.isEmpty()

    private var tempoDoAviso: Job? = null
    private var novaTentativa: Job? = null
    private var tentativas = 0
    private var buscarDepois = false
    private var aberta = false

    // Ficam por último: ao nascer, já leem o que está declarado acima.
    val diario = DiarioLoja(this)
    val alimentos = AlimentosLoja(this)
    val progresso = ProgressoLoja(this)
    val treino = TreinoLoja(this, app)
    val comunidade = ComunidadeLoja(this)
    val lembretes = LembretesLoja(this, app)

    /** Pode ser chamada de novo quando a tela do app é recriada. */
    fun abrir() {
        if (aberta) return
        aberta = true
        escopo.launch {
            conta = if (sessao.conectada) arquivos.ler<Conta>(CONTA) else null
            fila.dono = conta?.id ?: aparelho.getString(ULTIMA_CONTA, null)
            arquivos.ler<Perfil>(PERFIL)?.let { perfil = it }
            diario.abrir()
            pronta = true
            fila.abrir()
            diario.abrirHistorico()
            alimentos.abrir()
            progresso.abrir()
            treino.abrir()
            comunidade.abrir()
            lembretes.abrir()
            if (internet.ligada) aoConectar()
        }
        fila.aoRecusar = { n ->
            avisar(
                if (n == 1) "Um registro não pôde ser salvo na sua conta"
                else "$n registros não puderam ser salvos na sua conta",
                4200,
            )
        }
        api.aoEncerrar = { escopo.launch { sessaoEncerrada() } }
        internet.acompanhar { escopo.launch { aoConectar() } }
    }

    /** O app voltou para a frente. */
    fun aoVoltar() {
        if (pronta && internet.ligada) escopo.launch { aoConectar() }
    }

    private suspend fun aoConectar() {
        api.concluirSaida()
        sincronizar()
    }

    /** Começa uma ação da pessoa sem prender a tela. */
    fun fazer(acao: suspend () -> Unit) {
        escopo.launch { acao() }
    }

    /* Avisos ------------------------------------------------------------------------------------- */

    fun avisar(texto: String, duracaoMs: Int = 2600, acao: String? = null, aoTocar: () -> Unit = {}) {
        val novo = Aviso(texto, duracaoMs, acao, aoTocar)
        aviso = novo
        tempoDoAviso?.cancel()
        tempoDoAviso = escopo.launch {
            delay(duracaoMs.toLong())
            if (aviso === novo) aviso = null
        }
    }

    fun fecharAviso() {
        tempoDoAviso?.cancel()
        aviso = null
    }

    /** Falso quando dá para seguir. Com conta e sem internet, avisa. */
    fun faltaInternet(): Boolean {
        if (internet.ligada) return false
        avisar("Você está sem internet. Tente de novo quando voltar.", 3200)
        return true
    }

    /* Tema e perfil ------------------------------------------------------------------------------ */

    fun mudarTema(novo: String) {
        guardarTema(novo)
        if (conta != null) escopo.launch { registrar("profile.update", corpo("themePreference" to novo)) }
    }

    private fun guardarTema(novo: String) {
        tema = novo
        aparelho.edit { putString(TEMA, novo) }
    }

    suspend fun trocarPerfil(novo: Perfil) {
        perfil = novo
        arquivos.guardarLogo(PERFIL, novo)
    }

    /**
     * Falso quando o servidor recusou a mudança: nada foi alterado e a pessoa já viu o motivo.
     * [recalcular] refaz as metas com os dados novos.
     */
    suspend fun mudarPerfil(novo: Perfil, mudancas: JsonObject, recalcular: Boolean = false): Boolean {
        val anterior = perfil
        trocarPerfil(if (recalcular) novo.recalculado() else novo)
        diario.resomar()
        val pedido = if (recalcular) JsonObject(mudancas + ("recalculate" to elemento(true))) else mudancas
        if (conta != null && internet.ligada) {
            try {
                trocarPerfil(api.enviar("PATCH", "/profile", pedido))
                diario.resomar()
                return true
            } catch (_: SemConexao) {
            } catch (e: RecusaApi) {
                if (!e.passageira) {
                    trocarPerfil(anterior)
                    diario.resomar()
                    avisar(e.message.orEmpty(), 4200)
                    return false
                }
            }
        }
        registrar("profile.update", pedido)
        return true
    }

    fun terminarConfiguracao(concluida: Boolean) {
        if (concluida) configuracaoPendente = false
        configuracaoAdiada = true // volta na próxima abertura, enquanto não terminar
        nav.irPara(Aba.Diario)
    }

    /* Sincronização ------------------------------------------------------------------------------ */

    suspend fun registrar(op: String, dados: JsonObject) {
        fila.registrar(op, dados)
        if (conta != null && internet.ligada) escopo.launch { enviar() }
    }

    suspend fun enviar() {
        if (conta == null || !internet.ligada) return
        fila.enviar()
        if (buscarDepois && fila.pendentes == 0) sincronizar()
    }

    /** O que o servidor respondeu a um pedido feito em [marca] já está velho? */
    fun mudouDesde(marca: Long): Boolean = (fila.marca != marca || fila.pendentes > 0).also { if (it) buscarOutraVez() }

    /** Houve registro durante a busca: a resposta já está velha. Envia o novo e busca outra vez. */
    fun buscarOutraVez() {
        buscarDepois = true
        escopo.launch { enviar() }
    }

    suspend fun sincronizar() {
        if (conta == null || !internet.ligada || sincronizando) return
        novaTentativa?.cancel()
        sincronizando = true
        try {
            buscarDepois = false
            fila.enviar()
            // Ainda há algo só neste aparelho: baixar agora esconderia esse registro.
            if (fila.pendentes > 0) {
                buscarDepois = true
                return
            }
            val marca = fila.marca
            coroutineScope {
                val novoPerfil = async { api.ler<Perfil>("/profile") }
                val dia = async { api.ler<Diario>("/diary?date=${diario.dia}") }
                val receitas = async { api.ler<List<Receita>>("/recipes") }
                val resumo = async { api.ler<Resumo>("/analytics/summary?range=${progresso.periodo}") }
                val comidas = async { api.ler<PaginaAlimentos>("/foods/search?q=&filter=all&page=1&pageSize=30") }
                val p = novoPerfil.await()
                val d = dia.await()
                val r = receitas.await()
                val s = resumo.await()
                val c = comidas.await()
                if (fila.marca != marca) {
                    buscarDepois = true
                    return@coroutineScope
                }
                trocarPerfil(p)
                configuracaoPendente = !p.onboardingCompleted || p.trainingDaysPerWeek == null
                guardarTema(p.themePreference)
                diario.receber(d)
                alimentos.receber(r, c.data)
                progresso.receber(s)
            }
            tentativas = 0
            if (!buscarDepois) {
                treino.buscar()
                lembretes.buscar()
                sincronizacoes += 1
            }
        } catch (_: SemConexao) {
            tentarMaisTarde()
        } catch (e: RecusaApi) {
            if (e.passageira) tentarMaisTarde()
        } finally {
            sincronizando = false
        }
        if (buscarDepois) escopo.launch { enviar() }
    }

    /** O servidor não respondeu: tenta de novo sozinho, cada vez com mais intervalo. */
    private fun tentarMaisTarde() {
        val espera = min(4000L shl min(tentativas, 6), 120_000L)
        tentativas += 1
        novaTentativa = escopo.launch {
            delay(espera)
            escopo.launch { sincronizar() }
        }
    }

    /* Conta -------------------------------------------------------------------------------------- */

    suspend fun criarConta(nome: String, email: String, senha: String) {
        val entrada = api.abrirSessao("register", corpo("email" to email, "password" to senha, "displayName" to nome))
        entrar(entrada, nova = true)
        // Só o nome e o tema: os números de exemplo ficam de fora, a primeira configuração pergunta o resto.
        mudarPerfil(
            perfil.copy(displayName = nome),
            corpo("displayName" to nome, "themePreference" to tema),
        )
        sincronizar()
        nav.fecharJanelas()
        if (entrada.verificationEmailSent) {
            nav.abrir(Janela.Conta(Entrar.ConfirmarEmail))
            avisar("Código de confirmação enviado para o seu e-mail", 3200)
        }
    }

    suspend fun entrarComSenha(email: String, senha: String) =
        concluirEntrada(api.abrirSessao("login", corpo("email" to email, "password" to senha)), "Bem-vindo de volta")

    suspend fun entrarComCodigo(email: String, codigo: String) =
        concluirEntrada(api.abrirSessao("otp/verify", corpo("email" to email, "code" to codigo)), "Bem-vindo")

    suspend fun trocarSenhaComCodigo(email: String, codigo: String, senha: String) {
        concluirEntrada(
            api.abrirSessao("password/reset", corpo("email" to email, "code" to codigo, "newPassword" to senha)),
            null,
        )
        avisar("Senha redefinida e outras sessões encerradas", 3200)
    }

    /** Pede um código por e-mail: `resend-verification`, `otp/request` ou `password/forgot`. */
    suspend fun pedirCodigo(caminho: String, email: String): CodigoEnviado =
        api.enviar("POST", "/auth/$caminho", corpo("email" to email))

    suspend fun confirmarEmail(codigo: String) {
        val r = api.enviar<ContaConfirmada>("POST", "/auth/verify-email", corpo("code" to codigo, "email" to conta?.email))
        trocarConta(r.user)
        avisar("E-mail confirmado", 3000)
    }

    suspend fun pedirNovoEmail(novo: String, senha: String): CodigoEnviado {
        val r = api.enviar<CodigoEnviado>("POST", "/auth/email/change/request", corpo("newEmail" to novo, "currentPassword" to senha))
        conta?.let { trocarConta(it.copy(pendingEmail = novo.trim().lowercase())) }
        return r
    }

    suspend fun confirmarNovoEmail(codigo: String) {
        trocarConta(api.confirmarNovoEmail(codigo).user)
        avisar("E-mail atualizado e confirmado", 3000)
    }

    /** O que a pessoa registrou, para ela guardar. `json` ou `csv`. */
    suspend fun exportar(formato: String): String {
        if (conta != null && internet.ligada) {
            try {
                enviar()
                return api.pedir("GET", "/account/export?format=$formato")
            } catch (_: SemConexao) {
            } catch (_: RecusaApi) {
            }
        }
        return withContext(Dispatchers.Default) { if (formato == "csv") csvLocal() else jsonLocal() }
    }

    private fun jsonLocal(): String = json.encodeToString(
        corpo(
            "exportedAt" to Instant.now().toString(),
            "profile" to jsonCompleto.encodeToJsonElement(perfil),
            "diaryDays" to jsonCompleto.encodeToJsonElement(diario.dias.values.sortedBy { it.date }),
            "weights" to jsonCompleto.encodeToJsonElement(progresso.pesagens),
            "workoutRoutines" to jsonCompleto.encodeToJsonElement(treino.fichas),
            "workoutSessions" to jsonCompleto.encodeToJsonElement(treino.treinos),
        ),
    )

    private fun csvLocal(): String = buildString {
        fun aspas(t: String) = "\"${t.replace("\"", "\"\"")}\""
        append("data,alimento,porcao,gramas,kcal,proteina_g,carbo_g,gordura_g")
        for (d in diario.dias.values.sortedBy { it.date }) for (i in d.meals.flatMap { it.entries }) {
            append("\n${d.date},${aspas(i.foodName)},${aspas(i.servingLabel)},${i.gramsTotal},${i.kcal},${i.proteinG},${i.carbsG},${i.fatG}")
        }
    }

    private suspend fun concluirEntrada(entrada: Entrada, saudacao: String?) {
        entrar(entrada, nova = false)
        sincronizar()
        nav.fecharJanelas()
        if (saudacao != null) avisar("$saudacao, ${entrada.user.displayName}", 3000)
    }

    /**
     * Associa o aparelho à conta. O que foi registrado antes de entrar sobe para ela na próxima
     * sincronização. Se a última conta usada aqui era outra, os dados dela saem primeiro.
     */
    private suspend fun entrar(entrada: Entrada, nova: Boolean) {
        val anterior = aparelho.getString(ULTIMA_CONTA, null)
        if (anterior != null && anterior != entrada.user.id) limparAparelho()
        // Ajustes feitos sem conta não substituem os de quem já tinha uma.
        val substituidos = if (nova) setOf("profile.update") else setOf("profile.update", "workout_prefs.update")
        fila.descartar { it.ownerId == null && it.op in substituidos }
        aparelho.edit { putString(ULTIMA_CONTA, entrada.user.id) }
        fila.dono = entrada.user.id
        configuracaoAdiada = false
        trocarConta(entrada.user)
        nav.aoEntrarNaConta()
    }

    suspend fun trocarConta(nova: Conta) {
        conta = nova
        arquivos.guardar(CONTA, nova)
        if (perfil.email != nova.email || perfil.displayName != nova.displayName) {
            trocarPerfil(perfil.copy(email = nova.email, displayName = nova.displayName))
        }
    }

    suspend fun sair() {
        enviar()
        api.sair()
        esquecerConta()
        nav.fecharTelas()
        avisar("Você saiu da conta")
    }

    /** O servidor encerrou a sessão. O que está guardado continua, à espera da mesma conta. */
    private suspend fun sessaoEncerrada() {
        if (conta == null) return
        esquecerConta()
        nav.fecharTelas()
        avisar("Sua sessão terminou. Entre de novo para continuar.", 4200)
    }

    private suspend fun esquecerConta() {
        conta = null
        configuracaoPendente = false
        configuracaoAdiada = false
        novaTentativa?.cancel()
        arquivos.apagar(CONTA)
        arquivos.apagar(RESPOSTAS)
        lembretes.desligar()
    }

    /** Falso quando não foi possível excluir. */
    suspend fun excluirConta(): Boolean {
        if (conta != null) {
            if (!internet.ligada) {
                avisar("Conecte-se à internet para excluir sua conta", 3600)
                return false
            }
            try {
                api.pedir("DELETE", "/account")
            } catch (_: SemConexao) {
                avisar(NAO_EXCLUIU, 3600)
                return false
            } catch (_: RecusaApi) {
                avisar(NAO_EXCLUIU, 3600)
                return false
            }
        }
        val id = conta?.id
        sessao.encerrar()
        esquecerConta()
        fila.descartar { it.ownerId == null || it.ownerId == id }
        limparAparelho()
        aparelho.edit { remove(ULTIMA_CONTA) }
        fila.dono = null
        nav.fecharTelas()
        avisar("Conta e dados removidos definitivamente", 3200)
        return true
    }

    /** Mantém só o que outra conta ainda não conseguiu enviar. */
    private suspend fun limparAparelho() {
        arquivos.limpar(manter = setOf(Fila.PASTA))
        perfil = Perfil(themePreference = tema).recalculado()
        diario.zerar()
        alimentos.zerar()
        progresso.zerar()
        treino.zerar()
        comunidade.zerar()
        lembretes.zerar()
    }

    companion object {
        private const val TEMA = "tema"
        private const val ULTIMA_CONTA = "ultima_conta"
        private const val CONTA = "conta.json"
        private const val PERFIL = "perfil.json"
        const val RESPOSTAS = "configuracao.json"
        private const val NAO_EXCLUIU = "Não foi possível excluir a conta agora. Tente de novo em instantes."
    }
}
