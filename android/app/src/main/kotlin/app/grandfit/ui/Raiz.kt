package app.grandfit.ui

import androidx.activity.compose.BackHandler
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.asPaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.rememberGraphicsLayer
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.testTagsAsResourceId
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.max
import app.grandfit.estado.Aba
import app.grandfit.estado.Janela
import app.grandfit.estado.Tela
import app.grandfit.ui.janelas.Agua
import app.grandfit.ui.janelas.Anilhas
import app.grandfit.ui.janelas.Atividade
import app.grandfit.ui.janelas.AvisarErro
import app.grandfit.ui.janelas.Comentarios
import app.grandfit.ui.janelas.Conquistas
import app.grandfit.ui.janelas.Conta
import app.grandfit.ui.janelas.CriarExercicio
import app.grandfit.ui.janelas.DetalheDoExercicio
import app.grandfit.ui.janelas.DetalheDoTreino
import app.grandfit.ui.janelas.Foto
import app.grandfit.ui.janelas.Lembretes
import app.grandfit.ui.janelas.Metas
import app.grandfit.ui.janelas.MeusDados
import app.grandfit.ui.janelas.NomeDaRefeicao
import app.grandfit.ui.janelas.OrganizarRefeicoes
import app.grandfit.ui.janelas.OpcoesDaPublicacao
import app.grandfit.ui.janelas.Peso
import app.grandfit.ui.janelas.Pessoas
import app.grandfit.ui.janelas.Porcao
import app.grandfit.ui.janelas.PreferenciasDeTreino
import app.grandfit.ui.janelas.Privacidade
import app.grandfit.ui.janelas.Publicar
import app.grandfit.ui.janelas.RefeicaoAberta
import app.grandfit.ui.janelas.ResumoDoTreino
import app.grandfit.ui.janelas.SalvarGerado
import app.grandfit.ui.janelas.Seguranca
import app.grandfit.ui.janelas.Simulacao
import app.grandfit.ui.janelas.TrocarGerado
import app.grandfit.ui.telas.AbaTreino
import app.grandfit.ui.telas.AoVivo
import app.grandfit.ui.telas.Biblioteca
import app.grandfit.ui.telas.Busca
import app.grandfit.ui.telas.Comunidade
import app.grandfit.ui.telas.Configuracao
import app.grandfit.ui.telas.CriarAlimento
import app.grandfit.ui.telas.Diario
import app.grandfit.ui.telas.EditarFicha
import app.grandfit.ui.telas.GerarTreino
import app.grandfit.ui.telas.Historico
import app.grandfit.ui.telas.Leitor
import app.grandfit.ui.telas.Perfil
import app.grandfit.ui.telas.Progresso
import app.grandfit.ui.telas.SemConta

/** A janela em que este conteúdo está. */
val LocalJanela = staticCompositionLocalOf<Janela?> { null }

@Composable
fun Raiz() {
    val loja = LocalLoja.current
    val nav = loja.nav
    val c = cores
    val atras = rememberGraphicsLayer()
    val comJanela = nav.janelas.isNotEmpty()
    val tela = nav.tela
    val barraVisivel = tela == null

    BackHandler(comJanela || tela != null || nav.aba != Aba.Diario) {
        if (comJanela || tela != null) nav.voltar() else nav.irPara(Aba.Diario)
    }
    LaunchedEffect(loja.configurar) { if (loja.configurar) nav.abrir(Tela.Configuracao) }

    // Atrás de uma janela, a tela fica borrada e parada.
    val borrado by animateFloatAsState(if (comJanela) 1f else 0f, tween(180), label = "borrado")
    Box(
        Modifier.fillMaxSize().background(c.bgCanvas).semantics { testTagsAsResourceId = true },
    ) {
        Box(
            Modifier.fillMaxSize()
                .then(if (comJanela) Modifier.clearAndSetSemantics { } else Modifier)
                .graphicsLayer { renderEffect = if (borrado > 0f) borrao((12.dp.toPx() * borrado).coerceAtLeast(0.1f), 1f + 0.4f * borrado) else null },
        ) {
            Box(Modifier.fillMaxSize().then(if (barraVisivel) Modifier.guardarPara(atras) else Modifier)) {
                if (tela !is Tela.Leitor) FundoComHalos(parado = comJanela)
                if (tela == null) key(nav.aba, loja.temConta) { TelaDaAba(nav.aba) } else key(tela) { TelaInteira(tela) }
            }
            if (tela !is Tela.Leitor) VeuDasBarras()
            if (barraVisivel) {
                CompositionLocalProvider(LocalAtras provides atras) {
                    TreinoEmAndamento(Modifier.align(Alignment.BottomCenter))
                    BarraDeAbas(nav.aba, Modifier.align(Alignment.BottomCenter)) { nav.irPara(it) }
                }
            }
        }
        for ((i, janela) in nav.janelas.withIndex()) key(janela) {
            CompositionLocalProvider(LocalJanela provides janela, LocalRecuada provides (i < nav.janelas.lastIndex)) {
                JanelaAberta(janela)
            }
        }
        AvisoNaTela(loja.aviso, comJanela || !barraVisivel, Modifier.align(Alignment.BottomCenter), loja::fecharAviso)
    }
}

