package app.grandfit.ui.janelas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableDoubleStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import app.grandfit.dados.Alimento
import app.grandfit.dados.ItemRefeicao
import app.grandfit.dados.arredondar
import app.grandfit.dados.comPorcao
import app.grandfit.dados.decimal
import app.grandfit.dados.inteiro
import app.grandfit.dados.lerNumero
import app.grandfit.dados.medidaEmPortugues
import app.grandfit.dados.numero
import app.grandfit.dados.paraCampo
import app.grandfit.dados.porcao
import app.grandfit.dados.umaCasa
import app.grandfit.estado.Janela
import app.grandfit.ui.Botao
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.CURTA
import app.grandfit.ui.Campo
import app.grandfit.ui.Divisa
import app.grandfit.ui.Folha
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.NomeDoCampo
import app.grandfit.ui.Pilula
import app.grandfit.ui.Texto
import app.grandfit.ui.contorno
import app.grandfit.ui.cores
import app.grandfit.ui.fecharEsta
import app.grandfit.ui.fundo
import app.grandfit.ui.toque
import app.grandfit.ui.trecho
import kotlin.math.max

/** Quanto do alimento. Com [item], muda a porção de algo já registrado. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun Porcao(alimento: Alimento?, item: ItemRefeicao?) {
    val loja = LocalLoja.current
    val c = cores
    val fechar = fecharEsta()
    val salvar = lembrarSalvar()
    val medidas = alimento?.servings.orEmpty()
    var qual by remember { mutableIntStateOf(medidas.indexOfFirst { it.isDefault }.coerceAtLeast(0)) }
    var quantidade by remember { mutableDoubleStateOf(item?.quantity ?: 1.0) }
    var emGramas by remember { mutableStateOf(medidas.isEmpty()) }
    var digitado by remember {
        mutableStateOf(paraCampo(item?.let { arredondar(it.gramsTotal).toDouble() } ?: medidas.getOrNull(qual)?.amountInBase ?: 100.0))
    }
    val medida = medidas.getOrNull(qual)
    val unidade = alimento?.baseUnit ?: "g"
    val gramas = if (emGramas) (lerNumero(digitado) ?: 0.0).coerceIn(1.0, 5000.0) else max(1.0, umaCasa((medida?.amountInBase ?: 100.0) * quantidade))
    val previa = alimento?.porcao("", "", gramas, "", 1.0) ?: item?.comPorcao("", 1.0, gramas) ?: return

    Folha(
        alimento?.name ?: item?.foodName.orEmpty(),
        if (alimento == null) "Ajustar quantidade"
        else listOfNotNull(alimento.brand, if (alimento.isVerified) "Tabela verificada" else "Comunidade / pessoal").joinToString(" · "),
        rodape = {
            Botao(
                if (alimento != null) "Adicionar em ${loja.diario.alvo.name}" else "Salvar porção", fase = salvar.fase,
                feito = if (alimento != null) "Adicionado" else "Salvo",
            ) {
                salvar.agora(fechar) {
                    if (alimento != null) {
                        val nome = medida?.let { medidaEmPortugues(it.label) } ?: unidade
                        val rotulo = if (emGramas) "${numero(gramas)} $unidade" else if (quantidade == 1.0) nome else "${numero(quantidade)}× $nome"
                        loja.diario.adicionar(alimento, gramas = gramas, medida = rotulo, quantidade = if (emGramas) 1.0 else quantidade)
                    } else if (item != null) {
                        val umaUnidade = max(item.gramsTotal / max(item.quantity, 0.1), 1.0)
                        loja.diario.mudarPorcao(item, "${arredondar(gramas)} g", max(0.1, umaCasa(gramas / umaUnidade)), gramas)
                    }
                    true
                }
            }
        },
    ) {
        Column(Modifier.fillMaxWidth().padding(bottom = 16.dp).fundo(c.bgWell, 18).padding(16.dp), Arrangement.spacedBy(12.dp)) {
            Row(Modifier.semantics(true) { liveRegion = LiveRegionMode.Polite }) {
                Texto("Total da porção", 13f, Modifier.weight(1f).alignByBaseline(), peso = 500, cor = c.inkSecondary)
                Texto(
                    buildAnnotatedString {
                        append(inteiro(previa.kcal))
                        withStyle(trecho(c.inkSecondary, 500, 13f)) { append(" kcal") }
                    },
                    26f, Modifier.alignByBaseline(), peso = 700, espaco = -0.03f,
                )
            }
            Divisa()
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Macro("Proteína", previa.proteinG, c.macroProtein)
                Macro("Carbo", previa.carbsG, c.macroCarb)
                Macro("Gordura", previa.fatG, c.macroFat)
            }
        }

        if (medidas.isNotEmpty()) {
            Column(Modifier.padding(bottom = 16.dp), Arrangement.spacedBy(8.dp)) {
                NomeDoCampo("Medidas caseiras")
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    medidas.forEachIndexed { i, m ->
                        MedidaCaseira(medidaEmPortugues(m.label), !emGramas && qual == i) {
                            qual = i
                            emGramas = false
                            digitado = paraCampo(arredondar(m.amountInBase * quantidade).toDouble())
                        }
                    }
                    MedidaCaseira("Em $unidade", emGramas) { emGramas = true }
                }
            }
        }

        Column(Modifier.padding(bottom = 16.dp), Arrangement.spacedBy(8.dp)) {
            if (alimento != null && !emGramas) {
                NomeDoCampo("Quantidade")
                Row(
                    Modifier.fillMaxWidth().fundo(c.bgSurface, 16).contorno(c.lineHairline, 16).padding(8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    BotaoIcone(Icones.minusBold, "Diminuir quantidade", tamanho = 16, cor = c.inkPrimary, fundo = c.bgWell, ligado = quantidade > 0.5) { quantidade = max(0.5, umaCasa(quantidade - 0.5)) }
                    Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                        Texto(numero(quantidade), 24f, Modifier.semantics { liveRegion = LiveRegionMode.Polite }, peso = 700, altura = CURTA)
                        Texto("${arredondar(gramas)} $unidade", 12f, cor = c.inkSecondary)
                    }
                    BotaoIcone(Icones.plusBold, "Aumentar quantidade", tamanho = 16, cor = c.inkPrimary, fundo = c.bgWell, ligado = quantidade < 20) { quantidade = minOf(20.0, umaCasa(quantidade + 0.5)) }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    for (q in listOf(0.5, 1.0, 1.5, 2.0, 3.0)) Atalho(numero(q), quantidade == q, modifier = Modifier.weight(1f)) { quantidade = q }
                }
            } else {
                NomeDoCampo("Quantidade em $unidade")
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    Campo(digitado, { digitado = it }, "Quantidade em $unidade", Modifier.weight(1f), tipo = KeyboardType.Decimal, limite = 6, peso = 600, raio = 14)
                    for (g in listOf(50, 100, 150, 200)) Atalho("$g", lerNumero(digitado) == g.toDouble()) { digitado = "$g" }
                }
            }
        }

        if (alimento != null) {
            Row(Modifier.fillMaxWidth(), Arrangement.End) {
                Pilula("Reportar erro nutricional", icone = Icones.flagDuotone, tamanhoIcone = 14, cor = c.inkSecondary, tamanho = 12.5f, lados = 10.dp) {
                    fechar()
                    loja.nav.abrir(Janela.AvisarErro(alimento))
                }
            }
        }
    }
}

@Composable
private fun RowScope.Macro(nome: String, gramas: Double, cor: Color) = Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
    Texto(nome, 11f, cor = cores.inkSecondary)
    Texto("${decimal(gramas)} g", 14.5f, peso = 700, cor = cor)
}

@Composable
private fun MedidaCaseira(nome: String, marcada: Boolean, aoTocar: () -> Unit) {
    val c = cores
    androidx.compose.foundation.layout.Box(
        Modifier.semantics { stateDescription = if (marcada) "Marcada" else "Não marcada" }.toque(aoTocar = aoTocar)
            .fundo(if (marcada) c.accentFill else c.bgSurface, 20).contorno(if (marcada) Color.Transparent else c.lineHairline, 20)
            .heightIn(min = 44.dp).padding(horizontal = 14.dp, vertical = 6.dp),
        Alignment.Center,
    ) { Texto(nome, 13f, peso = 600, cor = if (marcada) c.onAccent else c.inkPrimary, altura = CURTA) }
}

@Composable
fun AvisarErro(alimento: Alimento) {
    val loja = LocalLoja.current
    val fechar = fecharEsta()
    var motivo by remember { mutableStateOf("") }
    Folha(
        "Reportar erro nutricional", alimento.name,
        rodape = {
            Botao("Enviar reporte", ligado = motivo.isNotBlank()) {
                loja.fazer { loja.alimentos.avisarErro(alimento, motivo.trim()) }
                fechar()
            }
        },
    ) {
        NomeDoCampo("O que está diferente do rótulo?", Modifier.padding(bottom = 8.dp))
        Campo(motivo, { motivo = it }, "O que está diferente do rótulo?", dica = "Ex.: Na embalagem atual são 12 g de proteína por 100 g.", linhas = 3, raio = 14, limite = 500)
    }
}
