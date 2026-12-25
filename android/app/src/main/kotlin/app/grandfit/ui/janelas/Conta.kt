package app.grandfit.ui.janelas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.MutableIntState
import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.autofill.ContentType
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.platform.LocalClipboard
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.contentType
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import app.grandfit.dados.CodigoEnviado
import app.grandfit.dados.RecusaApi
import app.grandfit.dados.SemConexao
import app.grandfit.estado.Entrar
import app.grandfit.estado.Loja
import app.grandfit.ui.Botao
import app.grandfit.ui.Campo
import app.grandfit.ui.Entrando
import app.grandfit.ui.Fase
import app.grandfit.ui.Folha
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.NomeDoCampo
import app.grandfit.ui.Pilula
import app.grandfit.ui.Quadro
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Texto
import app.grandfit.ui.contorno
import app.grandfit.ui.cores
import app.grandfit.ui.estilo
import app.grandfit.ui.fecharEsta
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlin.math.min

/** Um pedido por vez ao servidor, com o motivo na tela quando ele recusa. */
@Stable
class Pedido(private val loja: Loja, private val espera: MutableIntState) {
    var erro by mutableStateOf<String?>(null)
    var recado by mutableStateOf<String?>(null)
    var trabalhando by mutableStateOf(false)
        private set
    val segundos: Int get() = espera.intValue

    fun limpar() {
        erro = null
        recado = null
    }

    fun esperar(codigo: CodigoEnviado) {
        espera.intValue = if (codigo.cooldownSeconds > 0) codigo.cooldownSeconds else 60
    }

    fun fazer(acao: suspend () -> Unit) {
        if (trabalhando) return
        limpar()
        trabalhando = true
        loja.fazer {
            try {
                acao()
            } catch (e: RecusaApi) {
                erro = e.message
                if (e.status == 429 && e.esperar != null) espera.intValue = min(e.esperar, 300)
            } catch (_: SemConexao) {
                erro = "Não foi possível conectar ao servidor. Tente novamente."
            } finally {
                trabalhando = false
            }
        }
    }
}

@Composable
fun lembrarPedido(espera: Int = 0): Pedido {
    val loja = LocalLoja.current
    val segundos = remember { mutableIntStateOf(espera) }
    LaunchedEffect(segundos.intValue > 0) {
        while (segundos.intValue > 0) {
            delay(1000)
            segundos.intValue -= 1
        }
    }
    return remember { Pedido(loja, segundos) }
}

private const val FALTA_CODIGO = "Digite os 6 dígitos enviados para o seu e-mail."
const val SENHA_CURTA = "A nova senha deve ter pelo menos 8 caracteres."
private val EMAIL = Regex("^\\S+@\\S+\\.\\S+$")

fun emailValido(texto: String) = EMAIL.matches(texto.trim())

