package app.grandfit.ui.janelas

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts.CreateDocument
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.autofill.ContentType
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import app.grandfit.dados.Conta
import app.grandfit.dados.MESES
import app.grandfit.dados.SessaoAberta
import app.grandfit.dados.SessoesAbertas
import app.grandfit.dados.corpo
import app.grandfit.ui.Botao
import app.grandfit.ui.CURTA
import app.grandfit.ui.Divisa
import app.grandfit.ui.Fase
import app.grandfit.ui.Folha
import app.grandfit.ui.Icone
import app.grandfit.ui.Icones
import app.grandfit.ui.LadoALado
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.Pilula
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.cores
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.Serializable
import java.io.IOException
import java.time.OffsetDateTime
import java.time.ZoneId

private enum class Parte { Email, Senha, Sessoes }

@Serializable
private data class SenhaTrocada(val message: String = "")

@Serializable
private data class Encerradas(val revokedCount: Int = 0)

@Composable
fun Seguranca() {
    val loja = LocalLoja.current
    val conta = loja.conta ?: return
    val c = cores
    val p = lembrarPedido()
    var parte by remember { mutableStateOf(Parte.Email) }
    var codigo by remember { mutableStateOf("") }
    var novoEmail by remember { mutableStateOf(conta.pendingEmail.orEmpty()) }
    var senhaDoEmail by remember { mutableStateOf("") }
    var codigoNovo by remember { mutableStateOf("") }
    var esperandoCodigo by remember { mutableStateOf(conta.pendingEmail != null) }
    var senhaAtual by remember { mutableStateOf("") }
    var novaSenha by remember { mutableStateOf("") }
    var sessoes by remember { mutableStateOf<List<SessaoAberta>?>(null) }

    suspend fun buscarSessoes() {
        sessoes = loja.api.ler<SessoesAbertas>("/auth/sessions").sessions
    }

    fun trocarEmail() {
        p.limpar()
        p.erro = when {
            esperandoCodigo && codigoNovo.length != 6 -> "Informe o código de 6 dígitos enviado ao novo e-mail."
            !esperandoCodigo && !emailValido(novoEmail) -> "Informe o novo e-mail completo, como voce@email.com."
            !esperandoCodigo && senhaDoEmail.isEmpty() -> "Informe sua senha atual."
            else -> null
        }
        if (p.erro != null) return
        p.fazer {
            if (esperandoCodigo) {
                loja.confirmarNovoEmail(codigoNovo)
                codigoNovo = ""
                novoEmail = ""
                esperandoCodigo = false
                p.recado = "Seu endereço de e-mail foi atualizado e confirmado."
            } else {
                val r = loja.pedirNovoEmail(novoEmail.trim(), senhaDoEmail)
                senhaDoEmail = ""
                esperandoCodigo = true
                p.esperar(r)
                p.recado = r.message
            }
        }
    }

    fun trocarSenha() {
        p.limpar()
        p.erro = if (senhaAtual.isEmpty()) "Informe sua senha atual." else if (novaSenha.length < 8) SENHA_CURTA else null
        if (p.erro != null) return
        p.fazer {
            val r = loja.api.enviar<SenhaTrocada>("POST", "/auth/password/change", corpo("currentPassword" to senhaAtual, "newPassword" to novaSenha))
            senhaAtual = ""
            novaSenha = ""
            p.recado = r.message
        }
    }

    val outras = sessoes.orEmpty().count { !it.isCurrent }
    val fase = if (p.trabalhando) Fase.Trabalhando else Fase.Parado
    Folha(
        "Conta e segurança", conta.email,
        rodape = {
            when (parte) {
                Parte.Email -> {
                    val texto = if (esperandoCodigo) "Confirmar novo e-mail" else if (conta.emailVerified) "Enviar código para o novo e-mail" else "Alterar endereço de e-mail"
                    // Com o e-mail atual por confirmar, a ação principal é a de cima.
                    if (conta.emailVerified) Botao(texto, fase = fase, trabalhando = "Aguarde...", aoTocar = ::trocarEmail)
                    else BotaoCalmo(texto, altura = 50.dp, tamanho = 15.5f, raio = 14, ligado = !p.trabalhando, aoTocar = ::trocarEmail)
                }
                Parte.Senha -> Botao("Atualizar senha", fase = fase, aoTocar = ::trocarSenha)
                Parte.Sessoes ->
                    if (outras > 0) {
                        Botao("Encerrar outras sessões ($outras)", fase = fase, trabalhando = "Encerrando...", cor = c.signalOver) {
                            p.fazer {
                                val n = loja.api.enviar<Encerradas>("POST", "/auth/sessions/revoke-others").revokedCount
                                buscarSessoes()
                                loja.avisar(if (n == 0) "Nenhuma outra sessão ativa" else if (n == 1) "1 sessão encerrada" else "$n sessões encerradas", 2800)
                            }
                        }
                    } else {
                        BotaoCalmo("Apenas este aparelho conectado", altura = 50.dp, tamanho = 15.5f, raio = 14, cor = c.inkSecondary, ligado = false) {}
                    }
            }
        },
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Segmentos(listOf(Parte.Email to "E-mail", Parte.Senha to "Senha", Parte.Sessoes to "Sessões"), parte, "Seção de segurança da conta") {
                parte = it
                p.limpar()
                if (it == Parte.Sessoes) p.fazer { buscarSessoes() }
            }
            Recado(p.erro, erro = true)
            Recado(p.recado, erro = false)
            when (parte) {
                Parte.Email -> {
                    EmailAtual(conta, codigo, { codigo = it }, p) {
                        p.limpar()
                        if (codigo.length != 6) p.erro = "Digite os 6 dígitos enviados para o seu e-mail."
                        else p.fazer {
                            loja.confirmarEmail(codigo)
                            codigo = ""
                            p.recado = "E-mail confirmado."
                        }
                    }
                    Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(12.dp)) {
                        Column {
                            Titulo("Alterar endereço de e-mail", 15f)
                            Texto(
                                if (esperandoCodigo) "Digite o código enviado para $novoEmail" else "Enviaremos um código de confirmação para o novo endereço antes de trocar.",
                                12.5f, Modifier.padding(top = 2.dp), cor = c.inkSecondary, altura = MEDIA,
                            )
                        }
                        if (esperandoCodigo) {
                            CampoCodigo(codigoNovo, { codigoNovo = it }, "Código enviado ao novo e-mail", !p.trabalhando, ::trocarEmail)
                            Pilula("Informar outro e-mail", cor = c.inkSecondary, tamanho = 13f, lados = 0.dp) {
                                esperandoCodigo = false
                                codigoNovo = ""
                            }
                        } else {
                            CampoConta("Novo e-mail", novoEmail, { novoEmail = it }, ContentType.EmailAddress, "novo@email.com", KeyboardType.Email, 46.dp, c.bgCanvas)
                            CampoConta("Confirme sua senha atual", senhaDoEmail, { senhaDoEmail = it }, ContentType.Password, "", KeyboardType.Password, 46.dp, c.bgCanvas, aoConcluir = ::trocarEmail)
                        }
                    }
                }
                Parte.Senha -> Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(14.dp)) {
                    Texto("Ao atualizar sua senha, todas as outras sessões serão encerradas e enviaremos um aviso para o seu e-mail.", 13f, cor = c.inkSecondary, altura = 1.6f)
                    CampoConta("Senha atual", senhaAtual, { senhaAtual = it }, ContentType.Password, tipo = KeyboardType.Password, fundo = c.bgCanvas)
                    CampoConta("Nova senha (mínimo 8 caracteres)", novaSenha, { novaSenha = it }, ContentType.NewPassword, tipo = KeyboardType.Password, fundo = c.bgCanvas, aoConcluir = ::trocarSenha)
                }
                Parte.Sessoes -> Sessoes(sessoes, p.trabalhando) { s ->
                    p.fazer {
                        loja.api.pedir("DELETE", "/auth/sessions/${Uri.encode(s.familyId)}")
                        sessoes = sessoes?.filterNot { it.familyId == s.familyId }
                        loja.avisar("Sessão encerrada", 2400)
                    }
                }
            }
        }
    }
}