/** O que rola por baixo da hora, da bateria e dos botões do celular some aos poucos, para dar para ler os dois. */
@Composable
private fun BoxScope.VeuDasBarras() {
    val cor = cores.bgCanvas
    val cima = WindowInsets.statusBars.asPaddingValues().calculateTopPadding()
    val baixo = WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding()
    Spacer(
        Modifier.align(Alignment.TopCenter).fillMaxWidth().height(cima)
            .background(Brush.verticalGradient(0f to cor.copy(alpha = 0.94f), 0.7f to cor.copy(alpha = 0.86f), 1f to cor.copy(alpha = 0f))),
    )
    // Só com os três botões; o traço dos gestos não atrapalha a leitura.
    if (baixo > 32.dp) Spacer(
        Modifier.align(Alignment.BottomCenter).fillMaxWidth().height(baixo)
            .background(Brush.verticalGradient(0f to cor.copy(alpha = 0f), 0.3f to cor.copy(alpha = 0.86f), 1f to cor.copy(alpha = 0.94f))),
    )
}

@Composable
private fun TelaDaAba(aba: Aba) {
    val temConta = LocalLoja.current.temConta
    when (aba) {
        Aba.Diario -> if (temConta) Diario() else SemConta(Aba.Diario)
        Aba.Treino -> AbaTreino()
        Aba.Progresso -> if (temConta) Progresso() else SemConta(Aba.Progresso)
        Aba.Comunidade -> Comunidade()
        Aba.Perfil -> Perfil()
    }
}

@Composable
private fun TelaInteira(tela: Tela) = when (tela) {
    Tela.Configuracao -> Configuracao()
    is Tela.Busca -> Busca()
    is Tela.Biblioteca -> Biblioteca(tela.modo)
    is Tela.EditarFicha -> EditarFicha(tela.rascunho)
    Tela.AoVivo -> AoVivo()
    Tela.Historico -> Historico()
    is Tela.Gerador -> GerarTreino(tela.estado)
    is Tela.Criar -> CriarAlimento(tela.rascunho)
    is Tela.Leitor -> Leitor(tela.rascunho)
}

