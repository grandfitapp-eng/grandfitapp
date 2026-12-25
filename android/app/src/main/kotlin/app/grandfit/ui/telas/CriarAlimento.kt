package app.grandfit.ui.telas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.foundation.rememberScrollState
import app.grandfit.dados.arredondar
import app.grandfit.dados.inteiro
import app.grandfit.dados.lerNumero
import app.grandfit.estado.Ingrediente
import app.grandfit.estado.RascunhoAlimento
import app.grandfit.estado.ReceitaNova
import app.grandfit.estado.Tela
import app.grandfit.ui.Botao
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.Campo
import app.grandfit.ui.Chave
import app.grandfit.ui.Desdobrar
import app.grandfit.ui.Divisa
import app.grandfit.ui.Entrando
import app.grandfit.ui.Icones
import app.grandfit.ui.LadoALado
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.NomeDoCampo
import app.grandfit.ui.Pagina
import app.grandfit.ui.Pilula
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.cores
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.janelas.CampoComNome
import app.grandfit.ui.janelas.Recado
import app.grandfit.ui.janelas.lembrarSalvar
import app.grandfit.ui.toque

/** Cadastrar um alimento, uma receita ou um combo. */
@Composable
fun CriarAlimento(r: RascunhoAlimento) {
    val loja = LocalLoja.current
    val c = cores
    val salvar = lembrarSalvar()
    val rolagem = rememberScrollState()
    var erro by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(erro) { if (erro != null) rolagem.animateScrollTo(0) }
    LaunchedEffect(r.receita) { erro = null }
    Pagina(embaixo = 20.dp, rolagem = rolagem) {
        LadoALado(espaco = 8.dp, noFim = true) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                Pilula("Cancelar", cor = c.inkSecondary, tamanho = 15f, lados = 8.dp) { loja.nav.voltar() }
                Titulo("Cadastrar", 17f, Modifier.weight(1f), peso = 700, alinhar = TextAlign.Center)
            }
            SeletorDeRefeicao()
        }
        Segmentos(listOf(false to "Alimento", true to "Receita / Combo"), r.receita, "Tipo de cadastro") { r.receita = it }
        Recado(erro, true)
        if (r.receita) Receita(r) else Alimento(r)
        Botao("Salvar e adicionar", Modifier.padding(top = 4.dp), fase = salvar.fase) {
            erro = r.problema()
            if (erro == null) salvar.agora({}) {
                gravar(loja.alimentos, r, loja.diario.alvo.id)
                true
            }
        }
    }
}

private suspend fun gravar(a: app.grandfit.estado.AlimentosLoja, r: RascunhoAlimento, refeicaoId: String) {
    fun valor(texto: String) = lerNumero(texto) ?: 0.0
    if (r.receita) {
        a.criarReceita(ReceitaNova(r.combo, r.nomeDaReceita, if (r.combo) 1.0 else valor(r.rende), r.ingredientes.map { it.alimento to valor(it.gramas) }), refeicaoId)
    } else {
        a.criarAlimento(
            r.nome, r.marca, r.codigo, r.unidade, r.medida, valor(r.gramas),
            valor(r.kcal), valor(r.proteina), valor(r.carbo), valor(r.gordura), r.compartilhar, refeicaoId,
        )
    }
}

@Composable
private fun Cartao(conteudo: @Composable ColumnScope.() -> Unit) =
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(14.dp), content = conteudo)

@Composable
private fun Alimento(r: RascunhoAlimento) {
    val loja = LocalLoja.current
    val c = cores
    Cartao {
        CampoComNome("Nome do alimento", r.nome, { r.nome = it }, dica = "Ex.: Iogurte natural integral", limite = 160, fundo = c.bgCanvas)
        CampoComNome("Marca (opcional)", r.marca, { r.marca = it }, dica = "Ex.: Nestlé, Verde Campo...", limite = 100, fundo = c.bgCanvas)
        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            NomeDoCampo("Código de barras (opcional)")
            Campo(r.codigo, { r.codigo = it.filter(Char::isDigit) }, "Código de barras", dica = "789...", tipo = KeyboardType.Number, limite = 14, raio = 14, fundo = c.bgCanvas) {
                Box(
                    Modifier.toque("Ler código de barras com a câmera") { loja.nav.abrir(Tela.Leitor(r)) }.fundo(c.accentSoft, 11).padding(11.dp),
                ) { app.grandfit.ui.Simbolo(Icones.barcodeDuotone, 19, c.accent) }
            }
        }
    }
    Cartao {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            CampoComNome("Porção", r.medida, { r.medida = it }, Modifier.weight(1f), dica = "1 pote", limite = 60, fundo = c.bgCanvas)
            Column(Modifier.weight(1f), Arrangement.spacedBy(6.dp)) {
                NomeDoCampo("Peso (${r.unidade})")
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    Campo(r.gramas, { r.gramas = it }, "Peso da porção em ${r.unidade}", Modifier.weight(1f), tipo = KeyboardType.Decimal, limite = 7, raio = 14, fundo = c.bgCanvas, lados = 12.dp)
                    Box(
                        Modifier.toque("Unidade: ${r.unidade}. Trocar") { r.unidade = if (r.unidade == "g") "ml" else "g" }.fundo(c.bgWell, 12)
                            .heightIn(min = 48.dp).padding(horizontal = 12.dp),
                        Alignment.Center,
                    ) { Texto(r.unidade, 13.5f, peso = 600) }
                }
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Valor("Calorias (kcal)", r.kcal, c.inkSecondary, Modifier.weight(1f)) { r.kcal = it }
            Valor("Proteína (g)", r.proteina, c.macroProtein, Modifier.weight(1f)) { r.proteina = it }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Valor("Carboidratos (g)", r.carbo, c.macroCarb, Modifier.weight(1f)) { r.carbo = it }
            Valor("Gorduras (g)", r.gordura, c.macroFat, Modifier.weight(1f)) { r.gordura = it }
        }
    }
    Row(Modifier.fillMaxWidth().grupo().padding(horizontal = 16.dp, vertical = 12.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Texto("Compartilhar com a comunidade", 14.5f, peso = 600)
            Texto("Ajuda outras pessoas a encontrarem este rótulo", 12f, cor = c.inkSecondary)
        }
        Chave(r.compartilhar, "Compartilhar alimento com a comunidade") { r.compartilhar = it }
    }
}

