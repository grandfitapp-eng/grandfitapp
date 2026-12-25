package app.grandfit.ui.janelas

import android.Manifest
import android.content.ActivityNotFoundException
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts.PickVisualMedia
import androidx.activity.result.contract.ActivityResultContracts.RequestPermission
import androidx.activity.result.contract.ActivityResultContracts.TakePicture
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import app.grandfit.dados.Comentario
import app.grandfit.dados.FotoAlbum
import app.grandfit.dados.Pessoa
import app.grandfit.dados.Publicacao
import app.grandfit.dados.RecusaApi
import app.grandfit.dados.SemConexao
import app.grandfit.dados.arredondar
import app.grandfit.dados.haQuanto
import app.grandfit.dados.inteiro
import app.grandfit.dados.lerNumero
import app.grandfit.dados.quantos
import app.grandfit.dados.umaCasa
import app.grandfit.estado.PublicacaoNova
import app.grandfit.sistema.Fotos
import app.grandfit.ui.Botao
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.Campo
import app.grandfit.ui.Divisa
import app.grandfit.ui.Entrando
import app.grandfit.ui.Folha
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MenuDeOpcoes
import app.grandfit.ui.NomeDoCampo
import app.grandfit.ui.Pilula
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Seletor
import app.grandfit.ui.Texto
import app.grandfit.ui.canto
import app.grandfit.ui.cores
import app.grandfit.ui.fecharEsta
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.telas.Retrato
import app.grandfit.ui.telas.VISIBILIDADES
import coil3.compose.AsyncImage
import kotlinx.coroutines.delay

private val REFEICOES = listOf("Café da manhã", "Almoço", "Lanches", "Jantar").map { it to it }

@Composable
fun Publicar(quemVeInicial: String) {
    val loja = LocalLoja.current
    val fechar = fecharEsta()
    val salvar = lembrarSalvar()
    var tipo by remember { mutableStateOf("meal") }
    var texto by remember { mutableStateOf("") }
    var refeicao by remember { mutableStateOf("Almoço") }
    var kcal by remember { mutableStateOf("") }
    var proteina by remember { mutableStateOf("") }
    var quemVe by remember { mutableStateOf(quemVeInicial) }
    var foto by remember { mutableStateOf<String?>(null) }
    var preparando by remember { mutableStateOf(false) }
    val context = LocalContext.current.applicationContext

    Folha(
        "Nova publicação", "Salve no álbum privado ou compartilhe na comunidade",
        rodape = {
            Botao("Publicar", fase = salvar.fase, ligado = texto.isNotBlank() && !preparando, trabalhando = "Publicando...", feito = "Publicado") {
                salvar.agora(fechar) {
                    val comida = tipo == "meal"
                    loja.comunidade.publicar(
                        PublicacaoNova(
                            tipo, texto, refeicao.takeIf { comida },
                            lerNumero(kcal)?.takeIf { comida }?.let { arredondar(it).coerceAtMost(10_000) },
                            lerNumero(proteina)?.takeIf { comida }?.let { umaCasa(it).coerceAtMost(500.0) },
                            foto, quemVe,
                        ),
                    )
                    true
                }
            }
        },
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                for ((v, nome) in listOf("meal" to "Refeição", "weight" to "Evolução", "note" to "Nota")) {
                    Atalho(nome, tipo == v, modifier = Modifier.weight(1f)) { tipo = v }
                }
            }
            EscolherFoto(foto != null, preparando) { origem ->
                loja.fazer {
                    preparando = true
                    val pronta = Fotos.preparar(context, origem)
                    Fotos.esquecer(context)
                    preparando = false
                    if (pronta != null) foto = pronta else loja.avisar("Não foi possível abrir a foto.", 2800)
                }
            }
            if (foto != null) Box(Modifier.fillMaxWidth().clip(canto(14)).background(cores.bgWell)) {
                AsyncImage(foto, "Prévia da foto selecionada", Modifier.fillMaxWidth().heightIn(max = 180.dp), contentScale = ContentScale.Crop)
                BotaoIcone(Icones.xBold, "Remover foto", Modifier.align(Alignment.TopEnd).padding(4.dp), tamanho = 12, cor = Color.White, fundo = Color.Black.copy(alpha = 0.65f)) { foto = null }
            }
            if (tipo == "meal") Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Seletor(REFEICOES, refeicao, "Refeição") { refeicao = it }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Campo(kcal, { kcal = it }, "Calorias da refeição", Modifier.weight(1f), dica = "kcal", tipo = KeyboardType.Decimal, limite = 6, tamanho = 14f, altura = 46.dp)
                    Campo(proteina, { proteina = it }, "Proteína em gramas", Modifier.weight(1f), dica = "Proteína (g)", tipo = KeyboardType.Decimal, limite = 6, tamanho = 14f, altura = 46.dp)
                }
            }
            Campo(
                texto, { texto = it }, "Legenda da publicação", dica = "Escreva uma legenda curta sobre sua refeição ou progresso...",
                limite = 500, linhas = 3, tamanho = 15f, raio = 14,
            )
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                NomeDoCampo("Visibilidade")
                Segmentos(VISIBILIDADES, quemVe, "Visibilidade da publicação") { quemVe = it }
            }
        }
    }
}