@Composable
private fun JanelaAberta(j: Janela) = when (j) {
    is Janela.Refeicao -> RefeicaoAberta(j.id)
    is Janela.RenomearRefeicao -> NomeDaRefeicao(j.id)
    Janela.NovaRefeicao -> NomeDaRefeicao(null)
    Janela.OrganizarRefeicoes -> OrganizarRefeicoes()
    is Janela.Porcao -> Porcao(j.alimento, null)
    is Janela.EditarPorcao -> Porcao(null, j.item)
    is Janela.AvisarErro -> AvisarErro(j.alimento)
    Janela.Agua -> Agua()
    Janela.Atividade -> Atividade()
    Janela.Peso -> Peso()
    Janela.Metas -> Metas()
    Janela.MeusDados -> MeusDados()
    Janela.Lembretes -> Lembretes()
    Janela.Conquistas -> Conquistas()
    is Janela.Conta -> Conta(j.vista)
    Janela.Seguranca -> Seguranca()
    Janela.Privacidade -> Privacidade()
    Janela.Simulacao -> Simulacao()
    Janela.PreferenciasTreino -> PreferenciasDeTreino()
    is Janela.DetalheExercicio -> DetalheDoExercicio(j.id, j.rotulo, j.aoEscolher)
    Janela.CriarExercicio -> CriarExercicio()
    is Janela.Anilhas -> Anilhas(j.pesoKg)
    is Janela.DetalheTreino -> DetalheDoTreino(j.treino)
    Janela.ResumoTreino -> ResumoDoTreino()
    is Janela.TrocarGerado -> TrocarGerado(j.estado, j.slug)
    is Janela.SalvarGerado -> SalvarGerado(j.estado, j.nome)
    is Janela.Publicar -> Publicar(j.quemVe)
    is Janela.Comentarios -> Comentarios(j.publicacao)
    is Janela.OpcoesDaPublicacao -> OpcoesDaPublicacao(j.publicacao)
    is Janela.Foto -> Foto(j.foto)
    Janela.Pessoas -> Pessoas()
}

/** Treino minimizado: um toque volta para ele. */
@Composable
private fun TreinoEmAndamento(modifier: Modifier) {
    val loja = LocalLoja.current
    val treino = loja.treino.aoVivo ?: return
    val c = cores
    val embaixo = max(12.dp, WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding()) + 68.dp
    Row(
        modifier.padding(horizontal = 16.dp).padding(bottom = embaixo).widthIn(max = 340.dp)
            .toque("Retomar treino ${treino.title}") { loja.nav.abrir(Tela.AoVivo) }
            .vidro(Pilula).border(1.dp, c.accent, Pilula).heightIn(min = 42.dp).padding(horizontal = 16.dp, vertical = 8.dp),
        Arrangement.spacedBy(8.dp), Alignment.CenterVertically,
    ) {
        Simbolo(Icones.lightningDuotone, 16, c.accent)
        Texto(treino.title, 13f, Modifier.weight(1f, false), peso = 600)
        Texto("Retomar", 13f, peso = 700, cor = c.accent)
    }
}

/** Corpo de uma tela que rola: margens do celular, largura máxima e espaço para a barra. */
@Composable
fun Pagina(
    modifier: Modifier = Modifier,
    espaco: Dp = 16.dp,
    embaixo: Dp = 108.dp,
    rolagem: ScrollState = rememberScrollState(),
    conteudo: @Composable ColumnScope.() -> Unit,
) {
    val cima = max(12.dp, WindowInsets.statusBars.asPaddingValues().calculateTopPadding())
    val baixo = WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding()
    Box(Modifier.fillMaxSize().imePadding().verticalScroll(rolagem), Alignment.TopCenter) {
        CompositionLocalProvider(LocalRolagem provides rolagem) {
            Column(
                modifier.widthIn(max = 430.dp).fillMaxWidth().padding(start = 16.dp, end = 16.dp, top = cima, bottom = embaixo + baixo),
                Arrangement.spacedBy(espaco), content = conteudo,
            )
        }
    }
}

/** Tela com lista comprida: só monta o que está à vista. Cada item cuida do próprio espaço. */
@Composable
fun PaginaLista(embaixo: Dp = 108.dp, estado: LazyListState = rememberLazyListState(), conteudo: LazyListScope.() -> Unit) {
    val cima = max(12.dp, WindowInsets.statusBars.asPaddingValues().calculateTopPadding())
    val baixo = WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding()
    Box(Modifier.fillMaxSize().imePadding(), Alignment.TopCenter) {
        LazyColumn(
            Modifier.widthIn(max = 430.dp).fillMaxSize(), estado,
            PaddingValues(start = 16.dp, end = 16.dp, top = cima, bottom = embaixo + baixo), content = conteudo,
        )
    }
}

@Composable
fun TituloDaTela(texto: String, modifier: Modifier = Modifier) =
    Titulo(texto, 28f, modifier.padding(top = 4.dp), peso = 700, altura = CURTA, espaco = -0.03f)

