package app.grandfit.ui.telas

import android.Manifest
import android.util.Log
import androidx.activity.compose.LocalActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts.RequestPermission
import androidx.camera.compose.CameraXViewfinder
import androidx.camera.core.Camera
import androidx.camera.core.SurfaceRequest
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.core.view.WindowCompat
import androidx.lifecycle.compose.LocalLifecycleOwner
import app.grandfit.dados.Alimento
import app.grandfit.dados.decimal
import app.grandfit.dados.inteiro
import app.grandfit.dados.medidaEmPortugues
import app.grandfit.estado.Aba
import app.grandfit.estado.RascunhoAlimento
import app.grandfit.estado.Tela
import app.grandfit.sistema.Avisos
import app.grandfit.sistema.LeitorDeCodigo
import app.grandfit.ui.Botao
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.Campo
import app.grandfit.ui.CoresEscuras
import app.grandfit.ui.Entrando
import app.grandfit.ui.Icone
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalCores
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.Pilula
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.canto
import app.grandfit.ui.cores
import app.grandfit.ui.fundo
import app.grandfit.ui.toque
import app.grandfit.ui.trecho
import app.grandfit.ui.vidroForte
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch

private enum class EstadoDaCamera { Abrindo, Ligada, Indisponivel }

private val ESCURO = Color(0xB8141822)
private val CLARO = Color(0xFFF5F7FA)