@Composable
private fun EscolherFoto(jaTem: Boolean, preparando: Boolean, aoEscolher: (Uri) -> Unit) {
    val loja = LocalLoja.current
    val context = LocalContext.current
    val c = cores
    var menu by remember { mutableStateOf(false) }
    val galeria = rememberLauncherForActivityResult(PickVisualMedia()) { if (it != null) aoEscolher(it) }
    val camera = rememberLauncherForActivityResult(TakePicture()) { deu -> if (deu) aoEscolher(Fotos.lugarParaCamera(context)) }
    fun abrirCamera() = try {
        camera.launch(Fotos.lugarParaCamera(context))
    } catch (_: ActivityNotFoundException) {
        loja.avisar("Este aparelho não tem um app de câmera.", 3000)
    }
    val permissao = rememberLauncherForActivityResult(RequestPermission()) { sim ->
        if (sim) abrirCamera() else loja.avisar("Sem acesso à câmera. Você ainda pode escolher uma foto da galeria.", 3600)
    }
    Box {
        BotaoCalmo(
            if (preparando) "Preparando a foto..." else if (jaTem) "Trocar foto" else "Escolher ou tirar foto",
            icone = Icones.cameraDuotone, fundo = c.accentSoft, cor = c.accent, borda = c.accent, altura = 48.dp, raio = 14, ligado = !preparando,
        ) { menu = true }
        if (menu) MenuDeOpcoes(listOf(true to "Tirar foto", false to "Escolher da galeria"), null, { menu = false }) { tirar ->
            if (tirar == true) permissao.launch(Manifest.permission.CAMERA) else galeria.launch(PickVisualMediaRequest(PickVisualMedia.ImageOnly))
        }
    }
}

@Composable
fun Pessoas() {
    val loja = LocalLoja.current
    val com = loja.comunidade
    var busca by remember { mutableStateOf("") }
    var buscou by remember { mutableStateOf(false) }
    LaunchedEffect(busca) {
        if (busca.isNotEmpty()) delay(180)
        com.procurar(busca)
        buscou = true
    }
    Folha("Encontrar pessoas", "Somente perfis com visibilidade pública ou seguidores") {
        Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Campo(busca, { busca = it }, "Buscar pessoas", dica = "Buscar por nome...", tamanho = 15f, raio = 14, acao = ImeAction.Search, limite = 80)
            if (com.pessoas.isNotEmpty()) {
                Column(Modifier.fillMaxWidth().grupo()) {
                    com.pessoas.forEachIndexed { i, p ->
                        if (i > 0) Divisa()
                        LinhaDaPessoa(p)
                    }
                }
            } else if (buscou) {
                Texto(
                    if (loja.internet.ligada) "Nenhuma pessoa encontrada com esse nome." else "Conecte-se à internet para encontrar pessoas.",
                    13.5f, Modifier.fillMaxWidth().padding(vertical = 16.dp), cor = cores.inkSecondary, alinhar = TextAlign.Center,
                )
            }
        }
    }
}

@Composable
private fun LinhaDaPessoa(p: Pessoa) {
    val loja = LocalLoja.current
    val c = cores
    Row(Modifier.padding(horizontal = 16.dp, vertical = 12.dp), Arrangement.spacedBy(10.dp), Alignment.CenterVertically) {
        Retrato(p.initials)
        Column(Modifier.weight(1f)) {
            Texto(p.displayName, 14.5f, peso = 600)
            Texto(p.bio ?: quantos(p.postsCount, "publicação", "publicações"), 12f, cor = c.inkSecondary)
        }
        Pilula(
            if (p.isFollowing) "Seguindo" else "Seguir", fundo = if (p.isFollowing) c.bgWell else c.accentFill, cor = if (p.isFollowing) c.inkPrimary else c.onAccent,
            tamanho = 13f, altura = 40.dp, lados = 14.dp, rotulo = if (p.isFollowing) "Deixar de seguir ${p.displayName}" else "Seguir ${p.displayName}",
        ) { loja.fazer { loja.comunidade.seguir(p) } }
    }
}

