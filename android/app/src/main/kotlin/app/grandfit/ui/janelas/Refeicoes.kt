package app.grandfit.ui.janelas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import app.grandfit.dados.ItemRefeicao
import app.grandfit.dados.Refeicao
import app.grandfit.dados.arredondar
import app.grandfit.dados.inteiro
import app.grandfit.dados.medidaEmPortugues
import app.grandfit.dados.movido
import app.grandfit.estado.Janela
import app.grandfit.ui.Botao
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.DesenhoRefeicao
import app.grandfit.ui.Divisa
import app.grandfit.ui.Folha
import app.grandfit.ui.Icones
import app.grandfit.ui.ListaOrdenavel
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.Pilula
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.contorno
import app.grandfit.ui.cores
import app.grandfit.ui.fecharEsta
import app.grandfit.ui.fundo
import app.grandfit.ui.trecho

@Composable
fun RefeicaoAberta(id: String) {
    val loja = LocalLoja.current
    val r = loja.diario.hoje.meals.firstOrNull { it.id == id } ?: return
    val c = cores
    Folha(
        r.name,
        "${inteiro(r.totalKcal)} kcal · P ${arredondar(r.totalProteinG)} g · C ${arredondar(r.totalCarbsG)} g · G ${arredondar(r.totalFatG)} g",
        rodape = { Botao("Adicionar alimento", icone = Icones.plusBold) { loja.diario.abrirBusca(r.id) } },
    ) {
        if (r.entries.isEmpty()) SemAlimentos(r) else {
            Row(Modifier.padding(bottom = 16.dp), Arrangement.spacedBy(8.dp)) {
                QuadroDeMacro("Proteína", r.totalProteinG, c.macroProtein)
                QuadroDeMacro("Carbo", r.totalCarbsG, c.macroCarb)
                QuadroDeMacro("Gordura", r.totalFatG, c.macroFat)
            }
            Column(Modifier.fillMaxWidth().fundo(c.bgSurface, 18).contorno(c.lineHairline, 18)) {
                r.entries.forEachIndexed { i, item ->
                    if (i > 0) Divisa()
                    LinhaDoItem(item)
                }
            }
            Row(Modifier.fillMaxWidth().padding(top = 12.dp), Arrangement.spacedBy(4.dp, Alignment.End)) {
                Pilula("Renomear", icone = Icones.notePencilDuotone, tamanhoIcone = 15, cor = c.inkSecondary, tamanho = 13f) { loja.nav.abrir(Janela.RenomearRefeicao(r.id)) }
                Pilula("Copiar de ontem", icone = Icones.copyDuotone, tamanhoIcone = 15, cor = c.inkSecondary, tamanho = 13f) { loja.fazer { loja.diario.copiarDeOntem(r.id) } }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun SemAlimentos(r: Refeicao) {
    val loja = LocalLoja.current
    val c = cores
    Column(Modifier.fillMaxWidth().padding(vertical = 32.dp), Arrangement.spacedBy(12.dp), Alignment.CenterHorizontally) {
        Box(Modifier.size(56.dp).fundo(c.bgWell, 18).contorno(c.lineHairline.copy(alpha = 0.75f), 18), Alignment.Center) { DesenhoRefeicao(r.slug, 38) }
        Texto("Nenhum alimento registrado ainda", 15f, peso = 600, alinhar = TextAlign.Center)
        Texto("Adicione alimentos ou copie a refeição de ontem em um toque.", 13.5f, cor = c.inkSecondary, alinhar = TextAlign.Center)
        FlowRow(Modifier.padding(top = 4.dp), Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally), Arrangement.spacedBy(8.dp)) {
            Pilula("Copiar de ontem", icone = Icones.copyDuotone, fundo = c.bgWell) { loja.fazer { loja.diario.copiarDeOntem(r.id) } }
            Pilula("Renomear", icone = Icones.notePencilDuotone, fundo = c.bgWell) { loja.nav.abrir(Janela.RenomearRefeicao(r.id)) }
        }
    }
}

@Composable
private fun RowScope.QuadroDeMacro(nome: String, gramas: Double, cor: Color) = Column(
    Modifier.weight(1f).fundo(cores.bgWell, 14).padding(horizontal = 6.dp, vertical = 8.dp), horizontalAlignment = Alignment.CenterHorizontally,
) {
    Texto(nome, 11f, peso = 500, cor = cores.inkSecondary)
    Texto("${arredondar(gramas)} g", 15f, peso = 700, cor = cor)
}

@Composable
private fun LinhaDoItem(item: ItemRefeicao) {
    val loja = LocalLoja.current
    val c = cores
    Column(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 12.dp), Arrangement.spacedBy(4.dp)) {
        Texto(item.foodName, 15f, peso = 600, altura = MEDIA)
        Texto(
            "${medidaEmPortugues(item.servingLabel)} · P ${arredondar(item.proteinG)} · C ${arredondar(item.carbsG)} · G ${arredondar(item.fatG)}",
            12.5f, cor = c.inkSecondary,
        )
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp), verticalAlignment = Alignment.CenterVertically) {
            Texto(
                buildAnnotatedString {
                    append(inteiro(item.kcal))
                    withStyle(trecho(c.inkTertiary, 400, 11f)) { append(" kcal") }
                },
                14.5f, Modifier.weight(1f), peso = 600,
            )
            BotaoIcone(Icones.slidersHorizontalDuotone, "Editar porção de ${item.foodName}", fundo = c.bgWell) { loja.nav.abrir(Janela.EditarPorcao(item)) }
            BotaoIcone(Icones.copyDuotone, "Duplicar ${item.foodName}") { loja.fazer { loja.diario.duplicar(item) } }
            BotaoIcone(Icones.trashDuotone, "Remover ${item.foodName}", cor = c.signalOver) { loja.fazer { loja.diario.remover(item) } }
        }
    }
}

