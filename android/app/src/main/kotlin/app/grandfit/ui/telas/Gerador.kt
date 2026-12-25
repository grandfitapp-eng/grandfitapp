package app.grandfit.ui.telas

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.relocation.BringIntoViewRequester
import androidx.compose.foundation.relocation.bringIntoViewRequester
import androidx.compose.foundation.rememberScrollState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.unit.dp
import app.grandfit.dados.quantos
import app.grandfit.estado.EstadoGerador
import app.grandfit.estado.Janela
import app.grandfit.estado.Preparo
import app.grandfit.estado.Problema
import app.grandfit.gerador.ATALHOS
import app.grandfit.gerador.Apoio
import app.grandfit.gerador.Equipamento
import app.grandfit.gerador.Observacao
import app.grandfit.gerador.Parte
import app.grandfit.gerador.Planejado
import app.grandfit.gerador.Plano
import app.grandfit.gerador.SEGURANCA
import app.grandfit.gerador.minutosNaTela
import app.grandfit.gerador.paraQueServe
import app.grandfit.gerador.textoDaDose
import app.grandfit.gerador.textoDaObservacao
import app.grandfit.gerador.textoDasParadas
import app.grandfit.gerador.textoDoDescanso
import app.grandfit.gerador.textoIncluir
import app.grandfit.ui.Botao
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.CURTA
import app.grandfit.ui.Desdobrar
import app.grandfit.ui.Divisa
import app.grandfit.ui.Erro
import app.grandfit.ui.Etiqueta
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.MapaMuscular
import app.grandfit.ui.Miniatura
import app.grandfit.ui.Pagina
import app.grandfit.ui.Pilula
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.Voltar
import app.grandfit.ui.cores
import app.grandfit.ui.grupo
import app.grandfit.ui.janelas.BotaoCalmo
import app.grandfit.ui.janelas.CabecaQueAbre
import app.grandfit.ui.janelas.PerfilDeTreino
import app.grandfit.ui.janelas.resumoDoPerfilDeTreino
import app.grandfit.ui.toque

@Composable
fun GerarTreino(e: EstadoGerador) {
    val loja = LocalLoja.current
    LaunchedEffect(loja.conta, loja.internet.ligada) { e.abrir() }
    val plano = e.plano
    BackHandler(plano != null && loja.nav.janelas.isEmpty()) { e.voltarAsEscolhas() }
    if (plano == null) key("escolhas") { EscolhasDoTreino(e) } else key("treino") { TreinoGerado(e, plano) }
}

/** Botão principal parado embaixo, com o fim da tela sumindo por trás. */
@Composable
private fun BoxScope.Rodape(conteudo: @Composable ColumnScope.() -> Unit) = Box(
    Modifier.align(Alignment.BottomCenter).fillMaxWidth()
        .background(Brush.verticalGradient(0f to Color.Transparent, 0.3f to cores.bgCanvas.copy(alpha = 0.96f), 1f to cores.bgCanvas))
        .navigationBarsPadding().padding(start = 16.dp, end = 16.dp, top = 28.dp, bottom = 12.dp),
    Alignment.Center,
) { Column(Modifier.widthIn(max = 398.dp).fillMaxWidth(), Arrangement.spacedBy(4.dp), content = conteudo) }

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Opcoes(conteudo: @Composable () -> Unit) =
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) { conteudo() }

/* Escolhas --------------------------------------------------------------------------------------- */

