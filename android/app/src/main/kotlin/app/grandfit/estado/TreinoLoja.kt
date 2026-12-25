package app.grandfit.estado

import android.app.Application
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.grandfit.dados.DetalheExercicio
import app.grandfit.dados.Exercicio
import app.grandfit.dados.ExercicioAcompanhado
import app.grandfit.dados.ExercicioAoVivo
import app.grandfit.dados.ExercicioDaFicha
import app.grandfit.dados.ExercicioDoTreino
import app.grandfit.dados.ExercicioFeito
import app.grandfit.dados.Ficha
import app.grandfit.dados.Modelo
import app.grandfit.dados.PaginaExercicios
import app.grandfit.dados.PontoDeForca
import app.grandfit.dados.PontoDoExercicio
import app.grandfit.dados.PreferenciasTreino
import app.grandfit.dados.Recorde
import app.grandfit.dados.RecordeRecente
import app.grandfit.dados.RecusaApi
import app.grandfit.dados.ResumoForca
import app.grandfit.dados.SemConexao
import app.grandfit.dados.Serie
import app.grandfit.dados.SerieAnterior
import app.grandfit.dados.SerieFeita
import app.grandfit.dados.Treino
import app.grandfit.dados.TreinoAoVivo
import app.grandfit.dados.TreinoConcluido
import app.grandfit.dados.VolumeMuscular
import app.grandfit.dados.arredondar
import app.grandfit.dados.corpo
import app.grandfit.dados.dataCurta
import app.grandfit.dados.decimal
import app.grandfit.dados.inteiro
import app.grandfit.dados.json
import app.grandfit.dados.novoId
import app.grandfit.dados.numero
import app.grandfit.dados.quantos
import app.grandfit.dados.semAcento
import app.grandfit.dados.series
import app.grandfit.dados.umaCasa
import app.grandfit.dados.umaRepeticao
import app.grandfit.gerador.Catalogo
import app.grandfit.sistema.Avisos
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.JsonObject
import java.net.URLEncoder
import java.time.DayOfWeek
import java.time.Instant
import java.time.LocalDate
import kotlin.math.max

/** Filtros da biblioteca de exercícios. */
data class FiltroExercicios(
    val texto: String = "",
    val musculo: String = "all",
    val equipamento: String = "all",
    val soFavoritos: Boolean = false,
    val meusEquipamentos: Boolean = false,
) {
    val vazio: Boolean get() = this == FiltroExercicios()
}

data class ItemDaFicha(
    val exercicio: Exercicio,
    val series: Int = 3,
    val repsMin: Int? = if (exercicio.porTempo) 30 else 8,
    val repsMax: Int? = if (exercicio.porTempo) 60 else 12,
    val descanso: Int = 90,
    val bloco: Int? = null,
    val nota: String? = null,
)

/** Exercícios, fichas, treino ao vivo, histórico e força. */
class TreinoLoja(private val loja: Loja, private val app: Application) {
    private var exercicios by mutableStateOf(emptyMap<String, Exercicio>())
    var filtro by mutableStateOf(FiltroExercicios())
        private set
    var achados by mutableStateOf(emptyList<Exercicio>())
        private set
    var total by mutableStateOf(0)
        private set
    var buscando by mutableStateOf(false)
        private set
    var detalhe by mutableStateOf<DetalheExercicio?>(null)
        private set

    var modelos by mutableStateOf(emptyList<Modelo>())
        private set
    var fichas by mutableStateOf(emptyList<Ficha>())
        private set
    var treinos by mutableStateOf(emptyList<Treino>())
        private set
    var preferencias by mutableStateOf(PreferenciasTreino())
        private set

    var aoVivo by mutableStateOf<TreinoAoVivo?>(null)
        private set

    /** Quando o descanso termina, em milissegundos. Zero: sem descanso. */
    var descansoAte by mutableLongStateOf(0L)
        private set
    var descansoTotal by mutableStateOf(0)
        private set
    var finalizando by mutableStateOf(false)
        private set
    var concluido by mutableStateOf<TreinoConcluido?>(null)
        private set
    var podeVirarFicha by mutableStateOf(false)
        private set

    var forca by mutableStateOf<ResumoForca?>(null)
        private set

    /** Catálogo completo do gerador, guardado no aparelho. */
    var catalogo by mutableStateOf<Catalogo?>(null)
        private set

    private var espera: Job? = null
    private var descanso: Job? = null

    val fichaDeHoje: Ficha?
        get() {
            val hoje = LocalDate.now().dayOfWeek.let { if (it == DayOfWeek.SUNDAY) 0 else it.value }
            return fichas.firstOrNull { hoje in it.weekdays } ?: fichas.firstOrNull()
        }

    /** Dados que vêm dentro do app. */
    suspend inline fun <reified T> semente(nome: String): T = abrirSemente(nome) { json.decodeFromString<T>(it) }

    @PublishedApi
    internal suspend fun <T> abrirSemente(nome: String, como: (String) -> T): T = withContext(Dispatchers.IO) {
        como(app.assets.open(nome).bufferedReader().use { it.readText() })
    }

