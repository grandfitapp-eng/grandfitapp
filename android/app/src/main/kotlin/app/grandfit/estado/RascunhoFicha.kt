package app.grandfit.estado

import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.grandfit.dados.Exercicio
import app.grandfit.dados.ExercicioDaFicha
import app.grandfit.dados.Ficha
import app.grandfit.dados.novoId

/** Os números ficam como a pessoa digitou até salvar. */
data class LinhaDaFicha(
    val exercicio: Exercicio,
    val series: String,
    val reps: String,
    val repsMax: Int?,
    val descanso: String,
    val bloco: Int?,
    val nota: String,
    val chave: String = novoId(),
)

/** Ficha em edição. Vive junto com a tela: ir à biblioteca e voltar não perde nada. */
@Stable
class RascunhoFicha(val ficha: Ficha?) {
    var nome by mutableStateOf(ficha?.name.orEmpty())
    var descricao by mutableStateOf(ficha?.description.orEmpty())
    var dias by mutableStateOf(ficha?.weekdays?.toSet().orEmpty())
    val linhas = mutableStateListOf<LinhaDaFicha>().apply { ficha?.exercises?.mapTo(this, ::linhaDe) }
    var erro by mutableStateOf<String?>(null)

    private fun linhaDe(e: ExercicioDaFicha) = LinhaDaFicha(
        e.exercise, e.targetSets.toString(), e.targetRepsMin?.toString().orEmpty(), e.targetRepsMax,
        e.restSeconds.toString(), e.supersetGroup, e.pinnedNote.orEmpty(),
    )

    fun incluir(ex: Exercicio, descanso: Int) {
        val alvo = ItemDaFicha(ex)
        linhas += LinhaDaFicha(
            ex, alvo.series.toString(), alvo.repsMin?.toString().orEmpty(), alvo.repsMax, descanso.toString(), null, ex.pinnedNote.orEmpty(),
        )
        erro = null
    }

    fun mover(de: Int, para: Int) {
        if (para in linhas.indices) linhas.add(para, linhas.removeAt(de))
    }

    fun juntaComProxima(i: Int): Boolean = linhas[i].bloco != null && linhas.getOrNull(i + 1)?.bloco == linhas[i].bloco

    fun emBloco(i: Int): Boolean = juntaComProxima(i) || (i > 0 && juntaComProxima(i - 1))

    fun juntar(i: Int) {
        val proxima = linhas.getOrNull(i + 1) ?: return
        val bloco = if (juntaComProxima(i)) null else linhas[i].bloco ?: (i + 1)
        linhas[i] = linhas[i].copy(bloco = bloco)
        linhas[i + 1] = proxima.copy(bloco = bloco)
    }

    /** Falso quando falta alguma coisa; [erro] diz o quê. */
    fun conferir(): Boolean {
        erro = when {
            nome.isBlank() -> "Informe um nome para a ficha."
            linhas.isEmpty() -> "Adicione pelo menos um exercício antes de salvar."
            else -> null
        }
        return erro == null
    }

    fun itens(): List<ItemDaFicha> = linhas.map {
        val min = it.reps.toIntOrNull()?.takeIf { n -> n > 0 }
        ItemDaFicha(
            it.exercicio, (it.series.toIntOrNull() ?: 3).coerceIn(1, 20), min,
            if (min != null && it.repsMax != null) maxOf(min, it.repsMax) else it.repsMax,
            (it.descanso.toIntOrNull() ?: 90).coerceIn(0, 600), it.bloco, it.nota,
        )
    }
}