@Composable
private fun EscolhasDoTreino(e: EstadoGerador) {
    val loja = LocalLoja.current
    val lugares = remember { Problema.entries.associateWith { BringIntoViewRequester() } }
    // Cada toque em Gerar treino leva de novo até o que falta responder.
    var tentativas by remember { mutableStateOf(0) }
    LaunchedEffect(tentativas) { if (tentativas > 0) e.problema?.let { lugares.getValue(it).bringIntoView() } }
    Box(Modifier.fillMaxSize()) {
        Pagina(embaixo = 112.dp) {
            Row(Modifier.padding(top = 4.dp), Arrangement.spacedBy(4.dp), Alignment.CenterVertically) {
                BotaoIcone(Icones.arrowLeftBold, "Voltar para Treino", tamanho = 18, cor = cores.inkPrimary) { loja.nav.voltar() }
                Titulo("Gerar treino", 22f, peso = 700, espaco = -0.025f)
            }
            OQueTreinar(e, Modifier.bringIntoViewRequester(lugares.getValue(Problema.Partes)))
            ComOQue(e, Modifier.bringIntoViewRequester(lugares.getValue(Problema.Equipamento)))
            Ajustes(e, Modifier.bringIntoViewRequester(lugares.getValue(Problema.Nivel)))
            if (e.preparo != Preparo.Pronto && e.preparo != Preparo.Carregando) FaltaCatalogo(e)
        }
        Rodape {
            Botao(if (e.preparo == Preparo.Carregando && !e.temCatalogo) "Preparando os exercícios…" else "Gerar treino", ligado = e.temCatalogo) {
                if (!e.gerarTreino()) tentativas += 1
            }
        }
    }
}

@Composable
private fun OQueTreinar(e: EstadoGerador, modifier: Modifier) {
    val c = cores
    Column(modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(14.dp)) {
        Titulo("O que você quer treinar?", 16f, espaco = -0.015f)
        Opcoes {
            for ((nome, partes) in ATALHOS) {
                val sim = e.partes.toSet() == partes.toSet()
                Pilula(
                    nome, Modifier.semantics { stateDescription = if (sim) "Marcado" else "Não marcado" },
                    fundo = if (sim) c.accentSoft else c.bgWell, cor = if (sim) c.accent else c.inkPrimary, lados = 14.dp,
                ) { e.atalho(partes) }
            }
        }
        Opcoes { for (p in Parte.entries) Etiqueta(p.nome, p in e.partes, comVisto = true) { e.marcar(p) } }
        if (e.problema == Problema.Partes) Erro("Escolha pelo menos uma parte do corpo.")
        if (e.paradas.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Texto(textoDasParadas(e.paradas), 13.5f, cor = c.inkSecondary, altura = MEDIA)
            Pilula(textoIncluir(e.paradas), fundo = c.accentSoft, cor = c.accent, tamanho = 13f, lados = 14.dp) { e.incluirParadas() }
        }
        val foco = e.emFoco
        if (foco != null) Row(horizontalArrangement = Arrangement.spacedBy(16.dp), verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.clearAndSetSemantics { }) { MapaMuscular("", e.partes.map { it.id }, emptyList(), altura = 94.dp) }
            Column(Modifier.weight(1f).semantics { liveRegion = LiveRegionMode.Polite }) {
                Texto(foco.nome, 14.5f, peso = 600)
                Texto(foco.serve, 13.5f, cor = c.inkSecondary, altura = MEDIA)
            }
        }
    }
}

@Composable
private fun ComOQue(e: EstadoGerador, modifier: Modifier) {
    val c = cores
    Column(modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(14.dp)) {
        Titulo("Com o que você vai treinar?", 16f, espaco = -0.015f)
        Opcoes { for (q in Equipamento.entries) Etiqueta(q.nome, q in e.equipamentos, comVisto = true) { e.marcar(q) } }
        if (e.problema == Problema.Equipamento) Erro("Marque com o que você vai treinar. Se não tiver nada, escolha Peso do corpo.")
        val uteis = e.apoiosUteis
        if (uteis.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Titulo("Também tenho", 13.5f)
            Opcoes { for (a in uteis) Etiqueta(a.nome, a in e.apoios, comVisto = true) { e.marcar(a) } }
            if (Apoio.Academia in uteis) Texto("Estrutura de academia: bancos, barras fixas e suporte para a barra com peso.", 12.5f, cor = c.inkSecondary, altura = MEDIA)
        }
    }
}