    suspend fun abrir() {
        aoVivo = loja.arquivos.ler<TreinoAoVivo>(AO_VIVO)
        modelos = semente("modelos.json")
        val iniciais = semente<List<Exercicio>>("exercicios.json")
        val guardados = loja.arquivos.ler<List<Exercicio>>(EXERCICIOS)
        exercicios = (guardados ?: iniciais).associateBy { it.id }
        fichas = loja.arquivos.lerTodos<Ficha>(FICHAS).sortedBy { it.position }
        treinos = loja.arquivos.lerTodos<Treino>(TREINOS).sortedByDescending { it.startedAt }
        loja.arquivos.ler<PreferenciasTreino>(PREFERENCIAS)?.let { preferencias = it }
        filtrarAqui()
        catalogo = loja.arquivos.ler<Catalogo>(CATALOGO)
    }

    suspend fun zerar() {
        filtro = FiltroExercicios()
        detalhe = null
        forca = null
        concluido = null
        preferencias = PreferenciasTreino()
        pararDescanso()
        abrir()
    }

    suspend fun buscar() {
        val marca = loja.fila.marca
        val fichasDaConta = loja.api.ler<List<Ficha>>("/workouts/routines")
        if (loja.mudouDesde(marca)) return
        fichas = fichasDaConta
        loja.arquivos.trocarTodosLogo(FICHAS, fichas.associateBy { "${it.id}.json" })
        val recentes = loja.api.ler<List<Treino>>("/workouts/sessions?limit=25")
        if (loja.mudouDesde(marca)) return
        treinos = recentes
        loja.arquivos.trocarTodosLogo(TREINOS, treinos.associateBy { "${it.id}.json" })
        val escolhas = loja.api.ler<PreferenciasTreino>("/workouts/prefs")
        if (loja.mudouDesde(marca)) return
        preferencias = escolhas
        loja.arquivos.guardarLogo(PREFERENCIAS, preferencias)
        baixarCatalogo()
        baixarExercicios()
    }

    /** Falso quando ainda não há catálogo e não foi possível baixar. */
    suspend fun baixarCatalogo(): Boolean {
        if (loja.conta != null && loja.internet.ligada) {
            try {
                val novo = loja.api.ler<Catalogo>("/workouts/generator/catalog")
                if (novo.version != catalogo?.version) loja.arquivos.guardarLogo(CATALOGO, novo)
                catalogo = novo
            } catch (_: SemConexao) {
            } catch (_: RecusaApi) {
            }
        }
        return catalogo != null
    }

    /** A biblioteca inteira, com favoritos, notas e últimas cargas da pessoa. */
    private suspend fun baixarExercicios() {
        val marca = loja.fila.marca
        val todos = LinkedHashMap<String, Exercicio>()
        var pagina = 1
        do {
            val r = loja.api.ler<PaginaExercicios>("/workouts/exercises?page=$pagina&pageSize=$POR_PAGINA")
            r.items.associateByTo(todos) { it.id }
            pagina += 1
        } while (r.items.size == POR_PAGINA && todos.size < r.total)
        if (loja.mudouDesde(marca)) return // a pessoa favoritou ou anotou algo durante a busca
        exercicios = todos
        if (filtro.texto.isBlank()) filtrarAqui()
        loja.arquivos.guardarLogo(EXERCICIOS, todos.values.toList())
    }

    fun exercicio(id: String): Exercicio? = exercicios[id]

    val favoritos: Set<String> get() = exercicios.values.filter { it.isFavorite }.mapTo(HashSet()) { it.id }

    fun doMusculo(musculo: String, menos: String): List<Exercicio> =
        exercicios.values.filter { it.muscleGroup == musculo && it.id != menos }.take(6)

    /* Biblioteca --------------------------------------------------------------------------------- */

    fun abrirBiblioteca(modo: Escolher) {
        if (modo is Escolher.Trocar) filtro = FiltroExercicios(musculo = modo.musculo)
        loja.nav.abrir(Tela.Biblioteca(modo))
        filtrar(filtro)
    }

    fun filtrar(novo: FiltroExercicios) {
        val soTexto = novo.texto != filtro.texto
        filtro = novo
        filtrarAqui()
        espera?.cancel()
        if (novo.texto.isBlank() || loja.conta == null || !loja.internet.ligada) {
            buscando = false
            return
        }
        // O servidor conhece sinônimos e nomes escritos de outro jeito.
        espera = loja.escopo.launch {
            if (soTexto) delay(180)
            buscando = true
            try {
                val pedido = buildString {
                    append("/workouts/exercises?page=1&pageSize=60&q=").append(URLEncoder.encode(novo.texto.trim(), "UTF-8"))
                    if (novo.musculo != "all") append("&muscle=").append(novo.musculo)
                    equipamentosDe(novo)?.let { append("&equipment=").append(it.joinToString(",")) }
                    if (novo.soFavoritos) append("&favoritesOnly=true")
                }
                val r = loja.api.ler<PaginaExercicios>(pedido)
                if (filtro == novo) {
                    achados = r.items
                    total = r.total
                    exercicios = exercicios + r.items.associateBy { it.id }
                }
            } catch (_: SemConexao) {
            } catch (_: RecusaApi) {
            } finally {
                buscando = false
            }
        }
    }