/** Leitor de código de barras, em tela cheia. */
@Composable
fun Leitor(rascunho: RascunhoAlimento?) {
    val loja = LocalLoja.current
    val context = LocalContext.current
    val dono = LocalLifecycleOwner.current
    val escopo = rememberCoroutineScope()
    val foco = LocalFocusManager.current
    val teclado = LocalSoftwareKeyboardController.current
    var estado by remember { mutableStateOf(EstadoDaCamera.Abrindo) }
    var permitida by remember { mutableStateOf<Boolean?>(null) }
    var imagem by remember { mutableStateOf<SurfaceRequest?>(null) }
    var camera by remember { mutableStateOf<Camera?>(null) }
    var lanterna by remember { mutableStateOf(false) }
    var digitando by remember { mutableStateOf(false) }
    var buscando by remember { mutableStateOf(false) }
    var achado by remember { mutableStateOf<Alimento?>(null) }
    var desconhecido by remember { mutableStateOf<String?>(null) }

    fun procurar(codigo: String) {
        if (buscando || achado != null || desconhecido != null) return
        buscando = true
        Avisos.vibrar(context, 40)
        escopo.launch {
            try {
                val alimento = loja.alimentos.porCodigo(codigo)
                if (alimento != null) {
                    achado = alimento
                    digitando = false
                } else {
                    desconhecido = codigo
                }
                // O teclado dá lugar ao resultado.
                foco.clearFocus()
                teclado?.hide()
            } finally {
                buscando = false
            }
        }
    }

    val pedir = rememberLauncherForActivityResult(RequestPermission()) { permitida = it }
    LaunchedEffect(Unit) { pedir.launch(Manifest.permission.CAMERA) }
    LaunchedEffect(permitida) {
        when (permitida) {
            null -> return@LaunchedEffect
            false -> {
                estado = EstadoDaCamera.Indisponivel
                digitando = true
            }
            true -> try {
                LeitorDeCodigo(context.applicationContext).ler(
                    dono,
                    aoMostrar = { imagem = it },
                    aoAbrir = {
                        camera = it
                        estado = EstadoDaCamera.Ligada
                    },
                    aoLer = { codigo -> escopo.launch { procurar(codigo) } },
                )
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) { // sem câmera, em uso por outro app ou bloqueada pelo aparelho
                Log.e("GrandFit", "A câmera não abriu", e)
                estado = EstadoDaCamera.Indisponivel
                digitando = true
            }
        }
    }
    LetrasClarasNoAlto()

    Box(Modifier.fillMaxSize().background(Color(0xFF07090F))) {
        val pronta = imagem
        if (pronta != null && estado == EstadoDaCamera.Ligada) CameraXViewfinder(pronta, Modifier.fillMaxSize())
        Spacer(
            Modifier.fillMaxSize().drawBehind {
                drawRect(
                    Brush.radialGradient(
                        0.22f to Color.Transparent, 0.76f to Color(0xB805070C),
                        center = Offset(size.width / 2, size.height * 0.42f), radius = size.maxDimension * 0.62f,
                    ),
                )
            },
        )
        Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().imePadding(), horizontalAlignment = Alignment.CenterHorizontally) {
            Row(Modifier.widthIn(max = 430.dp).fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
                BotaoIcone(Icones.xBold, "Fechar leitor", tamanho = 16, cor = Color.White, fundo = ESCURO, borda = Color.White.copy(alpha = 0.18f)) { loja.nav.voltar() }
                Box(Modifier.weight(1f), Alignment.CenterEnd) { SeletorDeRefeicao(escuro = true) }
            }
            Column(Modifier.weight(1f).fillMaxWidth().padding(horizontal = 24.dp), Arrangement.Center, Alignment.CenterHorizontally) {
                // Com o teclado aberto numa tela pequena, quem encolhe é a moldura, não o texto.
                Mira(estado == EstadoDaCamera.Ligada && achado == null, Modifier.weight(1f, false))
                Texto(
                    when {
                        buscando -> "Buscando informações nutricionais..."
                        estado == EstadoDaCamera.Indisponivel -> "Câmera indisponível. Digite o código abaixo."
                        else -> "Aponte para o código de barras da embalagem"
                    },
                    13f,
                    Modifier.padding(top = 16.dp).widthIn(max = 290.dp).semantics { liveRegion = LiveRegionMode.Polite }
                        .fundo(ESCURO, CircleShape).border(1.dp, Color.White.copy(alpha = 0.14f), CircleShape).padding(horizontal = 14.dp, vertical = 6.dp),
                    peso = 500, cor = Color.White.copy(alpha = 0.9f), alinhar = TextAlign.Center,
                )
            }
            Column(
                Modifier.widthIn(max = 430.dp).fillMaxWidth().padding(start = 16.dp, end = 16.dp, bottom = 18.dp),
                Arrangement.spacedBy(12.dp), Alignment.CenterHorizontally,
            ) {
                val produto = achado
                val codigo = desconhecido
                if (produto != null) {
                    Produto(produto) { achado = null }
                } else if (codigo != null) {
                    SemCadastro(codigo, { desconhecido = null }) {
                        if (rascunho != null) {
                            rascunho.receita = false
                            rascunho.codigo = codigo
                            loja.nav.voltar()
                        } else {
                            loja.nav.trocar(Tela.Criar(RascunhoAlimento(codigo)))
                        }
                    }
                } else CompositionLocalProvider(LocalCores provides CoresEscuras) {
                    Row(
                        Modifier.height(IntrinsicSize.Min).fundo(ESCURO, CircleShape).border(1.dp, Color.White.copy(alpha = 0.16f), CircleShape).padding(4.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Comando("Lanterna", Icones.flashlightDuotone, lanterna) {
                            val c = camera
                            if (c == null || !c.cameraInfo.hasFlashUnit()) {
                                loja.avisar("Lanterna indisponível neste aparelho", 2200)
                            } else {
                                lanterna = !lanterna
                                c.cameraControl.enableTorch(lanterna)
                            }
                        }
                        Spacer(Modifier.width(1.dp).height(20.dp).background(Color.White.copy(alpha = 0.15f)))
                        Comando("Digitar código", Icones.keyboardDuotone, digitando) { digitando = estado != EstadoDaCamera.Ligada || !digitando }
                    }
                    if (digitando) Digitar(buscando, ::procurar)
                }
            }
        }
    }
}