@Composable
private fun Valor(nome: String, valor: String, cor: androidx.compose.ui.graphics.Color, modifier: Modifier, aoMudar: (String) -> Unit) =
    CampoComNome(nome, valor, aoMudar, modifier, dica = "0", tipo = KeyboardType.Decimal, limite = 7, peso = 600, cor = cor, fundo = cores.bgCanvas)

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Receita(r: RascunhoAlimento) {
    val loja = LocalLoja.current
    val c = cores
    var busca by remember { mutableStateOf("") }
    Cartao {
        Segmentos(listOf(false to "Receita (porções)", true to "Combo (1 toque)"), r.combo, "Tipo de preparo") { r.combo = it }
        CampoComNome(
            if (r.combo) "Nome do combo" else "Nome da receita", r.nomeDaReceita, { r.nomeDaReceita = it },
            dica = if (r.combo) "Ex.: Café reforçado padrão" else "Ex.: Panqueca de aveia e banana", limite = 120, fundo = c.bgCanvas,
        )
        Desdobrar(!r.combo) {
            CampoComNome("Rendimento (porções)", r.rende, { r.rende = it }, tipo = KeyboardType.Decimal, limite = 4, fundo = c.bgCanvas)
        }
    }
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(12.dp)) {
        NomeDoCampo("Adicionar ingredientes")
        Campo(busca, { busca = it }, "Buscar ingrediente", dica = "Buscar ingrediente (ex.: aveia, banana)...", raio = 14, fundo = c.bgCanvas, acao = ImeAction.Search)
        val sugestoes = remember(busca) { loja.alimentos.ingredientes(busca) }
        if (sugestoes.isEmpty()) Texto("Nenhum alimento com esse nome neste aparelho. Busque por ele na tela Buscar uma vez e volte aqui.", 13f, cor = c.inkSecondary)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            for (a in sugestoes) Pilula(a.name, icone = Icones.plusBold, tamanhoIcone = 11, fundo = c.bgWell, tamanho = 12.5f, altura = 40.dp, rotulo = "Adicionar ${a.name}") {
                r.ingredientes += Ingrediente(a)
                busca = ""
            }
        }
        if (r.ingredientes.isNotEmpty()) {
            Column {
                for (i in r.ingredientes) androidx.compose.runtime.key(i) {
                    Divisa()
                    Entrando {
                        Row(Modifier.padding(vertical = 8.dp), Arrangement.spacedBy(6.dp), Alignment.CenterVertically) {
                            Texto(i.alimento.name, 14f, Modifier.weight(1f), peso = 500)
                            Campo(
                                i.gramas, { i.gramas = it }, "Peso de ${i.alimento.name}", Modifier.width(76.dp), tipo = KeyboardType.Decimal, limite = 6,
                                tamanho = 14f, peso = 600, altura = 44.dp, raio = 10, fundo = c.bgCanvas, alinhar = TextAlign.End, lados = 10.dp,
                            )
                            Texto(i.alimento.baseUnit, 12f, cor = c.inkTertiary)
                            BotaoIcone(Icones.trashDuotone, "Remover ${i.alimento.name}", tamanho = 16, cor = c.signalOver) { r.ingredientes.remove(i) }
                        }
                    }
                }
            }
            val (kcal, p, carbo, g) = r.totais()
            Row(Modifier.fillMaxWidth().fundo(c.accentSoft, 14).padding(horizontal = 14.dp, vertical = 10.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                Texto(if (r.combo) "Total do combo" else "Por porção", 13f, peso = 600, cor = c.accent)
                Texto(
                    "${inteiro(kcal)} kcal · P ${arredondar(p)} g · C ${arredondar(carbo)} g · G ${arredondar(g)} g", 13f, Modifier.weight(1f),
                    peso = 700, cor = c.accent, alinhar = TextAlign.End,
                )
            }
        }
    }
}