    private fun equipamentosDe(f: FiltroExercicios): List<String>? = when {
        f.meusEquipamentos && preferencias.availableEquipment.isNotEmpty() -> preferencias.availableEquipment
        f.equipamento != "all" -> listOf(f.equipamento)
        else -> null
    }

    private fun filtrarAqui() {
        val f = filtro
        val busca = semAcento(f.texto)
        val equipamentos = equipamentosDe(f)
        achados = exercicios.values.filter { ex ->
            (f.musculo == "all" || ex.muscleGroup == f.musculo) &&
                (equipamentos == null || ex.equipment in equipamentos) &&
                (!f.soFavoritos || ex.isFavorite) &&
                (busca.isEmpty() || busca in semAcento("${ex.namePt} ${ex.slug.orEmpty()} ${ex.muscleGroup} ${ex.equipment}"))
        }
        total = achados.size
    }

    private suspend fun guardarExercicios(novos: List<Exercicio>) {
        exercicios = exercicios + novos.associateBy { it.id }
        val porId = novos.associateBy { it.id }
        achados = achados.map { porId[it.id] ?: it }
        detalhe = detalhe?.let { d -> d.copy(exercise = porId[d.exercise.id] ?: d.exercise) }
        loja.arquivos.guardarLogo(EXERCICIOS, exercicios.values.toList())
    }

    fun abrirDetalhe(ex: Exercicio, rotulo: String? = null, aoEscolher: ((Exercicio) -> Unit)? = null) {
        val historico = treinos.mapNotNull { t -> t.exercises.firstOrNull { it.exerciseId == ex.id }?.let { t to it } }.take(8)
            .map { (t, feito) ->
                val validas = feito.sets.filter { it.setType != "warmup" }
                PontoDoExercicio(
                    t.logDate, t.title,
                    validas.maxOfOrNull { it.weightKg ?: 0.0 }?.takeIf { it > 0 },
                    validas.maxOfOrNull { it.reps ?: 0 }?.takeIf { it > 0 },
                    validas.maxOfOrNull { it.est1rmKg ?: 0.0 }?.takeIf { it > 0 },
                )
            }
        detalhe = DetalheExercicio(ex, historico, doMusculo(ex.muscleGroup, ex.id))
        loja.nav.abrir(Janela.DetalheExercicio(ex.id, rotulo, aoEscolher))
        if (loja.conta == null || !loja.internet.ligada) return
        loja.fazer {
            try {
                val remoto = loja.api.ler<DetalheExercicio>("/workouts/exercises/${ex.id}")
                // A pessoa já fechou, ou abriu outro: a resposta atrasada não muda a tela.
                if (detalhe?.exercise?.id == ex.id) detalhe = remoto
            } catch (_: SemConexao) {
            } catch (_: RecusaApi) {
            }
        }
    }

    suspend fun favoritar(ex: Exercicio) {
        guardarExercicios(listOf(ex.copy(isFavorite = !ex.isFavorite)))
        loja.registrar("workout_exercise.favorite", corpo("id" to ex.id, "isFavorite" to !ex.isFavorite))
    }

    suspend fun anotar(ex: Exercicio, nota: String) {
        val limpa = nota.trim().ifEmpty { null }
        aoVivo?.let { t ->
            mudarTreino(t.copy(exercises = t.exercises.map {
                if (it.exerciseId == ex.id) it.copy(notes = limpa.orEmpty(), exercise = it.exercise.copy(pinnedNote = limpa)) else it
            }))
        }
        guardarExercicios(listOf(ex.copy(pinnedNote = limpa)))
        loja.registrar("workout_exercise.note", corpo("id" to ex.id, "pinnedNote" to limpa))
    }

    suspend fun criarExercicio(nome: String, musculo: String, equipamento: String, registro: String, dica: String): Exercicio {
        val novo = Exercicio(
            id = novoId(), isCustom = true, namePt = nome.trim(), muscleGroup = musculo, primaryMuscles = listOf(musculo),
            equipment = equipamento, trackingMode = registro, level = "intermediate",
            instructionsPt = listOfNotNull(dica.trim().ifEmpty { null }),
        )
        exercicios = linkedMapOf(novo.id to novo) + exercicios
        filtrarAqui()
        loja.registrar(
            "workout_exercise.create",
            corpo(
                "id" to novo.id, "namePt" to novo.namePt, "muscleGroup" to musculo, "equipment" to equipamento,
                "trackingMode" to registro, "instructionsPt" to novo.instructionsPt,
            ),
        )
        loja.arquivos.guardarLogo(EXERCICIOS, exercicios.values.toList())
        loja.avisar("Exercício \"${novo.namePt}\" criado")
        return novo
    }

    /** [mudancas] leva só o que mudou. */
    suspend fun mudarPreferencias(novas: PreferenciasTreino, mudancas: JsonObject) {
        preferencias = novas
        loja.arquivos.guardarLogo(PREFERENCIAS, novas)
        loja.registrar("workout_prefs.update", mudancas)
    }

    /* Fichas ------------------------------------------------------------------------------------- */