@Composable
fun Comentarios(p: Publicacao) {
    val loja = LocalLoja.current
    val c = cores
    var lista by remember { mutableStateOf<List<Comentario>?>(null) }
    var falhou by remember { mutableStateOf(false) }
    var novo by remember { mutableStateOf("") }
    var enviando by remember { mutableStateOf(false) }
    LaunchedEffect(p.id) {
        try {
            lista = loja.comunidade.comentarios(p.id)
        } catch (_: SemConexao) {
            falhou = true
        } catch (_: RecusaApi) {
            falhou = true
        }
    }
    fun enviar() {
        val texto = novo.trim()
        if (texto.isEmpty() || enviando || loja.faltaInternet()) return
        enviando = true
        loja.fazer {
            try {
                lista = lista.orEmpty() + loja.comunidade.comentar(p.id, texto)
                novo = ""
            } catch (_: SemConexao) {
                loja.avisar("Não foi possível enviar o comentário. Tente de novo.", 3200)
            } catch (_: RecusaApi) {
                loja.avisar("Não foi possível enviar o comentário. Tente de novo.", 3200)
            } finally {
                enviando = false
            }
        }
    }
    Folha("Comentários", p.authorName) {
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            val vazio = when {
                falhou && lista == null -> "Não foi possível abrir os comentários agora."
                lista?.isEmpty() == true -> "Seja o primeiro a comentar."
                else -> null
            }
            if (vazio != null) Texto(vazio, 13.5f, Modifier.fillMaxWidth().padding(vertical = 12.dp), cor = c.inkSecondary, alinhar = TextAlign.Center)
            for (k in lista.orEmpty()) androidx.compose.runtime.key(k.id) {
                Entrando {
                    Column(Modifier.fillMaxWidth().fundo(c.bgWell, 13).padding(horizontal = 14.dp, vertical = 10.dp), Arrangement.spacedBy(2.dp)) {
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Texto(k.authorName, 13f, Modifier.weight(1f).alignByBaseline(), peso = 600)
                            Texto(haQuanto(k.createdAt), 11f, Modifier.alignByBaseline(), cor = c.inkTertiary)
                        }
                        Texto(k.body, 13.5f)
                    }
                }
            }
            Row(Modifier.padding(top = 6.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                Campo(novo, { novo = it }, "Novo comentário", Modifier.weight(1f), dica = "Escrever comentário...", limite = 300, tamanho = 15f, altura = 46.dp, acao = ImeAction.Send, aoConcluir = ::enviar)
                Pilula(if (enviando) "Enviando..." else "Enviar", fundo = c.accentFill, cor = c.onAccent, altura = 46.dp, lados = 16.dp, ligado = novo.isNotBlank() && !enviando, aoTocar = ::enviar)
            }
        }
    }
}

@Composable
fun OpcoesDaPublicacao(p: Publicacao) {
    val loja = LocalLoja.current
    val c = cores
    val fechar = fecharEsta()
    fun fazer(acao: suspend () -> Unit) {
        fechar()
        loja.fazer(acao)
    }
    Folha("Opções da publicação") {
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            if (p.isMine) {
                BotaoCalmo("Excluir publicação", fundo = c.signalOverSoft, cor = c.signalOver, altura = 48.dp, tamanho = 14.5f, raio = 14) { fazer { loja.comunidade.apagar(p.id) } }
            } else {
                BotaoCalmo("Denunciar publicação", altura = 48.dp, tamanho = 14.5f, raio = 14) { fazer { loja.comunidade.denunciar(p.id, "Conteúdo inadequado reportado pelo usuário") } }
                BotaoCalmo("Bloquear usuário", fundo = c.signalOverSoft, cor = c.signalOver, altura = 48.dp, tamanho = 14.5f, raio = 14) { fazer { loja.comunidade.bloquear(p.authorId) } }
            }
        }
    }
}

@Composable
fun Foto(f: FotoAlbum) = Folha(f.mealLabel ?: "Foto do álbum", haQuanto(f.createdAt)) {
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        AsyncImage(f.photoData, f.caption, Modifier.fillMaxWidth().heightIn(max = 380.dp).clip(canto(16)), contentScale = ContentScale.Crop)
        Texto(f.caption, 14.5f)
        if (f.kcal != null) Texto("${inteiro(f.kcal)} kcal registradas", 13f, peso = 600, cor = cores.accent)
    }
}
