package app.grandfit.estado

import androidx.compose.runtime.Stable
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.grandfit.dados.Exercicio
import app.grandfit.dados.ExercicioDaFicha
import app.grandfit.dados.Ficha
import app.grandfit.dados.corpo
import app.grandfit.gerador.Apoio
import app.grandfit.gerador.Contexto
import app.grandfit.gerador.Equipamento
import app.grandfit.gerador.Escolhas
import app.grandfit.gerador.Foco
import app.grandfit.gerador.ItemCatalogo
import app.grandfit.gerador.Nivel
import app.grandfit.gerador.Parte
import app.grandfit.gerador.Planejado
import app.grandfit.gerador.Plano
import app.grandfit.gerador.TEMPOS
import app.grandfit.gerador.alternativas
import app.grandfit.gerador.gerar
import app.grandfit.gerador.lerHistorico
import app.grandfit.gerador.paradasNaSemana
import app.grandfit.gerador.tituloDoPlano
import app.grandfit.gerador.trocar
import kotlinx.serialization.Serializable
import java.time.LocalDate
import kotlin.random.Random

@Serializable
data class EscolhasGuardadas(val partes: List<String> = emptyList(), val equipamentos: List<String> = emptyList())

enum class Problema { Partes, Equipamento, Nivel }

enum class Preparo { Carregando, Pronto, SemInternet, SemConta, Falhou }

/** As escolhas e o treino gerado. Vive junto com a tela, para as janelas usarem o mesmo treino. */
@Stable
class EstadoGerador(private val loja: Loja) {
    private val treino = loja.treino
    private val iniciais = treino.preferencias

    /** Na ordem em que a pessoa tocou. */
    var partes by mutableStateOf(emptyList<Parte>())
        private set
    private var ultimaParte: Parte? = null
    var equipamentos by mutableStateOf(Equipamento.entries.filter { it.id in iniciais.availableEquipment }.toSet())
        private set
    var apoios by mutableStateOf(Apoio.entries.filter { it.id in iniciais.availableAccessories }.toSet())
        private set

    // O que a pessoa não mudou aqui segue as respostas da conta, que podem chegar com a tela já aberta.
    private var nivelEscolhido by mutableStateOf<Nivel?>(null)
    private var focoEscolhido by mutableStateOf<Foco?>(null)
    private var minutosEscolhidos by mutableStateOf<Int?>(null)
    val nivel: Nivel? get() = nivelEscolhido ?: Nivel.entries.firstOrNull { it.id == treino.preferencias.trainingLevel }
    val foco: Foco get() = focoEscolhido ?: Foco.entries.firstOrNull { it.id == treino.preferencias.trainingGoal } ?: Foco.Saude
    val minutos: Int get() = minutosEscolhidos ?: treino.preferencias.trainingMinutes?.takeIf { it in TEMPOS } ?: 45

    /** A experiência é perguntada antes do primeiro treino: o bloco só nasce fechado depois da resposta. */
    var ajustesAbertos by mutableStateOf(iniciais.trainingLevel == null)
    var problema by mutableStateOf<Problema?>(null)
        private set
    var preparo by mutableStateOf(if (treino.catalogo != null) Preparo.Pronto else Preparo.Carregando)
        private set
    var plano by mutableStateOf<Plano?>(null)
        private set
    var primeiraVez by mutableStateOf(false)
        private set
    private var sorteio = 0
    private var aberto = false

    private val catalogo: List<ItemCatalogo> get() = treino.catalogo?.items.orEmpty()
    private val porSlug by derivedStateOf { catalogo.associateBy { it.slug } }
    private val historico by derivedStateOf { lerHistorico(treino.treinos, LocalDate.now()) }
    val paradas: List<Parte> by derivedStateOf { paradasNaSemana(historico) - partes.toSet() }
    val emFoco: Parte? get() = ultimaParte?.takeIf { it in partes } ?: partes.lastOrNull()
    val temCatalogo: Boolean get() = treino.catalogo != null

    /** Só pergunta por um apoio quando existe exercício que depende dele com o que está marcado. */
    val apoiosUteis: List<Apoio> by derivedStateOf {
        val ids = equipamentos.mapTo(HashSet()) { it.id }
        val musculos = partes.mapTo(HashSet()) { it.id }
        val usados = catalogo.filter { it.equipment in ids && (musculos.isEmpty() || it.muscleGroup in musculos) }.flatMapTo(HashSet()) { it.requirements }
        val uteis = Apoio.entries.filter { it.id in usados }
        if (Apoio.Academia in apoios && uteis.isNotEmpty()) listOf(Apoio.Academia) else uteis
    }

    val escolhas: Escolhas get() = Escolhas(partes.toSet(), equipamentos, apoios, nivel ?: Nivel.Iniciante, foco, minutos)

    private val menorDeIdade: Boolean get() = loja.perfil.age < 18

    private fun contexto(mostrados: Set<String> = emptySet()) =
        Contexto(historico.ultimaVez, historico.ultimoTreino, treino.favoritos, mostrados, menorDeIdade)

    suspend fun abrir() {
        if (!aberto) {
            aberto = true
            val antes = loja.arquivos.ler<EscolhasGuardadas>(GUARDADAS)
            if (antes == null) {
                primeiraVez = true
            } else {
                partes = Parte.entries.filter { it.id in antes.partes }
                if (antes.equipamentos.isNotEmpty()) equipamentos = Equipamento.entries.filter { it.id in antes.equipamentos }.toSet()
            }
        }
        if (preparo != Preparo.Pronto) preparar()
    }