    private fun corpoDaFicha(f: Ficha) = corpo(
        "id" to f.id, "name" to f.name, "description" to f.description, "weekdays" to f.weekdays, "position" to f.position,
        "exercises" to f.exercises.map {
            corpo(
                "exerciseId" to it.exerciseId, "targetSets" to it.targetSets, "targetRepsMin" to it.targetRepsMin,
                "targetRepsMax" to it.targetRepsMax, "restSeconds" to it.restSeconds, "supersetGroup" to it.supersetGroup,
                "pinnedNote" to it.pinnedNote,
            )
        },
    )

    private suspend fun guardarFicha(f: Ficha) {
        fichas = if (fichas.any { it.id == f.id }) fichas.map { if (it.id == f.id) f else it } else fichas + f
        loja.arquivos.guardarLogo("$FICHAS/${f.id}.json", f)
        loja.registrar("workout_routine.upsert", corpoDaFicha(f))
    }

    suspend fun adicionarModelo(modelo: Modelo) {
        val porSlug = exercicios.values.filter { it.slug != null }.associateBy { it.slug }
        for (r in modelo.routines) {
            guardarFicha(
                Ficha(
                    novoId(), r.name, r.description, r.weekdays, fichas.size, Instant.now().toString(),
                    r.exercises.mapNotNull { e -> porSlug[e.slug]?.let { e to it } }.mapIndexed { i, (e, ex) ->
                        ExercicioDaFicha(novoId(), ex.id, i, e.sets, e.repsMin, e.repsMax, e.restSec, null, ex.pinnedNote, ex)
                    },
                ),
            )
        }
        loja.avisar("Modelo \"${modelo.name}\" adicionado às suas fichas", 2800)
    }

    suspend fun salvarFicha(id: String?, nome: String, descricao: String?, dias: List<Int>, itens: List<ItemDaFicha>) {
        val ficha = Ficha(
            id ?: novoId(), nome.trim(), descricao?.trim()?.ifEmpty { null }, dias.sorted(),
            fichas.firstOrNull { it.id == id }?.position ?: fichas.size, Instant.now().toString(),
            itens.mapIndexed { i, e ->
                ExercicioDaFicha(
                    novoId(), e.exercicio.id, i, e.series, e.repsMin, e.repsMax, e.descanso, e.bloco,
                    e.nota?.trim()?.ifEmpty { null }, e.exercicio,
                )
            },
        )
        guardarFicha(ficha)
        loja.avisar("Ficha \"${ficha.name}\" salva", 2400)
    }

    suspend fun duplicarFicha(f: Ficha) = salvarFicha(
        null, "${f.name} (cópia)", f.description, emptyList(), f.exercises.map(::itemDe),
    )

    fun itemDe(e: ExercicioDaFicha) =
        ItemDaFicha(e.exercise, e.targetSets, e.targetRepsMin, e.targetRepsMax, e.restSeconds, e.supersetGroup, e.pinnedNote)

    suspend fun apagarFicha(f: Ficha) {
        fichas = fichas.filterNot { it.id == f.id }
        loja.arquivos.apagarLogo("$FICHAS/${f.id}.json")
        loja.registrar("workout_routine.delete", corpo("id" to f.id))
        loja.avisar("Ficha \"${f.name}\" excluída", 2400)
    }

    /* Treino ao vivo ----------------------------------------------------------------------------- */

    private fun seriesIniciais(ex: Exercicio, quantas: Int, repsMin: Int?): List<Serie> = List(quantas) { i ->
        val antes = ex.lastSessionSets.getOrNull(i)
        Serie(
            id = novoId(),
            setNumber = i + 1,
            setType = antes?.setType ?: "working",
            weightKg = antes?.weightKg,
            // Em exercício por tempo, a meta vem em segundos.
            reps = antes?.reps ?: if (ex.porTempo) null else repsMin ?: 10,
            durationSec = antes?.durationSec
                ?: if (ex.porTempo) repsMin ?: 45 else if (ex.trackingMode == "distance_duration") 45 else null,
            distanceM = antes?.distanceM,
        )
    }

    private suspend fun comecar(titulo: String, fichaId: String?, itens: List<ExercicioAoVivo>) {
        // Começar outro treino apagaria as séries já marcadas: volta para o que está em andamento.
        if ((aoVivo?.seriesFeitas ?: 0) > 0) {
            loja.nav.fecharTelas()
            loja.nav.abrir(Tela.AoVivo)
            loja.avisar("Finalize o treino em andamento antes de começar outro", 3600)
            return
        }
        mudarTreino(TreinoAoVivo(novoId(), fichaId, titulo, LocalDate.now().toString(), Instant.now().toString(), "", itens))
        loja.nav.fecharTelas()
        loja.nav.abrir(Tela.AoVivo)
    }

    /** Treino gerado ainda não é uma ficha: passa [fichaId] nulo e pode ser salvo no final. */
    suspend fun comecarFicha(f: Ficha, fichaId: String? = f.id) = comecar(f.name, fichaId, f.exercises.map { e ->
        val ex = exercicios[e.exerciseId] ?: e.exercise
        ExercicioAoVivo(
            novoId(), e.exerciseId, ex, e.supersetGroup, e.restSeconds.takeIf { it > 0 } ?: preferencias.defaultRestSec,
            e.targetRepsMin, e.targetRepsMax, e.pinnedNote ?: ex.pinnedNote.orEmpty(),
            seriesIniciais(ex, max(1, e.targetSets), e.targetRepsMin),
        )
    })

