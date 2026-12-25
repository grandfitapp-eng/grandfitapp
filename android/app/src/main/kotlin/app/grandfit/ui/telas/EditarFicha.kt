package app.grandfit.ui.telas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import app.grandfit.dados.DIAS
import app.grandfit.dados.Ficha
import app.grandfit.dados.musculo
import app.grandfit.estado.Escolher
import app.grandfit.estado.Loja
import app.grandfit.estado.RascunhoFicha
import app.grandfit.ui.Botao
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.CURTA
import app.grandfit.ui.Campo
import app.grandfit.ui.Erro
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.Miniatura
import app.grandfit.ui.NomeDoCampo
import app.grandfit.ui.Pagina
import app.grandfit.ui.Pilula
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.cores
import app.grandfit.ui.endereco
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.janelas.BotaoCalmo
import app.grandfit.ui.janelas.CampoComNome
import app.grandfit.ui.janelas.lembrarSalvar
import app.grandfit.ui.toque
import app.grandfit.ui.trecho
import coil3.SingletonImageLoader
import coil3.request.ImageRequest
import coil3.request.SuccessResult

/** Guarda as demonstrações da ficha no aparelho. */
private suspend fun baixarFicha(context: android.content.Context, loja: Loja, f: Ficha) {
    val imagens = f.exercises.flatMap { listOfNotNull(it.exercise.mediaUrl, it.exercise.miniatura, it.exercise.posterUrl) }.distinct()
    val carregador = SingletonImageLoader.get(context)
    val certas = imagens.count { carregador.execute(ImageRequest.Builder(context).data(endereco(it)).build()) is SuccessResult }
    loja.avisar(
        if (certas == imagens.size) "Demonstrações guardadas para usar sem internet"
        else "Não deu para baixar tudo. Confira a internet e tente de novo.",
        2800,
    )
}

/** Traço colorido à esquerda dos exercícios feitos em sequência. */
@Composable
fun Modifier.marcaDeBloco(sim: Boolean): Modifier {
    val cor = cores.accent
    return if (!sim) this else drawWithContent {
        drawContent()
        drawRect(cor, size = Size(3.5.dp.toPx(), size.height))
    }
}

@Composable
fun EditarFicha(r: RascunhoFicha) {
    val loja = LocalLoja.current
    val c = cores
    val salvar = lembrarSalvar()
    fun incluir() = loja.treino.abrirBiblioteca(Escolher.ParaFicha { r.incluir(it, loja.treino.preferencias.defaultRestSec) })
    Pagina(embaixo = 24.dp) {
        Row(Modifier.padding(top = 4.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
            Texto("Cancelar", 15f, Modifier.toque { loja.nav.voltar() }.heightIn(min = 44.dp).padding(end = 8.dp, top = 11.dp), peso = 600, cor = c.inkSecondary)
            Titulo(if (r.ficha != null) "Editar ficha" else "Nova ficha", 18f, Modifier.weight(1f), peso = 700, altura = CURTA, espaco = -0.02f, alinhar = TextAlign.Center)
            if (r.ficha != null) {
                BotaoIcone(Icones.trashDuotone, "Excluir ficha", tamanho = 19, cor = c.signalOver) {
                    loja.nav.voltar()
                    loja.fazer { loja.treino.apagarFicha(r.ficha) }
                }
            } else {
                Box(Modifier.width(44.dp))
            }
        }
        Dados(r)
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(Modifier.padding(horizontal = 4.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                Titulo("Exercícios (${r.linhas.size})", 15.5f, Modifier.weight(1f))
                Pilula("Adicionar exercício", icone = Icones.plusBold, tamanhoIcone = 12, fundo = c.accentSoft, cor = c.accent, tamanho = 13f, altura = 40.dp, aoTocar = ::incluir)
            }
            if (r.linhas.isEmpty()) SemExercicios(::incluir)
            else r.linhas.forEachIndexed { i, l -> key(l.chave) { Linha(r, i) } }
        }
        if (r.ficha != null) Extras(r.ficha)
        Erro(r.erro, Modifier.padding(horizontal = 4.dp))
        Botao("Salvar ficha", fase = salvar.fase) {
            if (r.conferir()) salvar.agora({ loja.nav.fecharTelas() }) {
                loja.treino.salvarFicha(r.ficha?.id, r.nome, r.descricao, r.dias.toList(), r.itens())
                true
            }
        }
    }
}

@Composable
private fun Dados(r: RascunhoFicha) {
    val c = cores
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(14.dp)) {
        CampoComNome("Nome da ficha", r.nome, { r.nome = it }, dica = "Ex.: Treino A · Peito e Tríceps", limite = 100, tamanho = 15.5f, peso = 500, fundo = c.bgWell)
        CampoComNome("Observação (opcional)", r.descricao, { r.descricao = it }, dica = "Ex.: Foco em progressão de carga", limite = 240, tamanho = 14.5f, fundo = c.bgWell)
        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            NomeDoCampo("Dias da semana (sugere como treino do dia)")
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                DIAS.forEachIndexed { i, nome ->
                    val ativo = i in r.dias
                    Box(
                        Modifier.weight(1f).semantics { stateDescription = if (ativo) "Marcado" else "Não marcado" }
                            .toque(papel = Role.Checkbox) { r.dias = if (ativo) r.dias - i else r.dias + i }
                            .fundo(if (ativo) c.accentFill else c.bgWell, 11).heightIn(min = 44.dp),
                        Alignment.Center,
                    ) { Texto(nome, 12f, peso = 600, cor = if (ativo) c.onAccent else c.inkSecondary) }
                }
            }
        }
    }
}

