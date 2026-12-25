package app.grandfit.ui.telas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import app.grandfit.dados.Alimento
import app.grandfit.dados.Receita
import app.grandfit.dados.arredondar
import app.grandfit.dados.inteiro
import app.grandfit.dados.medidaEmPortugues
import app.grandfit.dados.quantos
import app.grandfit.estado.Filtro
import app.grandfit.estado.Janela
import app.grandfit.estado.RascunhoAlimento
import app.grandfit.estado.Tela
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.CURTA
import app.grandfit.ui.DesenhoRefeicao
import app.grandfit.ui.Divisa
import app.grandfit.ui.Entrando
import app.grandfit.ui.IconeQueTroca
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.MenuDeOpcoes
import app.grandfit.ui.PaginaLista
import app.grandfit.ui.Pilula
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.comTeclado
import app.grandfit.ui.contorno
import app.grandfit.ui.cores
import app.grandfit.ui.estilo
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.parteDoGrupo
import app.grandfit.ui.toque
import app.grandfit.ui.vidro
import kotlinx.coroutines.delay
import app.grandfit.ui.Filtro as BotaoFiltro

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun Busca() {
    val loja = LocalLoja.current
    val a = loja.alimentos
    val c = cores
    val receitas = a.filtro == Filtro.Receitas
    val lista = rememberLazyListState()
    var escolhidos by remember { mutableStateOf(emptyList<Alimento>()) }
    // Outra busca começa do alto da lista.
    LaunchedEffect(a.texto, a.filtro) { if (lista.firstVisibleItemIndex > 3) lista.scrollToItem(0) }

    Box(Modifier.fillMaxSize()) {
        PaginaLista(96.dp, lista) {
            item("titulo") {
                Row(Modifier.padding(top = 4.dp, bottom = 14.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                    BotaoIcone(Icones.arrowLeftBold, "Voltar ao diário", cor = c.inkPrimary, fundo = c.bgSurface, borda = c.lineHairline) { loja.nav.voltar() }
                    Titulo("Buscar", 26f, peso = 700, altura = CURTA, espaco = -0.03f)
                    Box(Modifier.weight(1f), Alignment.CenterEnd) {
                        SeletorDeRefeicao { if (a.filtro == Filtro.Recentes) a.filtrar(Filtro.Recentes) }
                    }
                }
            }
            item("barra") { BarraDeBusca() }
            item("filtros") {
                FlowRow(Modifier.padding(bottom = 14.dp), Arrangement.spacedBy(6.dp), Arrangement.spacedBy(6.dp)) {
                    for (f in Filtro.entries) BotaoFiltro(f.nome, a.filtro == f) { a.filtrar(f) }
                }
            }
            if (a.texto.isEmpty() && a.recentes.isNotEmpty() && !receitas) item("termos") {
                Entrando {
                    FlowRow(Modifier.padding(bottom = 14.dp), Arrangement.spacedBy(6.dp), Arrangement.spacedBy(6.dp)) {
                        for (termo in a.recentes) {
                            Pilula(termo, icone = Icones.clockCounterClockwiseDuotone, tamanhoIcone = 14, fundo = c.bgWell, cor = c.inkSecondary, tamanho = 12.5f, altura = 38.dp) {
                                a.filtrar(Filtro.Todos)
                                a.repetirBusca(termo)
                            }
                        }
                    }
                }
            }
            if (receitas) {
                if (a.receitas.isEmpty()) item("sem-receitas") { SemReceitas() }
                itemsIndexed(a.receitas, { _, r -> r.id }) { i, r ->
                    Column(Modifier.parteDoGrupo(i == 0, i == a.receitas.lastIndex)) {
                        if (i > 0) Divisa()
                        LinhaDaReceita(r)
                    }
                }
            } else if (a.resultados.isEmpty()) {
                item("vazio") { SemResultado() }
            } else {
                item("cabecalho") {
                    Row(Modifier.padding(start = 4.dp, end = 4.dp, bottom = 14.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                        Titulo(
                            if (a.texto.isNotEmpty()) "Resultados para \"${a.texto}\"" else when (a.filtro) {
                                Filtro.Recentes -> "Recentes · ${loja.diario.alvo.name}"
                                Filtro.Frequentes -> "Mais usados por você"
                                Filtro.Favoritos -> "Seus favoritos"
                                else -> "Catálogo TACO & alimentos"
                            },
                            13.5f, Modifier.weight(1f),
                        )
                        Texto(if (escolhidos.isEmpty()) "Marque vários" else quantos(escolhidos.size, "selecionado", "selecionados"), 12f, cor = c.inkSecondary)
                    }
                }
                itemsIndexed(a.resultados, { _, f -> f.id }) { i, f ->
                    Column(Modifier.parteDoGrupo(i == 0, i == a.resultados.lastIndex)) {
                        if (i > 0) Divisa()
                        val marcado = escolhidos.any { it.id == f.id }
                        LinhaDoAlimento(f, marcado) { escolhidos = if (marcado) escolhidos.filterNot { it.id == f.id } else escolhidos + f }
                    }
                }
            }
            item("criar") {
                Row(
                    Modifier.padding(top = 14.dp).fillMaxWidth().grupo().padding(horizontal = 16.dp, vertical = 14.dp),
                    Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
                ) {
                    Column(Modifier.weight(1f)) {
                        Texto("Não encontrou?", 14.5f, peso = 600)
                        Texto("Cadastre um alimento ou monte uma receita.", 12.5f, cor = c.inkSecondary)
                    }
                    Pilula("Criar alimento", icone = Icones.plusBold, tamanhoIcone = 13, fundo = c.accent, cor = c.onAccent, lados = 16.dp) { loja.nav.abrir(Tela.Criar()) }
                }
            }
        }
        if (escolhidos.isNotEmpty()) {
            Box(Modifier.align(Alignment.BottomCenter).imePadding().navigationBarsPadding().padding(horizontal = 16.dp, vertical = 14.dp).widthIn(max = 398.dp)) {
                Entrando(desce = 12) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        Box(Modifier.toque("Limpar seleção múltipla") { escolhidos = emptyList() }.vidro(CircleShape).padding(18.dp)) { Simbolo(Icones.xBold, 16, c.inkPrimary) }
                        Row(
                            Modifier.weight(1f).toque {
                                val lote = escolhidos
                                escolhidos = emptyList()
                                loja.fazer { loja.diario.adicionarVarios(lote) }
                            }.fundo(c.accent, 26).heightIn(min = 52.dp).padding(horizontal = 18.dp, vertical = 8.dp),
                            Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally), Alignment.CenterVertically,
                        ) {
                            Simbolo(Icones.plusBold, 14, c.onAccent)
                            Texto(
                                "Adicionar ${quantos(escolhidos.size, "item", "itens")} em ${loja.diario.alvo.name} · ${inteiro(escolhidos.sumOf(::kcalDaMedida))} kcal",
                                14.5f, Modifier.weight(1f, false), peso = 700, cor = c.onAccent, altura = CURTA, alinhar = TextAlign.Center,
                            )
                        }
                    }
                }
            }
        }
    }
}