    suspend fun comecarLivre() = comecar("Treino livre", null, emptyList())

    suspend fun repetir(t: Treino) = comecar(t.title, t.routineId, t.exercises.map { feito ->
        val ex = exercicios[feito.exerciseId] ?: feito.comoExercicio()
        ExercicioAoVivo(
            novoId(), ex.id, ex, feito.supersetGroup, feito.restSeconds.takeIf { it > 0 } ?: preferencias.defaultRestSec,
            null, null, feito.notes.orEmpty(),
            feito.sets.mapIndexed { i, s ->
                Serie(novoId(), i + 1, s.setType, s.weightKg, s.reps, s.durationSec, s.distanceM)
            },
        )
    })

    private fun ExercicioDoTreino.comoExercicio() = Exercicio(
        id = exerciseId, namePt = exerciseNamePt, muscleGroup = muscleGroup, primaryMuscles = listOf(muscleGroup),
        equipment = equipment, trackingMode = trackingMode, level = "intermediate", metValue = 5.2,
        mediaKind = if (mediaUrl != null) "webp" else "svg", mediaUrl = mediaUrl, posterUrl = posterUrl, pinnedNote = notes,
        lastSessionSets = sets.map { SerieAnterior(it.setNumber, it.setType, it.weightKg, it.reps, it.durationSec, it.distanceM) },
    )

    private suspend fun mudarTreino(novo: TreinoAoVivo?) {
        aoVivo = novo
        if (novo == null) loja.arquivos.apagarLogo(AO_VIVO) else loja.arquivos.guardarLogo(AO_VIVO, novo)
    }

    private suspend fun mudarExercicio(posicao: Int, como: (ExercicioAoVivo) -> ExercicioAoVivo) {
        val t = aoVivo ?: return
        if (posicao !in t.exercises.indices) return
        mudarTreino(t.copy(exercises = t.exercises.mapIndexed { i, e -> if (i == posicao) como(e) else e }))
    }

    suspend fun renomearTreino(titulo: String) {
        aoVivo?.let { mudarTreino(it.copy(title = titulo)) }
    }

    suspend fun incluirNoTreino(ex: Exercicio) {
        val t = aoVivo ?: return
        val alvo = ItemDaFicha(ex)
        mudarTreino(t.copy(exercises = t.exercises + ExercicioAoVivo(
            novoId(), ex.id, ex, null, preferencias.defaultRestSec, alvo.repsMin, alvo.repsMax, ex.pinnedNote.orEmpty(),
            seriesIniciais(ex, 3, if (ex.porTempo) 45 else 10),
        )))
    }

    suspend fun substituir(posicao: Int, novo: Exercicio) {
        mudarExercicio(posicao) { antes ->
            // Repetições não viram segundos: ao trocar entre os dois tipos, vale a meta inicial do novo.
            val mesma = antes.exercise.porTempo == novo.porTempo
            val alvo = ItemDaFicha(novo)
            val de = if (mesma) antes.targetRepsMin else alvo.repsMin
            ExercicioAoVivo(
                novoId(), novo.id, novo, antes.supersetGroup, antes.restSeconds, de,
                if (mesma) antes.targetRepsMax else alvo.repsMax, novo.pinnedNote.orEmpty(),
                seriesIniciais(novo, max(1, antes.sets.size), de),
            )
        }
        loja.avisar("Substituído por ${novo.namePt}", 2200)
    }

    suspend fun retirar(posicao: Int) {
        aoVivo?.let { t -> mudarTreino(t.copy(exercises = t.exercises.filterIndexed { i, _ -> i != posicao })) }
    }

    suspend fun juntarComProximo(posicao: Int) {
        val t = aoVivo ?: return
        val este = t.exercises.getOrNull(posicao) ?: return
        val proximo = t.exercises.getOrNull(posicao + 1) ?: return
        val junto = este.supersetGroup != null && este.supersetGroup == proximo.supersetGroup
        val bloco = if (junto) null else este.supersetGroup ?: (posicao + 1)
        mudarTreino(t.copy(exercises = t.exercises.mapIndexed { i, e ->
            if (i == posicao || i == posicao + 1) e.copy(supersetGroup = bloco) else e
        }))
    }

    suspend fun maisUmaSerie(posicao: Int) = mudarExercicio(posicao) { ex ->
        if (ex.sets.size >= 25) return@mudarExercicio ex
        val ultima = ex.sets.lastOrNull()
        ex.copy(sets = ex.sets + Serie(
            novoId(), ex.sets.size + 1, "working", ultima?.weightKg,
            ultima?.reps ?: if (ex.exercise.porTempo) null else ex.targetRepsMin ?: 10,
            ultima?.durationSec, ultima?.distanceM,
        ))
    }

    suspend fun menosUmaSerie(posicao: Int, serie: Int) = mudarExercicio(posicao) { ex ->
        if (ex.sets.size <= 1) ex
        else ex.copy(sets = ex.sets.filterIndexed { i, _ -> i != serie }.mapIndexed { i, s -> s.copy(setNumber = i + 1) })
    }