@Composable
private fun EmailAtual(conta: Conta, codigo: String, aoMudar: (String) -> Unit, p: Pedido, confirmar: () -> Unit) {
    val loja = LocalLoja.current
    val c = cores
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(12.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Texto("E-mail atual", 12f, peso = 500, cor = c.inkSecondary)
                Texto(conta.email, 15f, peso = 600)
            }
            if (conta.emailVerified) Selo("Verificado", c.signalSuccessSoft, c.signalSuccess, Icones.checkCircleDuotone)
            else Selo("Pendente", c.mealBreakfastSoft, c.mealBreakfast)
        }
        if (!conta.emailVerified) {
            Divisa()
            CampoCodigo(codigo, aoMudar, "Confirmar este e-mail (6 dígitos)", !p.trabalhando, confirmar)
            LadoALado(noFim = true) {
                Reenviar(p, "Enviar novo código") {
                    p.fazer {
                        p.esperar(loja.pedirCodigo("resend-verification", conta.email))
                        p.recado = "Enviamos um novo código de 6 dígitos para o seu e-mail."
                    }
                }
                Pilula("Confirmar", fundo = c.accentFill, cor = c.onAccent, tamanho = 14f, lados = 16.dp, ligado = codigo.length == 6 && !p.trabalhando, aoTocar = confirmar)
            }
        }
    }
}