/** Criar conta, entrar, entrar com código, trocar a senha esquecida e confirmar o e-mail. */
@Composable
fun Conta(vista: Entrar) {
    val loja = LocalLoja.current
    val fechar = fecharEsta()
    val p = lembrarPedido(if (vista == Entrar.ConfirmarEmail) 60 else 0)
    var agora by remember { mutableStateOf(vista) }
    var nome by remember { mutableStateOf("") }
    var email by remember { mutableStateOf(loja.conta?.email.orEmpty()) }
    var senha by remember { mutableStateOf("") }
    var novaSenha by remember { mutableStateOf("") }
    var codigo by remember { mutableStateOf("") }
    var enviado by remember { mutableStateOf(false) }

    fun ir(para: Entrar) {
        agora = para
        codigo = ""
        enviado = false
        p.limpar()
    }

    fun pedirCodigo() = p.fazer {
        val r = loja.pedirCodigo(
            when (agora) {
                Entrar.ConfirmarEmail -> "resend-verification"
                Entrar.Codigo -> "otp/request"
                else -> "password/forgot"
            },
            email.trim(),
        )
        enviado = true
        p.esperar(r)
        p.recado = r.message
    }

    fun enviar() {
        val comCodigo = agora == Entrar.ConfirmarEmail || enviado
        p.limpar()
        p.erro = when {
            agora == Entrar.CriarConta && nome.isBlank() -> "Informe seu nome."
            agora != Entrar.ConfirmarEmail && !emailValido(email) -> "Informe seu e-mail completo, como voce@email.com."
            agora == Entrar.CriarConta && senha.length < 8 -> "A senha deve ter pelo menos 8 caracteres."
            agora == Entrar.Senha && senha.isEmpty() -> "Informe sua senha."
            comCodigo && codigo.length != 6 -> FALTA_CODIGO
            agora == Entrar.Esqueci && enviado && novaSenha.length < 8 -> SENHA_CURTA
            else -> null
        }
        if (p.erro != null) return
        if (agora == Entrar.Codigo && !enviado || agora == Entrar.Esqueci && !enviado) return pedirCodigo()
        p.fazer {
            when (agora) {
                Entrar.CriarConta -> try {
                    loja.criarConta(nome.trim(), email.trim(), senha)
                } catch (e: RecusaApi) {
                    if (e.status != 403) throw e
                    p.erro = "O cadastro de novas contas ainda está fechado. Se você já tem uma, toque em “Já tenho conta”."
                }
                Entrar.Senha -> loja.entrarComSenha(email.trim(), senha)
                Entrar.Codigo -> loja.entrarComCodigo(email.trim(), codigo)
                Entrar.Esqueci -> loja.trocarSenhaComCodigo(email.trim(), codigo, novaSenha)
                Entrar.ConfirmarEmail -> {
                    loja.confirmarEmail(codigo)
                    fechar()
                }
            }
        }
    }

    Folha(
        when (agora) {
            Entrar.CriarConta -> "Criar conta"
            Entrar.Senha -> "Entrar"
            Entrar.Codigo -> "Entrar com código"
            Entrar.Esqueci -> "Redefinir senha"
            Entrar.ConfirmarEmail -> "Confirmar e-mail"
        },
        when (agora) {
            Entrar.CriarConta, Entrar.Senha -> "Sincronize seu diário na nuvem"
            Entrar.Codigo -> if (enviado) "Digite os 6 dígitos enviados ao seu e-mail" else "Acesse sem senha com código de uso único"
            Entrar.Esqueci -> if (enviado) "Digite o código e escolha sua nova senha" else "Enviaremos um código de 6 dígitos no e-mail"
            Entrar.ConfirmarEmail -> "Proteja sua conta e a recuperação de acesso"
        },
        rodape = {
            Botao(
                when (agora) {
                    Entrar.CriarConta -> "Criar conta e continuar"
                    Entrar.Senha -> "Entrar"
                    Entrar.Codigo -> if (enviado) "Confirmar e entrar" else "Enviar código por e-mail"
                    Entrar.Esqueci -> if (enviado) "Salvar nova senha" else "Enviar código de recuperação"
                    Entrar.ConfirmarEmail -> "Confirmar e-mail"
                },
                fase = if (p.trabalhando) Fase.Trabalhando else Fase.Parado, trabalhando = "Aguarde...", aoTocar = ::enviar,
            )
        },
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            when (agora) {
                Entrar.CriarConta, Entrar.Senha ->
                    Segmentos(listOf(Entrar.CriarConta to "Criar conta", Entrar.Senha to "Já tenho conta"), agora, "Tipo de acesso", aoMudar = ::ir)
                Entrar.Codigo, Entrar.Esqueci ->
                    Pilula("Voltar para entrar com senha", icone = Icones.arrowLeftBold, tamanhoIcone = 14, cor = cores.accent, lados = 0.dp) { ir(Entrar.Senha) }
                Entrar.ConfirmarEmail -> Unit
            }
            Recado(p.erro, erro = true)
            Recado(p.recado, erro = false, Icones.envelopeSimpleDuotone)
            when (agora) {
                Entrar.CriarConta -> {
                    CampoConta("Seu nome", nome, { nome = it }, ContentType.PersonFullName, "Ex.: Marina Silva")
                    CampoConta("E-mail", email, { email = it }, ContentType.NewUsername + ContentType.EmailAddress, "voce@email.com", KeyboardType.Email)
                    CampoConta("Senha (mínimo 8 caracteres)", senha, { senha = it }, ContentType.NewPassword, tipo = KeyboardType.Password, aoConcluir = ::enviar)
                }
                Entrar.Senha -> {
                    CampoConta("E-mail", email, { email = it }, ContentType.Username + ContentType.EmailAddress, "voce@email.com", KeyboardType.Email)
                    CampoConta(
                        "Senha", senha, { senha = it }, ContentType.Password, tipo = KeyboardType.Password, aoConcluir = ::enviar,
                        depois = { Pilula("Esqueci minha senha", cor = cores.accent, tamanho = 13f, altura = 32.dp, lados = 0.dp) { ir(Entrar.Esqueci) } },
                    )
                    Pilula("Entrar com código por e-mail", Modifier.align(Alignment.CenterHorizontally), Icones.envelopeSimpleDuotone, 18, cor = cores.accent, tamanho = 14f) { ir(Entrar.Codigo) }
                }
                Entrar.ConfirmarEmail -> {
                    Row(Modifier.fillMaxWidth().grupo().padding(14.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
                        Quadro(Icones.envelopeSimpleDuotone, cores.accentSoft, cores.accent, 40, tamanho = 20)
                        Column {
                            Texto(email, 13.5f, peso = 600)
                            Texto("Digite o código de 6 dígitos enviado para sua caixa de entrada", 12.5f, cor = cores.inkSecondary, altura = MEDIA)
                        }
                    }
                    CampoCodigo(codigo, { codigo = it }, ligado = !p.trabalhando, aoConcluir = ::enviar)
                    ReenviarE(p, ::pedirCodigo, "Confirmar depois", fechar)
                }
                Entrar.Codigo, Entrar.Esqueci -> {
                    CampoConta(
                        "E-mail da conta", email, { email = it }, ContentType.Username + ContentType.EmailAddress, "voce@email.com", KeyboardType.Email,
                        ligado = !enviado, aoConcluir = ::enviar,
                    )
                    if (enviado) {
                        CampoCodigo(
                            codigo, { codigo = it }, if (agora == Entrar.Esqueci) "Código de recuperação (6 dígitos)" else "Código de 6 dígitos",
                            ligado = !p.trabalhando, aoConcluir = if (agora == Entrar.Codigo) ::enviar else null,
                        )
                        if (agora == Entrar.Esqueci) {
                            CampoConta("Nova senha (mínimo 8 caracteres)", novaSenha, { novaSenha = it }, ContentType.NewPassword, tipo = KeyboardType.Password, aoConcluir = ::enviar)
                        }
                        ReenviarE(p, ::pedirCodigo, "Trocar e-mail") {
                            enviado = false
                            codigo = ""
                            p.limpar()
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun ReenviarE(p: Pedido, reenviar: () -> Unit, outra: String, aoTocarOutra: () -> Unit) =
    Row(Modifier.fillMaxWidth(), Arrangement.SpaceBetween, Alignment.CenterVertically) {
        Reenviar(p, "Reenviar código", reenviar)
        Pilula(outra, cor = cores.inkSecondary, lados = 0.dp, aoTocar = aoTocarOutra)
    }

@Composable
fun Reenviar(p: Pedido, texto: String, reenviar: () -> Unit) = Pilula(
    if (p.segundos > 0) "Reenviar em ${p.segundos} s" else texto, cor = cores.accent, lados = 0.dp,
    ligado = p.segundos == 0 && !p.trabalhando, aoTocar = reenviar,
)

/** Campo que o gerenciador de senhas do celular sabe preencher. */
@Composable
fun CampoConta(
    nome: String, valor: String, aoMudar: (String) -> Unit, conteudo: ContentType, dica: String = "", tipo: KeyboardType = KeyboardType.Text,
    altura: Dp = 48.dp, fundo: androidx.compose.ui.graphics.Color = cores.bgSurface, ligado: Boolean = true, aoConcluir: (() -> Unit)? = null,
    depois: (@Composable () -> Unit)? = null,
) = Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
    val senha = tipo == KeyboardType.Password
    Row(verticalAlignment = Alignment.CenterVertically) {
        NomeDoCampo(nome, Modifier.weight(1f))
        depois?.invoke()
    }
    Campo(
        valor, aoMudar, nome, Modifier.semantics { contentType = conteudo }.alpha(if (ligado) 1f else 0.7f), if (senha) "••••••••" else dica, tipo,
        acao = if (aoConcluir != null) ImeAction.Done else ImeAction.Next, aoConcluir = aoConcluir, altura = altura, raio = 14, fundo = fundo,
        ligado = ligado, transformar = if (senha) PasswordVisualTransformation() else androidx.compose.ui.text.input.VisualTransformation.None,
    )
}

/** Um campo só, desenhado como seis casas: colar e preencher sozinho funcionam. */
@Composable
fun CampoCodigo(valor: String, aoMudar: (String) -> Unit, rotulo: String = "Código de 6 dígitos", ligado: Boolean = true, aoConcluir: (() -> Unit)? = null) {
    val c = cores
    val copiados = LocalClipboard.current
    val escopo = rememberCoroutineScope()
    var focado by remember { mutableStateOf(false) }
    fun limpo(t: CharSequence) = t.filter(Char::isDigit).take(6).toString()
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Row(Modifier.fillMaxWidth().heightIn(min = 32.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
            NomeDoCampo(rotulo, Modifier.weight(1f))
            if (valor.isEmpty() && ligado) {
                Pilula("Colar código", icone = Icones.copyDuotone, tamanhoIcone = 13, fundo = c.accentSoft, cor = c.accent, tamanho = 12f, altura = 32.dp, lados = 10.dp) {
                    escopo.launch {
                        val texto = copiados.getClipEntry()?.clipData?.takeIf { it.itemCount > 0 }?.getItemAt(0)?.text
                        if (texto != null && limpo(texto).isNotEmpty()) aoMudar(limpo(texto))
                    }
                }
            }
        }
        BasicTextField(
            TextFieldValue(valor, TextRange(valor.length)), { aoMudar(limpo(it.text)) },
            Modifier.fillMaxWidth().onFocusChanged { focado = it.isFocused }.semantics { contentDescription = rotulo; contentType = ContentType.SmsOtpCode },
            enabled = ligado, singleLine = true, textStyle = estilo(16f, c.inkPrimary),
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword, imeAction = ImeAction.Done),
            keyboardActions = KeyboardActions { if (aoConcluir != null) aoConcluir() else defaultKeyboardAction(ImeAction.Done) },
        ) { interno ->
            Box {
                Box(Modifier.size(1.dp).alpha(0f)) { interno() }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    for (i in 0..5) {
                        val numero = valor.getOrNull(i)
                        val ativa = focado && i == min(valor.length, 5)
                        Box(
                            Modifier.weight(1f).height(54.dp).fundo(if (numero != null || ativa) c.bgSurface else c.bgWell, 14)
                                .contorno(if (ativa || numero != null) c.accent else c.lineHairline, 14, if (ativa) 2.dp else if (numero != null) 1.5.dp else 1.dp),
                            Alignment.Center,
                        ) {
                            if (numero != null) Entrando(210, 0.72f, 3) { Box(Modifier.fillMaxSize(), Alignment.Center) { Texto("$numero", 22f, peso = 700) } }
                        }
                    }
                }
            }
        }
    }
}