    suspend fun mudarSerie(posicao: Int, serie: Int, como: (Serie) -> Serie) {
        val antes = aoVivo?.exercises?.getOrNull(posicao) ?: return
        val feitaAntes = antes.sets.getOrNull(serie)?.completed ?: return
        mudarExercicio(posicao) { ex -> ex.copy(sets = ex.sets.mapIndexed { i, s -> if (i == serie) como(s) else s }) }
        val ex = aoVivo?.exercises?.getOrNull(posicao) ?: return
        if (feitaAntes || !ex.sets[serie].completed) return
        // Em exercícios em sequência, o descanso só começa no último.
        val segue = ex.supersetGroup != null && aoVivo?.exercises?.getOrNull(posicao + 1)?.supersetGroup == ex.supersetGroup
        if (!segue && ex.restSeconds > 0) descansar(ex.restSeconds)
        Avisos.vibrar(app, 25)
    }

    suspend fun proximoTipo(posicao: Int, serie: Int) =
        mudarSerie(posicao, serie) { it.copy(setType = TIPOS[(TIPOS.indexOf(it.setType) + 1) % TIPOS.size]) }

    suspend fun anotarNoTreino(posicao: Int, nota: String) = mudarExercicio(posicao) { it.copy(notes = nota) }

    fun descansar(segundos: Int) {
        val certo = segundos.coerceIn(10, 600)
        descansoTotal = certo
        marcarFim(System.currentTimeMillis() + certo * 1000L)
    }

    private fun marcarFim(fim: Long) {
        descansoAte = fim
        // O alarme cobre o app fechado; com o app aberto, vale esta contagem.
        Avisos.marcarDescanso(app, fim)
        descanso?.cancel()
        descanso = loja.escopo.launch {
            delay(max(0, fim - System.currentTimeMillis()))
            pararDescanso()
            Avisos.vibrar(app, 120, 60, 120)
            if (preferencias.soundEnabled) Avisos.tocar()
            loja.avisar("Descanso concluído · próxima série", 2400)
        }
    }

    fun ajustarDescanso(segundos: Int) {
        if (descansoAte == 0L) return
        val restam = ((descansoAte - System.currentTimeMillis()) / 1000).toInt()
        val novo = (restam + segundos).coerceIn(5, 600)
        descansoTotal = max(descansoTotal, novo)
        marcarFim(System.currentTimeMillis() + novo * 1000L)
    }

    fun pararDescanso() {
        descansoAte = 0
        descansoTotal = 0
        Avisos.desmarcarDescanso(app)
        descanso?.cancel()
    }

    suspend fun descartar() {
        pararDescanso()
        mudarTreino(null)
        loja.nav.fecharTelas()
        loja.avisar("Treino descartado", 2200)
    }

    suspend fun finalizar() {
        val t = aoVivo ?: return
        if (finalizando) return
        val feitos = t.exercises.map { ex -> ex.copy(sets = ex.sets.filter { it.completed }) }.filter { it.sets.isNotEmpty() }
        if (feitos.isEmpty()) {
            loja.avisar("Marque ao menos 1 série concluída antes de finalizar", 2800)
            return
        }
        finalizando = true
        pararDescanso()
        try {
            val agora = Instant.now()
            val duracao = max(60, (agora.epochSecond - Instant.parse(t.startedAt).epochSecond).toInt())
            val local = concluirNoAparelho(t, feitos, duracao, agora)
            val pedido = corpo(
                "id" to t.id, "routineId" to t.routineId, "title" to local.session.title, "logDate" to t.logDate,
                "startedAt" to t.startedAt, "finishedAt" to agora.toString(), "durationSec" to duracao,
                "notes" to t.notes.trim().ifEmpty { null }, "syncToDiary" to preferencias.syncToDiary,
                "exercises" to feitos.map { ex ->
                    corpo(
                        "exerciseId" to ex.exerciseId, "supersetGroup" to ex.supersetGroup, "restSeconds" to ex.restSeconds,
                        "notes" to ex.notes.trim().ifEmpty { null },
                        "sets" to ex.sets.mapIndexed { i, s ->
                            corpo(
                                "setNumber" to i + 1, "setType" to s.setType, "weightKg" to s.weightKg, "reps" to s.reps,
                                "durationSec" to s.durationSec, "distanceM" to s.distanceM, "rpe" to s.rpe, "completed" to true,
                            )
                        },
                    )
                },
            )
            val resultado = try {
                if (loja.conta == null || !loja.internet.ligada) throw SemConexao()
                loja.enviar() // um exercício criado agora precisa chegar antes do treino que o usa
                loja.api.enviar<TreinoConcluido>("POST", "/workouts/sessions/finish", pedido, t.id)
            } catch (_: SemConexao) {
                loja.registrar("workout_session.finish", pedido)
                local
            } catch (_: RecusaApi) {
                loja.registrar("workout_session.finish", pedido)
                local
            }
            treinos = listOf(resultado.session) + treinos.filterNot { it.id == resultado.session.id }
            loja.arquivos.guardarLogo("$TREINOS/${resultado.session.id}.json", resultado.session)
            if (preferencias.syncToDiary && resultado.kcalBurned > 0) {
                loja.diario.receberTreino(
                    ExercicioFeito(
                        resultado.diaryExerciseLogId ?: novoId(), resultado.session.title.take(80),
                        max(1, arredondar(duracao / 60.0)), resultado.kcalBurned, "met",
                    ),
                    resultado.session.logDate,
                )
            }
            podeVirarFicha = t.routineId == null
            concluido = resultado
            mudarTreino(null)
            loja.nav.fecharTelas()
            loja.nav.abrir(Janela.ResumoTreino)
        } finally {
            finalizando = false
        }
    }