@Composable
private fun SemExercicios(aoIncluir: () -> Unit) = Column(
    Modifier.fillMaxWidth().grupo().padding(20.dp), Arrangement.spacedBy(10.dp), Alignment.CenterHorizontally,
) {
    Texto("Nenhum exercício nesta ficha ainda", 14.5f, peso = 600, alinhar = TextAlign.Center)
    Texto("Escolha movimentos da biblioteca com demonstração animada para montar sua rotina.", 13f, cor = cores.inkSecondary, alinhar = TextAlign.Center)
    Pilula("Escolher exercícios", icone = Icones.plusBold, tamanhoIcone = 13, fundo = cores.accentSoft, cor = cores.accent, lados = 16.dp, aoTocar = aoIncluir)
}

@Composable
private fun Linha(r: RascunhoFicha, i: Int) {
    val c = cores
    val l = r.linhas[i]
    val ex = l.exercicio
    val emBloco = r.emBloco(i)
    Column(Modifier.fillMaxWidth().grupo().marcaDeBloco(emBloco).padding(14.dp), Arrangement.spacedBy(12.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
            Miniatura(ex)
            Column(Modifier.weight(1f)) {
                Texto(ex.namePt, 14.5f, peso = 600, altura = MEDIA)
                Texto(
                    buildAnnotatedString {
                        append(musculo(ex.muscleGroup))
                        if (emBloco) {
                            append(" · ")
                            withStyle(trecho(c.accent, 700)) { append("Supersérie") }
                        }
                    },
                    12f, cor = c.inkSecondary,
                )
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            CampoPequeno("Séries", l.series, "Séries de ${ex.namePt}") { r.linhas[i] = l.copy(series = it) }
            CampoPequeno(if (ex.porTempo) "Tempo (s)" else "Reps alvo", l.reps, (if (ex.porTempo) "Segundos de " else "Repetições de ") + ex.namePt) { r.linhas[i] = l.copy(reps = it) }
            CampoPequeno("Descanso (s)", l.descanso, "Segundos de descanso de ${ex.namePt}") { r.linhas[i] = l.copy(descanso = it) }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Campo(l.nota, { r.linhas[i] = l.copy(nota = it) }, "Nota técnica de ${ex.namePt}", Modifier.weight(1f), "Nota técnica (ex.: banco furo 4)", limite = 240, tamanho = 13f, altura = 40.dp, raio = 10, fundo = c.bgWell)
            if (i < r.linhas.lastIndex) {
                val junta = r.juntaComProxima(i)
                Pilula(
                    "Bi-set", Modifier.semantics { stateDescription = if (junta) "Marcado" else "Não marcado" }, Icones.linkSimpleDuotone, 14,
                    if (junta) c.accentSoft else c.bgWell, if (junta) c.accent else c.inkSecondary, 12f, 40.dp, 10.dp,
                ) { r.juntar(i) }
            }
        }
        Row(Modifier.fillMaxWidth(), Arrangement.End) {
            Mover(Icones.caretUpBold, "Mover ${ex.namePt} para cima", i > 0) { r.mover(i, i - 1) }
            Mover(Icones.caretDownBold, "Mover ${ex.namePt} para baixo", i < r.linhas.lastIndex) { r.mover(i, i + 1) }
            BotaoIcone(Icones.trashDuotone, "Remover ${ex.namePt}", tamanho = 16, cor = c.signalOver) { r.linhas.removeAt(i) }
        }
    }
}

@Composable
private fun Mover(icone: app.grandfit.ui.Icone, rotulo: String, pode: Boolean, aoTocar: () -> Unit) =
    BotaoIcone(icone, rotulo, Modifier.alpha(if (pode) 1f else 0.4f), tamanho = 14, ligado = pode, aoTocar = aoTocar)

@Composable
private fun RowScope.CampoPequeno(nome: String, valor: String, rotulo: String, aoMudar: (String) -> Unit) = Column(Modifier.weight(1f), Arrangement.spacedBy(4.dp)) {
    Texto(nome, 11f, peso = 500, cor = cores.inkSecondary)
    Campo(valor, { aoMudar(it.filter(Char::isDigit)) }, rotulo, tipo = KeyboardType.Number, limite = 3, tamanho = 14.5f, peso = 600, altura = 44.dp, raio = 11, fundo = cores.bgWell, alinhar = TextAlign.Center)
}

@Composable
private fun Extras(f: Ficha) {
    val loja = LocalLoja.current
    val context = LocalContext.current
    val c = cores
    var baixando by remember { mutableStateOf(false) }
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        BotaoCalmo(if (baixando) "Baixando..." else "Baixar offline", Modifier.weight(1f), Icones.downloadSimpleDuotone, c.bgSurface, tamanho = 13f, borda = c.lineHairline, ligado = !baixando) {
            baixando = true
            loja.fazer {
                baixarFicha(context.applicationContext, loja, f)
                baixando = false
            }
        }
        BotaoCalmo("Duplicar ficha", Modifier.weight(1f), Icones.copyDuotone, c.bgSurface, tamanho = 13f, borda = c.lineHairline) {
            loja.nav.voltar()
            loja.fazer { loja.treino.duplicarFicha(f) }
        }
    }
}