private fun kcalDaMedida(a: Alimento): Double = arredondar(a.kcalPer100 * (a.medidaPadrao?.amountInBase ?: 100.0) / 100).toDouble()

/** Em qual refeição os alimentos entram. [escuro]: sobre a imagem da câmera. */
@Composable
fun SeletorDeRefeicao(escuro: Boolean = false, aoMudar: () -> Unit = {}) {
    val loja = LocalLoja.current
    val c = cores
    val alvo = loja.diario.alvo
    var aberto by remember { mutableStateOf(false) }
    val cor = if (escuro) Color(0xFFF5F7FA) else c.accent
    Box {
        Row(
            Modifier.toque("Refeição destino: ${alvo.name}", papel = Role.DropdownList) { aberto = true }
                .fundo(if (escuro) Color(0xB8141822) else c.accentSoft, 22).contorno(if (escuro) Color.White.copy(alpha = 0.18f) else Color.Transparent, 22)
                .heightIn(min = 44.dp).padding(horizontal = 14.dp, vertical = 6.dp),
            Arrangement.spacedBy(6.dp), Alignment.CenterVertically,
        ) {
            DesenhoRefeicao(alvo.slug, 20)
            Texto(alvo.name, 13.5f, Modifier.weight(1f, false), peso = 600, cor = cor, altura = CURTA)
            Simbolo(Icones.caretDownBold, 12, cor)
        }
        if (aberto) {
            val refeicoes = loja.diario.hoje.refeicoes
            MenuDeOpcoes(refeicoes.map { it.id to it.name }, alvo.id, { aberto = false }, { id -> DesenhoRefeicao(refeicoes.first { it.id == id }.slug, 22) }) {
                loja.diario.mirar(it)
                aoMudar()
            }
        }
    }
}