@Composable
fun Selo(texto: String, fundo: Color, cor: Color, icone: Icone? = null) = Row(
    Modifier.fundo(fundo, Pilula).padding(horizontal = 10.dp, vertical = 4.dp), Arrangement.spacedBy(4.dp), Alignment.CenterVertically,
) {
    if (icone != null) Simbolo(icone, 14, cor)
    Texto(texto, 12f, peso = 600, cor = cor, altura = CURTA)
}

@Composable
private fun Sessoes(sessoes: List<SessaoAberta>?, buscando: Boolean, encerrar: (SessaoAberta) -> Unit) = Column(Modifier.fillMaxWidth().grupo()) {
    val c = cores
    if (sessoes.isNullOrEmpty()) {
        Texto(if (buscando) "Carregando sessões ativas..." else "Nenhuma sessão ativa encontrada.", 14f, Modifier.padding(16.dp), cor = c.inkSecondary)
    }
    sessoes?.forEachIndexed { i, s ->
        if (i > 0) Divisa()
        Row(Modifier.padding(horizontal = 16.dp, vertical = 14.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Texto(s.deviceLabel, 14.5f, peso = 600)
                Texto("${s.ipPrefix?.let { "$it · " }.orEmpty()}Último acesso ${quando(s.lastUsedAt)}", 12f, Modifier.padding(top = 2.dp), cor = c.inkSecondary)
            }
            if (s.isCurrent) Selo("Este aparelho", c.accentSoft, c.accent)
            else Pilula("Encerrar", fundo = c.signalOverSoft, cor = c.signalOver, tamanho = 12.5f, rotulo = "Encerrar ${s.deviceLabel}", ligado = !buscando) { encerrar(s) }
        }
    }
}

private fun quando(iso: String): String = runCatching {
    val t = OffsetDateTime.parse(iso).atZoneSameInstant(ZoneId.systemDefault())
    "%d %s, %02d:%02d".format(t.dayOfMonth, MESES[t.monthValue - 1], t.hour, t.minute)
}.getOrDefault("")

/** Levar os dados embora ou apagar tudo. */
@Composable
fun Privacidade() {
    val loja = LocalLoja.current
    val c = cores
    val context = LocalContext.current
    var confirmar by remember { mutableStateOf(false) }
    var ocupado by remember { mutableStateOf(false) }

    fun guardar(uri: Uri?, formato: String) {
        if (uri == null || ocupado) return
        ocupado = true
        loja.fazer {
            try {
                val texto = loja.exportar(formato)
                withContext(Dispatchers.IO) {
                    val saida = context.contentResolver.openOutputStream(uri) ?: throw IOException()
                    saida.bufferedWriter().use { it.write(texto) }
                }
                loja.avisar("Seus dados foram salvos no arquivo", 3000)
            } catch (_: IOException) {
                loja.avisar("Não foi possível salvar o arquivo. Escolha outro lugar.", 3600)
            } finally {
                ocupado = false
            }
        }
    }
    val emJson = rememberLauncherForActivityResult(CreateDocument("application/json")) { guardar(it, "json") }
    val emCsv = rememberLauncherForActivityResult(CreateDocument("text/csv")) { guardar(it, "csv") }

    Folha("Privacidade e dados", "Seus dados pertencem a você, como garante a LGPD") {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(12.dp)) {
                Titulo("Exportar seus dados", 15f)
                Texto("Baixe todo o histórico de refeições, treinos, pesos e medidas em formato aberto.", 13f, cor = c.inkSecondary, altura = MEDIA)
                Row(Modifier.height(IntrinsicSize.Min), Arrangement.spacedBy(10.dp)) {
                    BotaoCalmo("Baixar JSON", Modifier.weight(1f).fillMaxHeight(), Icones.downloadSimpleDuotone, c.accentSoft, c.accent, ligado = !ocupado) { emJson.launch("grandfit-dados.json") }
                    BotaoCalmo("Baixar CSV", Modifier.weight(1f).fillMaxHeight(), Icones.downloadSimpleDuotone, ligado = !ocupado) { emCsv.launch("grandfit-dados.csv") }
                }
            }
            Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(12.dp)) {
                Texto("Excluir conta e dados", 15f, peso = 600, cor = c.signalOver)
                Texto("Remove permanentemente seu histórico neste aparelho e na nuvem. Esta ação não pode ser desfeita.", 13f, cor = c.inkSecondary, altura = MEDIA)
                if (!confirmar) {
                    BotaoCalmo("Quero excluir meus dados", fundo = c.signalOverSoft, cor = c.signalOver) { confirmar = true }
                } else {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        BotaoCalmo("Cancelar", Modifier.weight(1f)) { confirmar = false }
                        BotaoCalmo("Confirmar exclusão", Modifier.weight(1f), fundo = c.signalOver, cor = Color.White, ligado = !ocupado) {
                            ocupado = true
                            loja.fazer {
                                loja.excluirConta()
                                ocupado = false
                            }
                        }
                    }
                }
            }
        }
    }
}