/** A tela é escura mesmo no tema claro: a hora e a bateria precisam ficar claras. */
@Composable
private fun LetrasClarasNoAlto() {
    val janela = LocalActivity.current?.window ?: return
    DisposableEffect(janela) {
        val barras = WindowCompat.getInsetsController(janela, janela.decorView)
        val antes = barras.isAppearanceLightStatusBars
        val antesEmbaixo = barras.isAppearanceLightNavigationBars
        barras.isAppearanceLightStatusBars = false
        barras.isAppearanceLightNavigationBars = false
        onDispose {
            barras.isAppearanceLightStatusBars = antes
            barras.isAppearanceLightNavigationBars = antesEmbaixo
        }
    }
}

@Composable
private fun Mira(varrendo: Boolean, modifier: Modifier) = Box(
    modifier.size(264.dp, 160.dp).border(1.dp, Color.White.copy(alpha = 0.25f), canto(22)).drawBehind {
        // Os quatro cantos marcados.
        val l = 3.dp.toPx()
        val raio = 18.dp.toPx()
        val reta = 10.dp.toPx()
        val m = l / 2
        val d = raio * 2
        val traco = Stroke(l, cap = StrokeCap.Round)
        for (direita in listOf(false, true)) for (baixo in listOf(false, true)) {
            val x = if (direita) size.width - m else m
            val y = if (baixo) size.height - m else m
            val sx = if (direita) -1 else 1
            val sy = if (baixo) -1 else 1
            val inicio = if (direita) (if (baixo) 0f else 270f) else (if (baixo) 90f else 180f)
            drawArc(Color.White, inicio, 90f, false, Offset(if (direita) x - d else x, if (baixo) y - d else y), Size(d, d), style = traco)
            drawLine(Color.White, Offset(x + sx * raio, y), Offset(x + sx * (raio + reta), y), l, StrokeCap.Round)
            drawLine(Color.White, Offset(x, y + sy * raio), Offset(x, y + sy * (raio + reta)), l, StrokeCap.Round)
        }
    },
    Alignment.Center,
) {
    if (varrendo) {
        val passo by rememberInfiniteTransition(label = "varredura")
            .animateFloat(-1f, 1f, infiniteRepeatable(tween(2200, easing = FastOutSlowInEasing), RepeatMode.Reverse), label = "linha")
        Spacer(
            Modifier.padding(horizontal = 16.dp).fillMaxSize().drawBehind {
                val y = size.height * (0.5f + 0.3f * passo)
                drawLine(Color(0xFF5C8FFF), Offset(0f, y), Offset(size.width, y), 2.dp.toPx(), StrokeCap.Round, alpha = 0.85f + 0.15f * passo)
            },
        )
    }
}

@Composable
private fun Comando(texto: String, icone: Icone, ligado: Boolean, aoTocar: () -> Unit) {
    val cor = if (ligado) Color(0xFF8FB4FF) else CLARO
    Row(
        Modifier.semantics { stateDescription = if (ligado) "Ligado" else "Desligado" }.toque(aoTocar = aoTocar)
            .fundo(if (ligado) Color(0x405C8FFF) else Color.Transparent, CircleShape).heightIn(min = 44.dp).padding(horizontal = 16.dp),
        Arrangement.spacedBy(8.dp), Alignment.CenterVertically,
    ) {
        Simbolo(icone, 18, cor)
        Texto(texto, 13.5f, peso = 600, cor = cor)
    }
}

@Composable
private fun Digitar(buscando: Boolean, aoBuscar: (String) -> Unit) {
    var codigo by remember { mutableStateOf("") }
    val completo = codigo.length >= 8 && !buscando
    fun buscar() {
        if (completo) aoBuscar(codigo)
    }
    Row(
        Modifier.fillMaxWidth().fundo(Color(0xE0141822), 22).border(1.dp, Color.White.copy(alpha = 0.16f), canto(22)).padding(14.dp),
        Arrangement.spacedBy(8.dp), Alignment.CenterVertically,
    ) {
        Campo(
            codigo, { codigo = it.filter(Char::isDigit) }, "Código de barras", Modifier.weight(1f), dica = "Digite o código", tipo = KeyboardType.Number,
            acao = ImeAction.Search, aoConcluir = ::buscar, limite = 14, altura = 46.dp, raio = 12, fundo = Color.White.copy(alpha = 0.1f),
        )
        Pilula("Buscar", fundo = cores.accent, cor = cores.onAccent, tamanho = 14f, altura = 46.dp, lados = 16.dp, ligado = completo, aoTocar = ::buscar)
    }
}