@Composable
private fun Ajustes(e: EstadoGerador, modifier: Modifier) = Column(modifier.fillMaxWidth().grupo()) {
    CabecaQueAbre("Ajustes", resumoDoPerfilDeTreino(e.nivel, e.foco, e.minutos), e.ajustesAbertos, tamanho = 16f, peso = 600) { e.ajustesAbertos = !e.ajustesAbertos }
    Desdobrar(e.ajustesAbertos) {
        Column(Modifier.padding(start = 16.dp, end = 16.dp, bottom = 16.dp), Arrangement.spacedBy(16.dp)) {
            PerfilDeTreino(
                e.nivel, e.foco, e.minutos,
                if (e.problema == Problema.Nivel) "Conte a sua experiência. Ela define quais exercícios são seguros para você." else null,
                e::mudarNivel, e::mudarFoco, e::mudarMinutos,
            )
        }
    }
}

@Composable
private fun FaltaCatalogo(e: EstadoGerador) {
    val loja = LocalLoja.current
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp).semantics { liveRegion = LiveRegionMode.Polite }, Arrangement.spacedBy(10.dp)) {
        Texto(
            when (e.preparo) {
                Preparo.SemInternet -> "Para gerar o primeiro treino, conecte-se à internet. Depois disso, funciona sem conexão."
                Preparo.SemConta -> "Entre na sua conta para baixar os exercícios. Depois disso, funciona sem conexão."
                else -> "Não foi possível carregar os exercícios agora. Suas escolhas continuam aqui."
            },
            14f, altura = MEDIA,
        )
        if (e.preparo != Preparo.SemConta) Pilula("Tentar de novo", fundo = cores.accentSoft, cor = cores.accent, lados = 16.dp) { loja.fazer { e.preparar() } }
    }
}

/* Treino pronto ---------------------------------------------------------------------------------- */

@Composable
private fun TreinoGerado(e: EstadoGerador, p: Plano) {
    val loja = LocalLoja.current
    val c = cores
    val minutos = minutosNaTela(p.segundos, e.minutos)
    val rolagem = rememberScrollState()
    // No primeiro treino gerado, os cuidados já aparecem abertos e antes da lista.
    val primeira = remember { e.primeiraVez }
    var cuidados by remember { mutableStateOf(primeira) }
    Box(Modifier.fillMaxSize()) {
        Pagina(embaixo = if (p.itens.isEmpty()) 24.dp else 160.dp, rolagem = rolagem) {
            Row(Modifier.fillMaxWidth().padding(top = 4.dp), Arrangement.SpaceBetween, Alignment.CenterVertically) {
                Voltar("Escolhas", c.inkSecondary) { e.voltarAsEscolhas() }
                if (p.itens.isNotEmpty()) Pilula("Gerar outro", icone = Icones.arrowsClockwiseDuotone, fundo = c.accentSoft, cor = c.accent, lados = 14.dp) { e.gerarOutro() }
            }
            if (p.itens.isEmpty()) NadaCoube(e, p, minutos) else {
                Apresentacao(e, p, minutos)
                if (primeira) Cuidados(cuidados) { cuidados = !cuidados }
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Titulo("Exercícios", 16f, Modifier.padding(horizontal = 4.dp), espaco = -0.015f)
                    Column(Modifier.grupo()) {
                        p.itens.forEachIndexed { i, item ->
                            key(item.slug) {
                                if (i > 0) Divisa()
                                LinhaDoPlano(e, item)
                            }
                        }
                    }
                }
                if (!primeira) Cuidados(cuidados) { cuidados = !cuidados }
            }
        }
        if (p.itens.isNotEmpty()) Rodape {
            Botao("Começar agora", icone = Icones.playFill) { loja.fazer { e.comecar() } }
            BotaoCalmo("Salvar como ficha", fundo = Color.Transparent, cor = c.accent, altura = 44.dp, tamanho = 14.5f) { loja.nav.abrir(Janela.SalvarGerado(e, e.titulo(p))) }
        }
    }
}

