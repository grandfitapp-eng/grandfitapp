package app.grandfit.ui.telas

import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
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
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import app.grandfit.dados.Exercicio
import app.grandfit.dados.FILTRO_EQUIPAMENTOS
import app.grandfit.dados.FILTRO_MUSCULOS
import app.grandfit.dados.equipamento
import app.grandfit.dados.musculo
import app.grandfit.dados.quantos
import app.grandfit.estado.Escolher
import app.grandfit.estado.FiltroExercicios
import app.grandfit.estado.Janela
import app.grandfit.estado.Loja
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.CURTA
import app.grandfit.ui.Divisa
import app.grandfit.ui.Icone
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.Miniatura
import app.grandfit.ui.PaginaLista
import app.grandfit.ui.Pilula
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.Voltar
import app.grandfit.ui.comTeclado
import app.grandfit.ui.cores
import app.grandfit.ui.estilo
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.parteDoGrupo
import app.grandfit.ui.toque
import app.grandfit.ui.vidro

/** O que a biblioteca faz com o exercício escolhido. Nulo quando é só para ver. */
fun aoEscolher(loja: Loja, modo: Escolher): ((Exercicio) -> Unit)? = when (modo) {
    Escolher.SoVer -> null
    is Escolher.ParaFicha -> { ex ->
        loja.nav.voltar()
        modo.aoEscolher(ex)
    }
    Escolher.ParaTreino -> { ex ->
        loja.nav.voltar()
        loja.fazer { loja.treino.incluirNoTreino(ex) }
    }
    is Escolher.Trocar -> { ex ->
        loja.nav.voltar()
        loja.fazer { loja.treino.substituir(modo.posicao, ex) }
    }
}

@Composable
fun Biblioteca(modo: Escolher) {
    val loja = LocalLoja.current
    val t = loja.treino
    val f = t.filtro
    val c = cores
    val escolher = aoEscolher(loja, modo)
    val (titulo, rotulo) = when (modo) {
        Escolher.SoVer -> "Exercícios" to null
        is Escolher.ParaFicha -> "Escolher exercício" to "Adicionar à ficha"
        Escolher.ParaTreino -> "Adicionar ao treino" to "Adicionar ao treino"
        is Escolher.Trocar -> "Substituir exercício" to "Substituir por este"
    }
    val lista = rememberLazyListState()
    LaunchedEffect(f) { if (lista.firstVisibleItemIndex > 4) lista.scrollToItem(0) }

    PaginaLista(24.dp, lista) {
        item("titulo") {
            Row(Modifier.fillMaxWidth().padding(top = 4.dp, bottom = 14.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                Voltar()
                Titulo(titulo, 18f, Modifier.weight(1f), peso = 700, altura = CURTA, espaco = -0.02f, alinhar = TextAlign.Center)
                Pilula("Criar", icone = Icones.plusBold, tamanhoIcone = 12, fundo = c.accentSoft, cor = c.accent, tamanho = 13f, rotulo = "Criar exercício") {
                    loja.nav.abrir(Janela.CriarExercicio)
                }
            }
        }
        item("busca") { BuscaDeExercicios(f) }
        item("equipamentos") {
            Tira("Filtrar por equipamento", 14.dp) {
                Opcao("Favoritos", f.soFavoritos, if (f.soFavoritos) c.mealBreakfastSoft else c.bgSurface, if (f.soFavoritos) c.mealBreakfast else c.inkSecondary, icone = if (f.soFavoritos) Icones.starFill else Icones.starDuotone) {
                    t.filtrar(f.copy(soFavoritos = !f.soFavoritos))
                }
                if (t.preferencias.availableEquipment.isNotEmpty()) DeEquipamento("Meus equip.", f.meusEquipamentos) {
                    t.filtrar(f.copy(meusEquipamentos = !f.meusEquipamentos, equipamento = "all"))
                }
                for ((id, nome) in FILTRO_EQUIPAMENTOS) DeEquipamento(nome, !f.meusEquipamentos && f.equipamento == id) {
                    t.filtrar(f.copy(equipamento = id, meusEquipamentos = false))
                }
            }
        }
        item("musculos") {
            Tira("Filtrar por grupo muscular", 10.dp) {
                for ((id, nome) in FILTRO_MUSCULOS) {
                    val ativo = f.musculo == id
                    Opcao(nome, ativo, if (ativo) c.accentSoft else c.bgWell, if (ativo) c.accent else c.inkSecondary, false, 12f, 34.dp) {
                        t.filtrar(f.copy(musculo = id))
                    }
                }
            }
        }
        item("total") {
            Row(Modifier.fillMaxWidth().heightIn(min = 36.dp).padding(horizontal = 4.dp), Arrangement.SpaceBetween, Alignment.CenterVertically) {
                Texto(if (t.buscando) "Buscando no catálogo..." else quantos(t.total, "exercício", "exercícios"), 12.5f, cor = c.inkSecondary)
                if (!f.vazio) Texto("Limpar filtros", 12.5f, Modifier.toque { t.filtrar(FiltroExercicios()) }.padding(vertical = 8.dp), peso = 600, cor = c.accent)
            }
        }
        val achados = t.achados
        if (achados.isEmpty()) item("vazio") { NadaAchado(f) }
        else itemsIndexed(achados, { _, ex -> ex.id }, { _, _ -> "exercicio" }) { i, ex ->
            Column(Modifier.parteDoGrupo(i == 0, i == achados.lastIndex)) {
                if (i > 0) Divisa()
                LinhaDoExercicio(ex, modo is Escolher.Trocar, { t.abrirDetalhe(ex, rotulo, escolher) }, escolher?.let { { it(ex) } })
            }
        }
    }
}

@Composable
private fun BuscaDeExercicios(f: FiltroExercicios) {
    val t = LocalLoja.current.treino
    val c = cores
    Row(
        Modifier.padding(bottom = 14.dp).fillMaxWidth().vidro(app.grandfit.ui.canto(16)).heightIn(min = 48.dp).padding(start = 14.dp, end = 6.dp),
        Arrangement.spacedBy(10.dp), Alignment.CenterVertically,
    ) {
        Simbolo(Icones.magnifyingGlassDuotone, 18, c.inkTertiary)
        BasicTextField(
            f.texto, { t.filtrar(f.copy(texto = it)) },
            Modifier.weight(1f).comTeclado().semantics { contentDescription = "Buscar exercícios" },
            textStyle = estilo(15.5f, c.inkPrimary), singleLine = true,
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search), cursorBrush = SolidColor(c.accent),
        ) { campo ->
            Box(contentAlignment = Alignment.CenterStart) {
                if (f.texto.isEmpty()) Texto("Buscar supino, agachamento, prancha...", 15.5f, cor = c.inkTertiary)
                campo()
            }
        }
        if (f.texto.isNotEmpty()) BotaoIcone(Icones.xBold, "Limpar busca", lado = 40, tamanho = 13, cor = c.inkTertiary) { t.filtrar(f.copy(texto = "")) }
    }
}