@Composable
private fun Cartao(conteudo: @Composable ColumnScope.() -> Unit) = Entrando(desce = 14) {
    Column(Modifier.fillMaxWidth().vidroForte(canto(26)).padding(16.dp), Arrangement.spacedBy(14.dp), content = conteudo)
}

@Composable
private fun Produto(a: Alimento, aoDescartar: () -> Unit) {
    val loja = LocalLoja.current
    val c = cores
    var qual by remember(a.id) { mutableIntStateOf(a.servings.indexOfFirst { it.isDefault }.coerceAtLeast(0)) }
    var adicionado by remember { mutableStateOf(false) }
    val medida = a.servings.getOrNull(qual)
    val gramas = medida?.amountInBase ?: 100.0
    val rotulo = medida?.let { medidaEmPortugues(it.label) } ?: "100 ${a.baseUnit}"
    fun parte(porCem: Double) = porCem * gramas / 100
    Cartao {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Column(Modifier.weight(1f)) {
                Titulo(a.name, 17f, peso = 700)
                Texto(a.brand ?: "Produto identificado", 13f, cor = c.inkSecondary)
            }
            BotaoIcone(Icones.xBold, "Ler outro produto", tamanho = 13, fundo = c.bgWell, aoTocar = aoDescartar)
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.weight(1f)) {
                Row(
                    Modifier.toque("Porção: $rotulo", a.servings.size > 1) { qual = (qual + 1) % a.servings.size }.fundo(c.bgWell, 22)
                        .heightIn(min = 44.dp).padding(horizontal = 14.dp, vertical = 6.dp),
                    Arrangement.spacedBy(6.dp), Alignment.CenterVertically,
                ) {
                    Texto("Porção · $rotulo", 13f, Modifier.weight(1f, false), peso = 600)
                    if (a.servings.size > 1) Simbolo(Icones.caretDownBold, 11, c.inkPrimary)
                }
            }
            Texto(
                buildAnnotatedString {
                    append(inteiro(parte(a.kcalPer100)))
                    withStyle(trecho(c.inkSecondary, 500, 12f)) { append(" kcal") }
                },
                19f, peso = 700,
            )
        }
        Texto(
            "Proteína ${decimal(parte(a.proteinPer100))} g · Carbo ${decimal(parte(a.carbsPer100))} g · Gordura ${decimal(parte(a.fatPer100))} g",
            12.5f, cor = c.inkSecondary,
        )
        Botao("Adicionar em ${loja.diario.alvo.name}", icone = Icones.plusBold) {
            if (!adicionado) {
                adicionado = true
                loja.fazer {
                    loja.diario.adicionar(a, gramas = gramas, medida = rotulo)
                    loja.nav.irPara(Aba.Diario)
                }
            }
        }
    }
}

@Composable
private fun SemCadastro(codigo: String, aoTentarOutro: () -> Unit, aoCadastrar: () -> Unit) {
    val c = cores
    val loja = LocalLoja.current
    Cartao {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Column(Modifier.weight(1f), Arrangement.spacedBy(2.dp)) {
                Titulo("Produto ainda não cadastrado", 16f, peso = 700)
                Texto(
                    if (loja.internet.ligada) "Código $codigo não está na base. Cadastre em segundos."
                    else "Sem internet, só dá para achar o que já foi usado neste aparelho. Código $codigo.",
                    13f, cor = c.inkSecondary,
                )
            }
            BotaoIcone(Icones.xBold, "Tentar outro código", tamanho = 13, fundo = c.bgWell, aoTocar = aoTentarOutro)
        }
        Botao("Cadastrar produto", icone = Icones.plusBold, aoTocar = aoCadastrar)
    }
}