    suspend fun preparar() {
        if (!temCatalogo) preparo = Preparo.Carregando
        preparo = when {
            treino.baixarCatalogo() -> Preparo.Pronto
            !loja.internet.ligada -> Preparo.SemInternet
            !loja.temConta -> Preparo.SemConta
            else -> Preparo.Falhou
        }
    }

    fun marcar(p: Parte) {
        if (p in partes) {
            partes = partes - p
        } else {
            partes = partes + p
            ultimaParte = p
        }
        if (problema == Problema.Partes) problema = null
    }

    fun atalho(novas: List<Parte>) {
        partes = if (partes.toSet() == novas.toSet()) emptyList() else novas
        if (problema == Problema.Partes) problema = null
    }

    fun incluirParadas() {
        partes = partes + paradas
        ultimaParte = partes.lastOrNull()
        if (problema == Problema.Partes) problema = null
    }

    fun marcar(e: Equipamento) {
        equipamentos = if (e in equipamentos) equipamentos - e else equipamentos + e
        // Máquina e polia só existem em academia: já marca a estrutura, à vista e fácil de desmarcar.
        if (e in equipamentos && (e == Equipamento.Maquinas || e == Equipamento.Polia) && apoios.isEmpty()) apoios = setOf(Apoio.Academia)
        if (problema == Problema.Equipamento) problema = null
    }

    fun marcar(a: Apoio) {
        apoios = if (a in apoios) apoios - a else apoios + a
    }

    fun mudarNivel(n: Nivel) {
        nivelEscolhido = n
        if (problema == Problema.Nivel) problema = null
    }

    fun mudarFoco(f: Foco) {
        focoEscolhido = f
    }

    fun mudarMinutos(m: Int) {
        minutosEscolhidos = m
    }

    private fun montar(mostrados: Set<String> = emptySet()) = gerar(catalogo, escolhas, contexto(mostrados), sorteio)

    /** Falso quando falta responder alguma coisa; [problema] diz o quê. */
    fun gerarTreino(): Boolean {
        problema = when {
            partes.isEmpty() -> Problema.Partes
            equipamentos.isEmpty() -> Problema.Equipamento
            nivel == null -> Problema.Nivel
            else -> null
        }
        if (problema == Problema.Nivel) ajustesAbertos = true
        if (problema != null || !temCatalogo) return false
        // Sorteio novo a cada pedido: quem volta amanhã com as mesmas escolhas recebe outro treino.
        sorteio = Random.nextInt(1_000_000)
        plano = montar()
        ajustesAbertos = false
        loja.fazer { guardar() }
        return true
    }

    private suspend fun guardar() {
        loja.arquivos.guardar(GUARDADAS, EscolhasGuardadas(partes.map { it.id }, equipamentos.map { it.id }))
        val antes = treino.preferencias
        val novas = antes.copy(
            trainingLevel = nivel?.id, trainingGoal = foco.id, trainingMinutes = minutos,
            availableAccessories = Apoio.entries.filter { it in apoios }.map { it.id },
        )
        if (novas.copy(availableAccessories = emptyList()) == antes.copy(availableAccessories = emptyList()) &&
            novas.availableAccessories.toSet() == antes.availableAccessories.toSet()
        ) return
        treino.mudarPreferencias(
            novas,
            corpo(
                "trainingLevel" to novas.trainingLevel, "trainingGoal" to novas.trainingGoal,
                "trainingMinutes" to novas.trainingMinutes, "availableAccessories" to novas.availableAccessories,
            ),
        )
    }

    fun voltarAsEscolhas() {
        plano = null
    }

    fun gerarOutro() {
        val antes = plano ?: return
        sorteio += 1
        plano = montar(antes.itens.mapTo(HashSet()) { it.slug })
        loja.avisar("Treino trocado", 5000, "Desfazer") { plano = antes }
    }

    fun incluirEquipamento(e: Equipamento) {
        equipamentos = equipamentos + e
        plano = montar()
    }

    fun opcoesPara(slug: String): List<ItemCatalogo> = plano?.let { alternativas(catalogo, escolhas, it, slug, contexto()) }.orEmpty()

    fun trocarPor(slug: String, novo: ItemCatalogo) {
        val antes = plano ?: return
        plano = trocar(catalogo, escolhas, antes, slug, novo, menorDeIdade)
        loja.avisar("Exercício trocado", 5000, "Desfazer") { plano = antes }
    }

    fun exercicio(slug: String): Exercicio? =
        porSlug[slug]?.let { it.paraTreino(treino.exercicio(it.id), historico.ultimasSeries[it.id].orEmpty()) }

    /** As partes que entraram no treino, na ordem em que a pessoa escolheu. */
    fun treinadas(p: Plano): List<Parte> {
        val tem = p.itens.mapTo(HashSet()) { it.parte }
        return partes.filter { it in tem }
    }

    fun titulo(p: Plano): String = tituloDoPlano(partes, treinadas(p), p.corpoInteiro)

    private fun fichaDe(p: Plano) = Ficha(
        "generated", titulo(p),
        exercises = p.itens.mapNotNull { i -> exercicio(i.slug)?.let { i to it } }.mapIndexed { n, (i, ex) -> daFicha(n, i, ex) },
    )

    private fun daFicha(n: Int, i: Planejado, ex: Exercicio) =
        ExercicioDaFicha(i.slug, ex.id, n, i.dose.series, i.dose.repsMin, i.dose.repsMax, i.dose.descanso, null, null, ex)

    suspend fun comecar() {
        plano?.let { treino.comecarFicha(fichaDe(it), null) }
    }

    suspend fun salvar(nome: String) {
        plano?.let { treino.salvarFicha(null, nome, null, emptyList(), fichaDe(it).exercises.map(treino::itemDe)) }
    }

    private companion object {
        const val GUARDADAS = "gerador_escolhas.json"
    }
}
