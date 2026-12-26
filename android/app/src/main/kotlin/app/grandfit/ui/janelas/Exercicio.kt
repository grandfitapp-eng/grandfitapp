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
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import app.grandfit.dados.DetalheExercicio
import app.grandfit.dados.Exercicio
import app.grandfit.dados.FILTRO_EQUIPAMENTOS
import app.grandfit.dados.FILTRO_MUSCULOS
import app.grandfit.dados.PontoDoExercicio
import app.grandfit.dados.dataDeIso
import app.grandfit.dados.decimal
import app.grandfit.dados.equipamento
import app.grandfit.dados.musculo
import app.grandfit.estado.Escolher
import app.grandfit.estado.Tela
import app.grandfit.ui.Botao
import app.grandfit.ui.Demonstracao
import app.grandfit.ui.Divisa
import app.grandfit.ui.Folha
import app.grandfit.ui.Icone
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.MapaMuscular
import app.grandfit.ui.NomeDoCampo
import app.grandfit.ui.Pilula
import app.grandfit.ui.Seletor
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.contorno
import app.grandfit.ui.cores
import app.grandfit.ui.fecharEsta
import app.grandfit.ui.fundo
import app.grandfit.ui.telas.aoEscolher
import app.grandfit.ui.toque
import app.grandfit.ui.trecho

@Composable
fun DetalheDoExercicio(id: String, rotulo: String?, aoEscolher: ((Exercicio) -> Unit)?) {
    val treino = LocalLoja.current.treino
    val fechar = fecharEsta()
    // Outro exercício pode ter sido aberto por cima; este continua com o que já mostrou.
    var visto by remember { mutableStateOf<DetalheExercicio?>(null) }
    val d = treino.detalhe?.takeIf { it.exercise.id == id }?.also { visto = it } ?: visto ?: return
    val ex = d.exercise
    Folha(
        ex.namePt, "${musculo(ex.muscleGroup)} · ${equipamento(ex.equipment)}",
        rodape = if (aoEscolher == null || rotulo == null) null else {
            {
                Botao(rotulo, icone = Icones.plusBold) {
                    fechar()
                    aoEscolher(ex)
                }
            }
        },
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Demonstracao(ex)
            FavoritoENota(ex)
            Musculos(ex)
            if (ex.instructionsPt.isNotEmpty()) ComoExecutar(ex.instructionsPt)
            if (ex.commonMistakesPt.isNotEmpty()) Erros(ex.commonMistakesPt)
            if (d.history.isNotEmpty()) Historico(ex, d.history.take(4))
            if (d.substitutes.isNotEmpty()) Substitutos(d.substitutes.take(4), rotulo, aoEscolher)
            // Crédito exigido pela licença dos músculos das demonstrações.
            Texto("Músculos desenhados a partir do BodyParts3D, © The Database Center for Life Science, licença CC BY 4.0.", 11.5f, cor = cores.inkTertiary, altura = MEDIA)
        }
    }
}

@Composable
private fun RowScope.Acao(texto: String, icone: Icone, ligada: Boolean, cor: Color, suave: Color, aoTocar: () -> Unit) = Row(
    Modifier.weight(1f).toque(aoTocar = aoTocar).fundo(if (ligada) suave else cores.bgWell, 13).heightIn(min = 44.dp).padding(horizontal = 8.dp),
    Arrangement.spacedBy(6.dp, Alignment.CenterHorizontally), Alignment.CenterVertically,
) {
    Simbolo(icone, 17, if (ligada) cor else cores.inkSecondary)
    Texto(texto, 13.5f, peso = 600, cor = if (ligada) cor else cores.inkSecondary)
}