    /** Recordes, volume e calorias calculados aqui: o resumo aparece na hora, com ou sem internet. */
    private suspend fun concluirNoAparelho(t: TreinoAoVivo, feitos: List<ExercicioAoVivo>, duracao: Int, agora: Instant): TreinoConcluido {
        val recordes = mutableListOf<Recorde>()
        val atualizados = mutableListOf<Exercicio>()
        var volume = 0.0
        var validas = 0
        val registros = feitos.mapIndexed { posicao, ex ->
            var melhorPeso = ex.exercise.bestWeightKg ?: 0.0
            var melhor1rm = ex.exercise.best1rmKg ?: 0.0
            val jaTreinou = melhorPeso > 0 || melhor1rm > 0
            val feitas = ex.sets.mapIndexed { i, s ->
                val valida = s.setType != "warmup"
                val estimada = if (valida) umaRepeticao(s.weightKg, s.reps) else null
                var recorde = false
                if (valida) {
                    val peso = s.weightKg ?: 0.0
                    val reps = s.reps ?: 0
                    validas += 1
                    volume += peso * reps
                    val maisPeso = peso > melhorPeso + 0.05
                    if (jaTreinou && reps > 0 && (maisPeso || (peso > 0 && (estimada ?: 0.0) > melhor1rm + 0.05))) {
                        recorde = true
                        recordes += Recorde(
                            ex.exerciseId, ex.exercise.namePt, if (maisPeso) "max_weight" else "est_1rm",
                            if (maisPeso) "${numero(peso)} kg por $reps repetições" else "1RM ${decimal(estimada ?: 0.0)} kg",
                            s.weightKg, s.reps, estimada,
                        )
                    }
                    melhorPeso = max(melhorPeso, peso)
                    melhor1rm = max(melhor1rm, estimada ?: 0.0)
                }
                SerieFeita(s.id, i + 1, s.setType, s.weightKg, s.reps, s.durationSec, s.distanceM, s.rpe, estimada, recorde)
            }
            atualizados += (exercicios[ex.exerciseId] ?: ex.exercise).copy(
                bestWeightKg = melhorPeso.takeIf { it > 0 },
                best1rmKg = melhor1rm.takeIf { it > 0 },
                lastSessionSets = feitas.map { SerieAnterior(it.setNumber, it.setType, it.weightKg, it.reps, it.durationSec, it.distanceM) },
                pinnedNote = ex.notes.trim().ifEmpty { null } ?: ex.exercise.pinnedNote,
            )
            ExercicioDoTreino(
                ex.id, ex.exerciseId, ex.exercise.namePt, ex.exercise.muscleGroup, ex.exercise.equipment, ex.exercise.trackingMode,
                ex.exercise.mediaUrl, ex.exercise.posterUrl, posicao, ex.supersetGroup, ex.restSeconds,
                ex.notes.trim().ifEmpty { null }, feitas,
            )
        }
        guardarExercicios(atualizados)
        val met = feitos.sumOf { it.exercise.metValue.takeIf { m -> m > 0 } ?: 5.2 } / feitos.size
        val kcal = arredondar(met * loja.perfil.currentWeightKg * (duracao / 3600.0) * 0.72).coerceIn(1, 6000)
        val noDiario = if (preferencias.syncToDiary) novoId() else null
        return TreinoConcluido(
            Treino(
                t.id, t.routineId, noDiario, t.title.trim().ifEmpty { "Treino" }, t.logDate, t.startedAt, agora.toString(),
                duracao, volume, validas, kcal, recordes.size, t.notes.trim().ifEmpty { null }, registros,
            ),
            recordes, noDiario, kcal,
        )
    }

    fun fecharResumo() {
        concluido = null
    }

    suspend fun salvarComoFicha() {
        val t = concluido?.session ?: return
        val itens = t.exercises.mapNotNull { e ->
            exercicios[e.exerciseId]?.let {
                ItemDaFicha(it, max(1, e.sets.size), descanso = e.restSeconds, bloco = e.supersetGroup, nota = e.notes)
            }
        }
        if (itens.isEmpty()) return
        val nome = if (t.title == "Treino livre") "Treino ${dataCurta(t.logDate)}" else t.title
        salvarFicha(null, nome, "Salvo a partir de um treino", emptyList(), itens)
        podeVirarFicha = false
    }

    /** Só a própria pessoa vê, até ela mudar. */
    suspend fun compartilharNoJornal() {
        val r = concluido ?: return
        val minutos = max(1, arredondar(r.session.durationSec / 60.0))
        val recordes = if (r.prs.isEmpty()) "" else " · ${quantos(r.prs.size, "novo recorde", "novos recordes")}"
        val volume = "${inteiro(r.session.totalVolumeKg)} kg de volume"
        loja.comunidade.publicar(
            PublicacaoNova(
                "note",
                "Concluí ${r.session.title}: $minutos min · ${series(r.session.totalSets)} · $volume$recordes",
                refeicao = r.session.title,
                kcal = r.kcalBurned,
            ),
        )
        loja.avisar("Resumo publicado no seu Jornal", 2800)
    }

