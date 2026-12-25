package app.grandfit.estado

import android.app.Application
import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.core.content.edit
import app.grandfit.dados.Lembrete
import app.grandfit.dados.RecusaApi
import app.grandfit.dados.SemConexao
import app.grandfit.dados.corpo
import app.grandfit.dados.novoId
import app.grandfit.sistema.Avisos

/** Lembretes de refeição. A lista é da conta; quem toca é o próprio celular. */
class LembretesLoja(private val loja: Loja, private val app: Application) {
    var lista by mutableStateOf(SUGESTOES)
        private set

    /** A pessoa quer receber neste aparelho. */
    var ligados by mutableStateOf(ligados(app) && Avisos.permitidos(app))
        private set

    suspend fun abrir() {
        loja.arquivos.ler<List<Lembrete>>(LEMBRETES)?.let { lista = it }
        if (ligados) Avisos.marcarLembretes(app, lista)
    }

    fun zerar() {
        lista = SUGESTOES
    }

    private suspend fun guardar(nova: List<Lembrete>) {
        lista = nova.sortedBy { it.timeHhmm }
        loja.arquivos.guardarLogo(LEMBRETES, lista)
        if (ligados) Avisos.marcarLembretes(app, lista)
    }

    suspend fun ligar() {
        ligados = true
        app.getSharedPreferences(APARELHO, Context.MODE_PRIVATE).edit { putBoolean(LIGADOS, true) }
        guardar(lista)
        loja.avisar("Notificações ativadas neste aparelho", 2800)
    }

    fun desligar() {
        ligados = false
        app.getSharedPreferences(APARELHO, Context.MODE_PRIVATE).edit { putBoolean(LIGADOS, false) }
        Avisos.marcarLembretes(app, emptyList())
    }

    /** A pessoa pode ter mudado a permissão nos ajustes do celular. */
    fun conferirPermissao() {
        ligados = ligados(app) && Avisos.permitidos(app)
    }

    suspend fun buscar() {
        for (l in lista.filter { it.id.startsWith("local-") }) enviarNovo(l)
        val daConta = loja.api.ler<List<Lembrete>>("/reminders")
        // Sem nada no servidor, mantém as sugestões iniciais, que ainda não foram enviadas.
        guardar(daConta.ifEmpty { lista.filter { it.soDoAparelho } })
    }

    private suspend fun enviarNovo(l: Lembrete): Lembrete {
        val salvo = loja.api.enviar<Lembrete>(
            "POST", "/reminders",
            corpo("mealName" to l.mealName, "timeHhmm" to l.timeHhmm, "daysMask" to l.daysMask, "enabled" to l.enabled),
        )
        guardar(lista.map { if (it.id == l.id) salvo else it })
        return salvo
    }

    suspend fun adicionar(refeicao: String, hora: String, dias: String) {
        val novo = Lembrete("local-rem-${novoId()}", refeicao.trim(), hora, dias, true)
        guardar(lista + novo)
        loja.avisar("Lembrete \"${novo.mealName}\" salvo", 2400)
        if (loja.conta == null || !loja.internet.ligada) return
        try {
            enviarNovo(novo)
        } catch (_: SemConexao) {
        } catch (_: RecusaApi) {
        }
    }

    suspend fun alternar(l: Lembrete) {
        guardar(lista.map { if (it.id == l.id) it.copy(enabled = !l.enabled) else it })
        if (!l.soDoAparelho) loja.registrar("reminder.update", corpo("id" to l.id, "enabled" to !l.enabled))
    }

    suspend fun remover(l: Lembrete) {
        guardar(lista.filterNot { it.id == l.id })
        if (!l.soDoAparelho) loja.registrar("reminder.delete", corpo("id" to l.id))
        loja.avisar("Lembrete removido", 2200)
    }

    companion object {
        const val LEMBRETES = "lembretes.json"
        private const val APARELHO = "aparelho"
        private const val LIGADOS = "lembretes_ligados"
        private val SUGESTOES = listOf(
            Lembrete("rem-lunch", "Almoço", "12:30", "weekdays", true),
            Lembrete("rem-snack", "Lanches", "16:00", "all", false),
            Lembrete("rem-dinner", "Jantar", "20:00", "all", true),
        )

        fun ligados(context: Context): Boolean =
            context.getSharedPreferences(APARELHO, Context.MODE_PRIVATE).getBoolean(LIGADOS, false)
    }
}