@Composable
private fun FavoritoENota(ex: Exercicio) {
    val loja = LocalLoja.current
    val c = cores
    var editando by remember { mutableStateOf(false) }
    var nota by remember { mutableStateOf("") }
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Acao(if (ex.isFavorite) "Favorito" else "Favoritar", if (ex.isFavorite) Icones.starFill else Icones.star, ex.isFavorite, c.mealBreakfast, c.mealBreakfastSoft) {
            loja.fazer { loja.treino.favoritar(ex) }
        }
        Acao(if (ex.pinnedNote != null) "Editar nota" else "Nota técnica", Icones.notePencil, ex.pinnedNote != null, c.accent, c.accentSoft) {
            nota = ex.pinnedNote.orEmpty()
            editando = !editando
        }
    }
    if (editando) {
        Column(Modifier.fillMaxWidth().fundo(c.bgWell, 16).padding(12.dp), Arrangement.spacedBy(10.dp)) {
            fun salvar() {
                editando = false
                loja.fazer { loja.treino.anotar(ex, nota) }
            }
            CampoComNome("Nota fixada (altura do banco, pegada, polia)", nota, { nota = it }, dica = "Ex.: Banco no furo 4 · polia altura 10", limite = 240, tamanho = 15f, aoConcluir = ::salvar)
            Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(8.dp, Alignment.End)) {
                Pilula("Cancelar", cor = c.inkSecondary, tamanho = 13f, altura = 40.dp) { editando = false }
                Pilula("Salvar nota", fundo = c.accentFill, cor = c.onAccent, tamanho = 13f, altura = 40.dp, lados = 16.dp, aoTocar = ::salvar)
            }
        }
    } else if (ex.pinnedNote != null) {
        Row(Modifier.fillMaxWidth().fundo(c.accentSoft, 14).padding(horizontal = 14.dp, vertical = 10.dp), Arrangement.spacedBy(8.dp)) {
            Simbolo(Icones.notePencil, 16, c.accent)
            Texto(ex.pinnedNote, 13f, cor = c.accent)
        }
    }
}

@Composable
private fun Musculos(ex: Exercicio) {
    val c = cores
    Row(Modifier.fillMaxWidth().fundo(c.bgSurface, 18).padding(14.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
        Column(Modifier.weight(1f), Arrangement.spacedBy(6.dp)) {
            Titulo("Músculos recrutados", 14.5f)
            Legenda(c.musclePrimary) {
                append("Principal: ")
                withStyle(trecho(c.inkPrimary, 600)) { append(musculo(ex.muscleGroup)) }
            }
            if (ex.secondaryMuscles.isNotEmpty()) Legenda(c.muscleSupport) { append("Apoio: ${ex.secondaryMuscles.joinToString(", ") { musculo(it) }}") }
        }
        MapaMuscular(ex.muscleGroup, ex.primaryMuscles, ex.secondaryMuscles, altura = 94.dp)
    }
}

@Composable
private fun Legenda(cor: Color, texto: androidx.compose.ui.text.AnnotatedString.Builder.() -> Unit) =
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Box(Modifier.padding(top = 4.dp).size(10.dp).fundo(cor, CircleShape))
        Texto(buildAnnotatedString(texto), 12.5f, cor = cores.inkSecondary)
    }

@Composable
private fun ComoExecutar(passos: List<String>) {
    val c = cores
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Titulo("Como executar", 14.5f)
        passos.forEachIndexed { i, passo ->
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Box(Modifier.size(20.dp).fundo(c.accentSoft, CircleShape), Alignment.Center) { Texto("${i + 1}", 11f, peso = 700, cor = c.accent) }
                Texto(passo, 13.5f, Modifier.weight(1f), cor = c.inkSecondary, altura = MEDIA)
            }
        }
    }
}

@Composable
private fun Erros(erros: List<String>) = Column(Modifier.fillMaxWidth().fundo(cores.bgWell, 16).padding(14.dp), Arrangement.spacedBy(6.dp)) {
    Titulo("Erros comuns a evitar", 13.5f)
    for (e in erros) Texto("• $e", 13f, cor = cores.inkSecondary, altura = MEDIA)
}