@Composable
private fun BarraDeBusca() {
    val loja = LocalLoja.current
    val a = loja.alimentos
    val c = cores
    Row(
        Modifier.padding(bottom = 14.dp).fillMaxWidth().vidro(Pilula).heightIn(min = 54.dp).padding(start = 16.dp, end = 6.dp),
        Arrangement.spacedBy(8.dp), Alignment.CenterVertically,
    ) {
        Simbolo(Icones.magnifyingGlassDuotone, 20, c.inkSecondary)
        BasicTextField(
            a.texto, a::escrever, Modifier.weight(1f).comTeclado().semantics { contentDescription = "Buscar alimento ou marca" },
            textStyle = estilo(16f, c.inkPrimary), singleLine = true, cursorBrush = SolidColor(c.accent),
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
        ) { interno ->
            Box(Modifier.heightIn(min = 48.dp), Alignment.CenterStart) {
                if (a.texto.isEmpty()) Texto("Buscar alimento...", 16f, cor = c.inkTertiary, altura = CURTA)
                interno()
            }
        }
        if (a.texto.isNotEmpty()) BotaoIcone(Icones.xBold, "Limpar busca", lado = 40, tamanho = 13, cor = c.inkTertiary) { a.escrever("") }
        Pilula("Escanear", icone = Icones.barcodeDuotone, tamanhoIcone = 18, fundo = c.accentSoft, cor = c.accent, lados = 14.dp, rotulo = "Escanear código de barras") { loja.nav.abrir(Tela.Leitor()) }
    }
}

/** O sinal de mais vira um visto por um instante, e um segundo toque sem querer não repete. */
@Composable
private fun Adicionar(rotulo: String, acao: suspend () -> Unit) {
    val loja = LocalLoja.current
    val c = cores
    var feito by remember { mutableStateOf(false) }
    LaunchedEffect(feito) {
        if (feito) {
            delay(650)
            feito = false
        }
    }
    val cor = if (feito) c.signalExercise else c.accent
    Box(
        Modifier.toque(rotulo) {
            if (!feito) {
                feito = true
                loja.fazer(acao)
            }
        }.fundo(if (feito) c.signalExerciseSoft else c.accentSoft, CircleShape).padding(14.dp),
    ) { IconeQueTroca(if (feito) Icones.checkBold else Icones.plusBold, 16, cor) }
}

@Composable
private fun LinhaDoAlimento(f: Alimento, marcado: Boolean, aoMarcar: () -> Unit) {
    val loja = LocalLoja.current
    val c = cores
    Row(Modifier.fillMaxWidth().padding(start = 6.dp, end = 12.dp, top = 10.dp, bottom = 10.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(
            Modifier.semantics { stateDescription = if (marcado) "Marcado" else "Não marcado" }
                .toque("Selecionar ${f.name} para adicionar em lote", papel = Role.Checkbox, aoTocar = aoMarcar).padding(11.dp),
        ) { Simbolo(if (marcado) Icones.checkSquareDuotone else Icones.squareDuotone, 22, if (marcado) c.accent else c.inkTertiary) }
        Column(Modifier.weight(1f).toque { loja.nav.abrir(Janela.Porcao(f)) }.heightIn(min = 44.dp).padding(vertical = 2.dp), Arrangement.Center) {
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                Texto(f.name, 15f, Modifier.weight(1f, false), peso = 600, altura = MEDIA)
                if (f.isVerified) Simbolo(Icones.shieldCheckDuotone, 15, c.accent, Modifier.semantics { contentDescription = "Tabela verificada" })
            }
            Texto(
                "${f.brand?.let { "$it · " }.orEmpty()}${f.medidaPadrao?.let { medidaEmPortugues(it.label) } ?: "100 ${f.baseUnit}"} · ${inteiro(kcalDaMedida(f))} kcal",
                12.5f, Modifier.padding(top = 2.dp), cor = c.inkSecondary,
            )
        }
        Box(
            Modifier.semantics { stateDescription = if (f.isFavorite) "Favorito" else "Não é favorito" }
                .toque(if (f.isFavorite) "Remover ${f.name} dos favoritos" else "Favoritar ${f.name}") { loja.fazer { loja.alimentos.favoritar(f) } }.padding(13.dp),
        ) { IconeQueTroca(if (f.isFavorite) Icones.starFill else Icones.starDuotone, 18, if (f.isFavorite) c.mealBreakfast else c.inkTertiary) }
        Adicionar("Adicionar ${f.name} em ${loja.diario.alvo.name}") { loja.diario.adicionar(f) }
    }
}

