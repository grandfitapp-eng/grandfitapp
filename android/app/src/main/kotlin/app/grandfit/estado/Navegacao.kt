package app.grandfit.estado

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.grandfit.dados.Alimento
import app.grandfit.dados.Exercicio
import app.grandfit.dados.FotoAlbum
import app.grandfit.dados.ItemRefeicao
import app.grandfit.dados.Publicacao
import app.grandfit.dados.Treino

enum class Aba { Diario, Treino, Progresso, Comunidade, Perfil }

enum class Entrar { CriarConta, Senha, Codigo, Esqueci, ConfirmarEmail }

/** O que fazer com o exercício escolhido na biblioteca. */
sealed interface Escolher {
    data object SoVer : Escolher
    data class ParaFicha(val aoEscolher: (Exercicio) -> Unit) : Escolher
    data object ParaTreino : Escolher
    data class Trocar(val posicao: Int, val musculo: String) : Escolher
}

/** Telas inteiras, sem a barra de abas. */
sealed interface Tela {
    data object Configuracao : Tela
    data class Busca(val refeicaoId: String) : Tela
    class Criar(val rascunho: RascunhoAlimento = RascunhoAlimento()) : Tela

    /** [rascunho]: o cadastro que pediu a leitura, para voltar a ele sem perder o que foi escrito. */
    class Leitor(val rascunho: RascunhoAlimento? = null) : Tela
    data class Biblioteca(val modo: Escolher = Escolher.SoVer) : Tela
    class EditarFicha(val rascunho: RascunhoFicha) : Tela
    data object AoVivo : Tela
    data object Historico : Tela
    class Gerador(val estado: EstadoGerador) : Tela
}

/** Janelas que abrem por cima, uma sobre a outra. */
sealed interface Janela {
    data class Refeicao(val id: String) : Janela
    data class RenomearRefeicao(val id: String) : Janela
    data object NovaRefeicao : Janela
    data object OrganizarRefeicoes : Janela
    data class Porcao(val alimento: Alimento) : Janela
    data class EditarPorcao(val item: ItemRefeicao) : Janela
    data class AvisarErro(val alimento: Alimento) : Janela
    data object Agua : Janela
    data object Atividade : Janela
    data object Peso : Janela
    data object Metas : Janela
    data object MeusDados : Janela
    data object Lembretes : Janela
    data object Conquistas : Janela
    data class Conta(val vista: Entrar) : Janela
    data object Seguranca : Janela
    data object Privacidade : Janela
    data object Simulacao : Janela
    data object PreferenciasTreino : Janela
    data class DetalheExercicio(val id: String, val rotulo: String? = null, val aoEscolher: ((Exercicio) -> Unit)? = null) : Janela
    data object CriarExercicio : Janela
    data class Anilhas(val pesoKg: Double) : Janela
    data class TrocarGerado(val estado: EstadoGerador, val slug: String) : Janela
    data class SalvarGerado(val estado: EstadoGerador, val nome: String) : Janela
    data class DetalheTreino(val treino: Treino) : Janela
    data object ResumoTreino : Janela
    data class Comentarios(val publicacao: Publicacao) : Janela
    data class Publicar(val quemVe: String = "followers") : Janela
    data class OpcoesDaPublicacao(val publicacao: Publicacao) : Janela
    data class Foto(val foto: FotoAlbum) : Janela
    data object Pessoas : Janela
}

class Navegacao {
    var aba by mutableStateOf(Aba.Diario)
        private set
    val telas = mutableStateListOf<Tela>()
    val janelas = mutableStateListOf<Janela>()
    val tela: Tela? get() = telas.lastOrNull()

    fun irPara(nova: Aba) {
        telas.clear()
        janelas.clear()
        aba = nova
    }

    /** Quem entra pelo Perfil começa pelo Diário, que acabou de aparecer. A janela da conta continua aberta. */
    fun aoEntrarNaConta() {
        if (aba != Aba.Treino) aba = Aba.Diario
    }

    fun abrir(tela: Tela) {
        janelas.clear()
        telas += tela
    }

    /** Troca a tela de cima por outra. */
    fun trocar(tela: Tela) {
        janelas.clear()
        telas.removeLastOrNull()
        telas += tela
    }

    fun abrir(janela: Janela) {
        if (janelas.lastOrNull() != janela) janelas += janela
    }

    fun fecharJanela() {
        janelas.removeLastOrNull()
    }

    fun fechar(janela: Janela) {
        janelas.remove(janela)
    }

    fun fecharJanelas() = janelas.clear()

    fun voltar() {
        if (janelas.isNotEmpty()) fecharJanela() else telas.removeLastOrNull()
    }

    /** Fecha tudo e mostra a aba. */
    fun fecharTelas() {
        janelas.clear()
        telas.clear()
    }
}