    /* Histórico e força -------------------------------------------------------------------------- */

    /** Falso quando só há os treinos que estão neste aparelho. */
    suspend fun buscarPeriodo(de: LocalDate, ate: LocalDate): Boolean {
        if (loja.conta == null) return true
        if (!loja.internet.ligada) return false
        return try {
            val achados = loja.api.ler<List<Treino>>("/workouts/sessions?from=$de&to=$ate&limit=100")
            treinos = (achados + treinos).distinctBy { it.id }.sortedByDescending { it.startedAt }
            true
        } catch (_: SemConexao) {
            false
        } catch (_: RecusaApi) {
            false
        }
    }

    suspend fun buscarForca(periodo: String, exercicioId: String? = forca?.selectedExerciseId) {
        if (loja.conta != null && loja.internet.ligada) {
            try {
                val escolhido = exercicioId?.let { "&exerciseId=$it" }.orEmpty()
                forca = loja.api.ler<ResumoForca>("/workouts/analytics?range=$periodo$escolhido")
                return
            } catch (_: SemConexao) {
            } catch (_: RecusaApi) {
            }
        }
        forca = forcaLocal(treinos, periodo.dropLast(1).toInt(), exercicioId, LocalDate.now())
    }

    companion object {
        val TIPOS = listOf("working", "warmup", "drop", "failure")
        private const val EXERCICIOS = "exercicios.json"
        private const val CATALOGO = "gerador.json"
        private const val AO_VIVO = "ao_vivo.json"
        private const val PREFERENCIAS = "treino.json"
        private const val FICHAS = "fichas"
        private const val TREINOS = "treinos"
        private const val POR_PAGINA = 100
    }
}

/** Sugestão de carga: na última vez todas as séries chegaram ao topo da meta. */
fun sugestaoDeCarga(ex: ExercicioAoVivo): String? {
    val antes = ex.exercise.lastSessionSets.filter { it.setType != "warmup" }
    if (antes.isEmpty()) return null
    val topo = ex.targetRepsMax ?: 12
    if (!antes.all { (it.reps ?: 0) >= topo && (it.weightKg ?: 0.0) > 0 }) return null
    val maior = antes.maxOf { it.weightKg ?: 0.0 }
    return "Meta batida na última vez · tente +${if (maior >= 40) "2,5" else "2"} kg"
}

fun forcaLocal(treinos: List<Treino>, dias: Int, exercicioId: String?, hoje: LocalDate): ResumoForca {
    val inicio = hoje.minusDays(dias - 1L).toString()
    val usados = treinos.filter { it.logDate >= inicio }.sortedByDescending { it.startedAt }
    val semanas = max(1.0, dias / 7.0)
    val validas = usados.flatMap { t -> t.exercises.flatMap { ex -> ex.sets.filter { it.setType != "warmup" }.map { Triple(t, ex, it) } } }
    val acompanhados = validas.filter { (it.third.weightKg ?: 0.0) > 0 }.groupBy { it.second.exerciseId }.map { (id, l) ->
        val melhor = l.maxOf { it.third.est1rmKg ?: 0.0 }
        ExercicioAcompanhado(
            id, l.first().second.exerciseNamePt, l.first().second.muscleGroup,
            umaCasa(melhor).takeIf { it > 0 }, l.distinctBy { it.first.id }.size,
        )
    }.sortedWith(compareByDescending<ExercicioAcompanhado> { it.sessionsCount }.thenByDescending { it.best1rmKg ?: 0.0 })
    val escolhido = exercicioId ?: acompanhados.firstOrNull()?.exerciseId
    return ResumoForca(
        rangeDays = dias,
        totalSessions = usados.size,
        totalVolumeKg = arredondar(usados.sumOf { it.totalVolumeKg }).toDouble(),
        totalWorkingSets = usados.sumOf { it.totalSets },
        totalPrs = validas.count { it.third.isPr },
        muscleVolume = validas.groupBy { it.second.muscleGroup }
            .map { (m, l) -> VolumeMuscular(m, umaCasa(l.size / semanas), l.size) }.sortedByDescending { it.totalSets },
        trackedExercises = acompanhados,
        selectedExerciseId = escolhido,
        progression = validas.filter { it.second.exerciseId == escolhido }.groupBy { it.first.logDate }.toSortedMap().map { (d, l) ->
            PontoDeForca(
                d, l.maxOf { it.third.weightKg ?: 0.0 }, l.maxOf { it.third.est1rmKg ?: 0.0 },
                l.sumOf { (it.third.weightKg ?: 0.0) * (it.third.reps ?: 0) },
            )
        },
        recentPrs = validas.filter { it.third.isPr }.take(8).map { (t, ex, s) ->
            RecordeRecente(t.logDate, ex.exerciseId, ex.exerciseNamePt, s.weightKg ?: 0.0, s.reps ?: 0, s.est1rmKg ?: 0.0)
        },
    )
}