@Composable
private fun LinhaDaReceita(r: Receita) {
    val loja = LocalLoja.current
    val c = cores
    Row(Modifier.fillMaxWidth().padding(start = 16.dp, end = 12.dp, top = 10.dp, bottom = 10.dp), Arrangement.spacedBy(4.dp), Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                Texto(r.name, 15f, Modifier.weight(1f, false), peso = 600, altura = MEDIA)
                Texto(
                    if (r.kind == "combo") "Combo" else "Receita", 11f, Modifier.fundo(c.accentSoft, Pilula).padding(horizontal = 8.dp, vertical = 2.dp),
                    peso = 600, cor = c.accent,
                )
            }
            Texto("${inteiro(r.kcalPerServing)} kcal · P ${arredondar(r.proteinPerServing)} g · ${quantos(r.items.size, "item", "itens")}", 12.5f, Modifier.padding(top = 2.dp), cor = c.inkSecondary)
        }
        BotaoIcone(Icones.trashDuotone, "Excluir ${r.name}", tamanho = 16, cor = c.inkTertiary) { loja.fazer { loja.alimentos.apagarReceita(r) } }
        Adicionar("Adicionar ${r.name} em ${loja.diario.alvo.name}") { loja.alimentos.lancar(r) }
    }
}

@Composable
private fun Quadro(titulo: String, texto: String, acao: (@Composable () -> Unit)?) = Column(
    Modifier.fillMaxWidth().grupo().padding(horizontal = 20.dp, vertical = 32.dp), Arrangement.spacedBy(8.dp), Alignment.CenterHorizontally,
) {
    Texto(titulo, 15f, peso = 600, alinhar = TextAlign.Center)
    Texto(texto, 13.5f, cor = cores.inkSecondary, alinhar = TextAlign.Center)
    acao?.invoke()
}

@Composable
private fun SemReceitas() {
    val loja = LocalLoja.current
    Quadro("Nenhuma receita ou combo salvo", "Monte suas refeições recorrentes para lançar em 1 toque.") {
        Pilula("Criar receita ou combo", icone = Icones.plusBold, tamanhoIcone = 13, fundo = cores.accentSoft, cor = cores.accent, lados = 16.dp) {
            loja.nav.abrir(Tela.Criar(RascunhoAlimento(receita = true)))
        }
    }
}

@Composable
private fun SemResultado() {
    val a = LocalLoja.current.alimentos
    val termo = a.texto.trim()
    Quadro(
        when {
            a.buscando -> "Buscando alimentos..."
            termo.isNotEmpty() -> "Nenhum resultado para \"$termo\""
            a.filtro == Filtro.Favoritos -> "Nenhum alimento favorito ainda"
            a.filtro == Filtro.Recentes -> "Nenhum registro recente nesta refeição"
            a.filtro == Filtro.Frequentes -> "Seus alimentos mais usados vão aparecer aqui"
            else -> "Nenhum alimento encontrado"
        },
        when {
            termo.isNotEmpty() -> "Tente outro termo, leia o código de barras ou cadastre o item abaixo."
            a.filtro != Filtro.Todos -> "Explore todo o catálogo brasileiro para adicionar seu próximo item."
            else -> "Leia o código de barras ou cadastre o alimento abaixo."
        },
        if (a.buscando || termo.isEmpty() && a.filtro == Filtro.Todos) null else {
            {
                Pilula(if (termo.isNotEmpty()) "Limpar busca" else "Ver catálogo completo", fundo = cores.accentSoft, cor = cores.accent, lados = 16.dp) {
                    a.escrever("")
                    a.filtrar(Filtro.Todos)
                }
            }
        },
    )
}