/** Criar uma refeição, ou renomear a de [id]. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun NomeDaRefeicao(id: String?) {
    val loja = LocalLoja.current
    val fechar = fecharEsta()
    var nome by remember { mutableStateOf(loja.diario.hoje.meals.firstOrNull { it.id == id }?.name.orEmpty()) }
    fun salvar() {
        if (nome.isBlank()) return
        loja.fazer { if (id != null) loja.diario.renomearRefeicao(id, nome) else loja.diario.criarRefeicao(nome) }
        fechar()
    }
    Folha(
        if (id != null) "Renomear refeição" else "Nova refeição",
        if (id != null) "Os alimentos registrados continuam nela" else "Adicione horários extras à sua rotina",
        rodape = { Botao(if (id != null) "Salvar nome" else "Criar refeição", ligado = nome.isNotBlank(), aoTocar = ::salvar) },
    ) {
        CampoComNome("Nome da refeição", nome, { nome = it }, dica = "Ex.: Pré-treino, Ceia...", limite = 40, aoConcluir = ::salvar)
        if (id == null) {
            FlowRow(Modifier.padding(top = 16.dp), Arrangement.spacedBy(8.dp), Arrangement.spacedBy(8.dp)) {
                for (sugestao in listOf("Pré-treino", "Pós-treino", "Ceia", "Café da tarde")) {
                    Pilula(sugestao, fundo = cores.bgWell, tamanho = 13f, altura = 40.dp) { nome = sugestao }
                }
            }
        }
    }
}

@Composable
fun OrganizarRefeicoes() {
    val loja = LocalLoja.current
    val c = cores
    val todas = loja.diario.hoje.meals
    val ativas = todas.filter { !it.isArchived }
    val apagadas = todas.filter { it.isArchived }
    var anuncio by remember { mutableStateOf("") }
    fun mover(de: Int, para: Int) = loja.fazer { loja.diario.ordenarRefeicoes(ativas.map { it.id }.movido(de, para)) }
    fun passo(de: Int, para: Int) {
        anuncio = "${ativas[de].name}: posição ${para + 1} de ${ativas.size}"
        mover(de, para)
    }
    Folha(
        "Organizar refeições", "Vale para todos os dias do diário",
        rodape = { Botao("Nova refeição", icone = Icones.plusBold) { loja.nav.abrir(Janela.NovaRefeicao) } },
    ) {
        Texto(
            "Segure uma refeição e arraste para mudar a ordem, ou use as setas.", 13.5f,
            Modifier.padding(bottom = 12.dp).semantics { liveRegion = LiveRegionMode.Polite; if (anuncio.isNotEmpty()) contentDescription = anuncio },
            cor = c.inkSecondary, altura = MEDIA,
        )
        ListaOrdenavel(ativas, { it.id }, ::mover, Modifier.fillMaxWidth().fundo(c.bgSurface, 18).contorno(c.lineHairline, 18)) { i, r ->
            Column {
                Row(Modifier.padding(start = 12.dp, end = 4.dp, top = 6.dp, bottom = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                    DesenhoRefeicao(r.slug, 26)
                    Texto(r.name, 15f, Modifier.weight(1f).padding(horizontal = 8.dp), peso = 600, altura = MEDIA)
                    val primeira = i == 0
                    val ultima = i == ativas.lastIndex
                    BotaoIcone(Icones.caretUpBold, "Subir ${r.name}", Modifier.alpha(if (primeira) 0.5f else 1f), lado = 40, tamanho = 14, ligado = !primeira) { passo(i, i - 1) }
                    BotaoIcone(Icones.caretDownBold, "Descer ${r.name}", Modifier.alpha(if (ultima) 0.5f else 1f), lado = 40, tamanho = 14, ligado = !ultima) { passo(i, i + 1) }
                    BotaoIcone(Icones.trashDuotone, "Apagar ${r.name}", cor = c.signalOver, ligado = ativas.size > 1) { loja.fazer { loja.diario.apagarRefeicao(r.id) } }
                }
                if (i < ativas.lastIndex) Divisa()
            }
        }
        Texto(
            if (ativas.size == 1) "O diário precisa de pelo menos uma refeição." else "Ao apagar uma refeição, os alimentos já registrados continuam nos dias deles.",
            12.5f, Modifier.padding(start = 4.dp, end = 4.dp, top = 10.dp), cor = c.inkSecondary, altura = MEDIA,
        )
        if (apagadas.isNotEmpty()) {
            Titulo("Apagadas", 14.5f, Modifier.padding(start = 4.dp, top = 20.dp, bottom = 6.dp))
            Column(Modifier.fillMaxWidth().fundo(c.bgSurface, 18).contorno(c.lineHairline, 18)) {
                apagadas.forEachIndexed { i, r ->
                    if (i > 0) Divisa()
                    Row(
                        Modifier.fillMaxWidth().heightIn(min = 56.dp).padding(start = 12.dp, end = 6.dp, top = 6.dp, bottom = 6.dp),
                        Arrangement.spacedBy(8.dp), Alignment.CenterVertically,
                    ) {
                        DesenhoRefeicao(r.slug, 26)
                        Texto(r.name, 15f, Modifier.weight(1f).widthIn(min = 90.dp), cor = c.inkSecondary, altura = MEDIA)
                        Pilula("Trazer de volta", cor = c.accent, lados = 10.dp, rotulo = "Trazer ${r.name} de volta") { loja.fazer { loja.diario.trazerDeVolta(r.id) } }
                    }
                }
            }
        }
    }
}