@Composable
private fun Apresentacao(e: EstadoGerador, p: Plano, minutos: Int) {
    val c = cores
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(12.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f).semantics(mergeDescendants = true) { liveRegion = LiveRegionMode.Polite }) {
                Titulo(e.titulo(p), 21f, peso = 700, altura = CURTA, espaco = -0.025f)
                Texto("${quantos(p.itens.size, "exercício", "exercícios")} · cerca de $minutos\u00A0minutos", 13.5f, Modifier.padding(top = 4.dp), cor = c.inkSecondary)
            }
            Box(Modifier.clearAndSetSemantics { }) { MapaMuscular("", p.itens.map { it.parte.id }.distinct(), emptyList(), altura = 94.dp) }
        }
        Texto(paraQueServe(e.treinadas(p), p.corpoInteiro, e.foco), 13.5f, altura = MEDIA)
        for (o in p.observacoes) Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Texto(textoDaObservacao(o, e.escolhas, minutos), 13f, cor = c.inkSecondary, altura = MEDIA)
            val incluir = (o as? Observacao.Falta)?.incluir
            if (incluir != null) Pilula("Incluir ${incluir.nome.lowercase()}", fundo = c.accentSoft, cor = c.accent, tamanho = 13f, lados = 14.dp) { e.incluirEquipamento(incluir) }
        }
    }
}

@Composable
private fun NadaCoube(e: EstadoGerador, p: Plano, minutos: Int) = Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(12.dp)) {
    Titulo("Nenhum exercício encontrado", 19f, peso = 700, espaco = -0.02f)
    for (o in p.observacoes) Texto(textoDaObservacao(o, e.escolhas, minutos), 14f, cor = cores.inkSecondary, altura = MEDIA)
    val incluir = p.observacoes.firstNotNullOfOrNull { (it as? Observacao.Falta)?.incluir }
    if (incluir != null) Botao("Incluir ${incluir.nome.lowercase()}") { e.incluirEquipamento(incluir) }
    BotaoCalmo("Mudar escolhas", fundo = Color.Transparent, cor = cores.accent, tamanho = 14.5f) { e.voltarAsEscolhas() }
}

@Composable
private fun Cuidados(aberto: Boolean, aoMudar: () -> Unit) = Column(Modifier.fillMaxWidth().grupo()) {
    CabecaQueAbre("Antes de começar", null, aberto, tamanho = 15.5f, peso = 600, aoTocar = aoMudar)
    Desdobrar(aberto) {
        Column(Modifier.padding(start = 16.dp, end = 16.dp, bottom = 16.dp), Arrangement.spacedBy(8.dp)) {
            for (linha in SEGURANCA) Texto(linha, 13.5f, cor = cores.inkSecondary, altura = MEDIA)
        }
    }
}

@Composable
private fun LinhaDoPlano(e: EstadoGerador, item: Planejado) {
    val loja = LocalLoja.current
    val c = cores
    val ex = remember(item.slug, loja.treino.treinos) { e.exercicio(item.slug) } ?: return
    Row(Modifier.fillMaxWidth().padding(end = 12.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
        Row(
            Modifier.weight(1f).toque { loja.treino.abrirDetalhe(ex) }.heightIn(min = 72.dp).padding(start = 16.dp, top = 12.dp, bottom = 12.dp),
            Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
        ) {
            Miniatura(ex)
            Column(Modifier.weight(1f), Arrangement.spacedBy(2.dp)) {
                Texto(ex.namePt, 14.5f, peso = 600, altura = MEDIA)
                Texto(textoDaDose(item), 12.5f)
                Texto("Trabalha ${item.parte.trabalha}", 12f, cor = c.inkSecondary)
                Texto(textoDoDescanso(item.dose.descanso), 12f, cor = c.inkSecondary)
            }
        }
        Pilula("Trocar", fundo = c.bgWell, tamanho = 12.5f, rotulo = "Trocar ${ex.namePt}") { loja.nav.abrir(Janela.TrocarGerado(e, item.slug)) }
    }
}