@Composable
private fun Historico(ex: Exercicio, pontos: List<PontoDoExercicio>) {
    val c = cores
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Titulo("Seu histórico recente", 14.5f, Modifier.weight(1f))
            if (ex.best1rmKg != null) Texto("Melhor 1RM: ${decimal(ex.best1rmKg)} kg", 12f, peso = 600, cor = c.accent)
        }
        Column(Modifier.fillMaxWidth().fundo(c.bgSurface, 16)) {
            pontos.forEachIndexed { i, p ->
                if (i > 0) Divisa()
                Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 10.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Texto(p.sessionTitle, 13f, peso = 500)
                        Texto(dataDeIso(p.date), 11.5f, cor = c.inkSecondary)
                    }
                    Column(horizontalAlignment = Alignment.End) {
                        Texto(p.maxWeightKg?.let { "${decimal(it)} kg" } ?: "${p.bestReps ?: 0} reps", 13f, peso = 600, alinhar = TextAlign.End)
                        if (p.est1rmKg != null) Texto("1RM ${decimal(p.est1rmKg)} kg", 11f, cor = c.inkSecondary, alinhar = TextAlign.End)
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Substitutos(lista: List<Exercicio>, rotulo: String?, aoEscolher: ((Exercicio) -> Unit)?) {
    val treino = LocalLoja.current.treino
    val fechar = fecharEsta()
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Titulo("Substitutos equivalentes", 14f)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            for (s in lista) Pilula(s.namePt, Modifier.contorno(cores.lineHairline, 20), fundo = cores.bgSurface, tamanho = 12.5f, altura = 40.dp) {
                fechar()
                treino.abrirDetalhe(s, rotulo, aoEscolher)
            }
        }
    }
}

private val REGISTROS = listOf(
    "weight_reps" to "Carga (kg) e repetições",
    "bodyweight_reps" to "Peso corporal e repetições",
    "duration" to "Tempo / isometria (segundos)",
    "distance_duration" to "Distância e tempo",
)

@Composable
fun CriarExercicio() {
    val loja = LocalLoja.current
    val fechar = fecharEsta()
    val salvar = lembrarSalvar()
    // Quem estava escolhendo um exercício já fica com o que acabou de criar.
    val modo = (loja.nav.tela as? Tela.Biblioteca)?.modo ?: Escolher.SoVer
    var nome by remember { mutableStateOf("") }
    var grupo by remember { mutableStateOf("chest") }
    var equipamento by remember { mutableStateOf("dumbbell") }
    var registro by remember { mutableStateOf("weight_reps") }
    var dica by remember { mutableStateOf("") }
    Folha("Novo exercício", "Disponível em todas as suas fichas e treinos", rodape = {
        Botao("Salvar exercício", fase = salvar.fase, ligado = nome.isNotBlank()) {
            var novo: Exercicio? = null
            salvar.agora({
                fechar()
                novo?.let { aoEscolher(loja, modo)?.invoke(it) }
            }) {
                novo = loja.treino.criarExercicio(nome, grupo, equipamento, registro, dica)
                true
            }
        }
    }) {
        Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
            CampoComNome("Nome do exercício", nome, { nome = it }, dica = "Ex.: Agachamento sumo com halter", limite = 120)
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Escolha("Grupo muscular", FILTRO_MUSCULOS.drop(1), grupo, Modifier.weight(1f)) { grupo = it }
                Escolha("Equipamento", FILTRO_EQUIPAMENTOS.drop(1), equipamento, Modifier.weight(1f)) { equipamento = it }
            }
            Escolha("Tipo de registro", REGISTROS, registro) { registro = it }
            CampoComNome("Dica de execução (opcional)", dica, { dica = it }, dica = "Ex.: Descer controlado em 3 segundos", limite = 200)
        }
    }
}

@Composable
private fun Escolha(nome: String, opcoes: List<Pair<String, String>>, valor: String, modifier: Modifier = Modifier, aoMudar: (String) -> Unit) =
    Column(modifier, Arrangement.spacedBy(6.dp)) {
        NomeDoCampo(nome)
        Seletor(opcoes, valor, nome, aoMudar = aoMudar)
    }