/** Filtros em uma linha que rola para o lado. */
@Composable
private fun Tira(rotulo: String, embaixo: Dp, conteudo: @Composable () -> Unit) = Row(
    Modifier.fillMaxWidth().padding(bottom = embaixo).semantics { contentDescription = rotulo }.horizontalScroll(rememberScrollState()),
    Arrangement.spacedBy(6.dp), Alignment.CenterVertically,
) { conteudo() }

@Composable
private fun Opcao(
    texto: String, ativa: Boolean, fundo: Color, cor: Color, borda: Boolean = true, tamanho: Float = 12.5f, altura: Dp = 36.dp,
    icone: Icone? = null, aoTocar: () -> Unit,
) = Row(
    Modifier.semantics { stateDescription = if (ativa) "Marcado" else "Não marcado" }.toque(papel = Role.Checkbox, aoTocar = aoTocar)
        .fundo(fundo, Pilula).border(1.dp, if (borda) cores.lineHairline else Color.Transparent, Pilula)
        .heightIn(min = altura).padding(horizontal = 12.dp),
    Arrangement.spacedBy(4.dp), Alignment.CenterVertically,
) {
    if (icone != null) Simbolo(icone, 13, cor)
    Texto(texto, tamanho, peso = 600, cor = cor)
}

@Composable
private fun DeEquipamento(nome: String, ativo: Boolean, aoTocar: () -> Unit) =
    Opcao(nome, ativo, if (ativo) cores.accentFill else cores.bgSurface, if (ativo) cores.onAccent else cores.inkSecondary, aoTocar = aoTocar)

@Composable
private fun LinhaDoExercicio(ex: Exercicio, troca: Boolean, aoAbrir: () -> Unit, aoEscolher: (() -> Unit)?) {
    val c = cores
    Row(Modifier.fillMaxWidth().padding(end = 14.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
        Row(
            Modifier.weight(1f).toque(aoTocar = aoAbrir).heightIn(min = 70.dp).padding(start = 14.dp, top = 9.dp, bottom = 9.dp),
            Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
        ) {
            Miniatura(ex)
            Column(Modifier.weight(1f)) {
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                    Texto(ex.namePt, 14.5f, Modifier.weight(1f, false), peso = 600, altura = MEDIA)
                    if (ex.isFavorite) Simbolo(Icones.starFill, 12, c.mealBreakfast, Modifier.semantics { contentDescription = "Favorito" })
                }
                Texto("${musculo(ex.muscleGroup)} · ${equipamento(ex.equipment)}", 12f, Modifier.padding(top = 2.dp), cor = c.inkSecondary)
            }
        }
        if (aoEscolher != null) {
            BotaoIcone(if (troca) Icones.arrowsLeftRightDuotone else Icones.plusBold, "Selecionar ${ex.namePt}", tamanho = 16, cor = c.accent, fundo = c.accentSoft, aoTocar = aoEscolher)
        } else {
            BotaoIcone(Icones.caretRightBold, "Ver execução de ${ex.namePt}", lado = 40, tamanho = 14, cor = c.inkTertiary, aoTocar = aoAbrir)
        }
    }
}

@Composable
private fun NadaAchado(f: FiltroExercicios) {
    val loja = LocalLoja.current
    val c = cores
    Column(Modifier.fillMaxWidth().grupo().padding(24.dp), Arrangement.spacedBy(12.dp), Alignment.CenterHorizontally) {
        Texto(
            if (f.texto.isNotEmpty()) "Nenhum exercício encontrado para \"${f.texto}\"" else "Nenhum exercício encontrado com esses filtros",
            15f, peso = 600, alinhar = TextAlign.Center,
        )
        Texto("Limpe os filtros ativos ou cadastre um movimento personalizado para usar nas suas fichas.", 13f, cor = c.inkSecondary, alinhar = TextAlign.Center)
        Row(Modifier.padding(top = 4.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
            Pilula("Ver catálogo completo", Modifier.weight(1f, false), fundo = c.bgWell, lados = 16.dp) { loja.treino.filtrar(FiltroExercicios()) }
            Pilula("Criar exercício", Modifier.weight(1f, false), fundo = c.accentFill, cor = c.onAccent, lados = 16.dp) { loja.nav.abrir(Janela.CriarExercicio) }
        }
    }
}
