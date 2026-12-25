package app.grandfit.dados

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonObject

/* Conta ------------------------------------------------------------------------------------------ */

@Serializable
data class Conta(
    val id: String,
    val email: String,
    val displayName: String,
    val themePreference: String = "system",
    val emailVerified: Boolean = false,
    val pendingEmail: String? = null,
)

@Serializable
data class Entrada(val accessToken: String, val user: Conta, val verificationEmailSent: Boolean = false)

@Serializable
data class ContaConfirmada(val user: Conta)

@Serializable
data class CodigoEnviado(
    val sent: Boolean = true,
    val cooldownSeconds: Int = 60,
    val expiresInSeconds: Int = 600,
    val message: String = "",
)

@Serializable
data class SessaoAberta(
    val familyId: String,
    val deviceLabel: String,
    val ipPrefix: String? = null,
    val lastUsedAt: String,
    val isCurrent: Boolean = false,
)

@Serializable
data class SessoesAbertas(val sessions: List<SessaoAberta> = emptyList())

@Serializable
data class Perfil(
    val displayName: String = "Visitante",
    val email: String = "",
    val themePreference: String = "system",
    val sex: String = "male",
    val birthDate: String = "1997-04-15",
    val age: Int = 29,
    val heightCm: Double = 176.0,
    val currentWeightKg: Double = 78.4,
    val activityLevel: String = "moderate",
    val goalType: String = "lose",
    val targetWeightKg: Double? = 74.0,
    val tmb: Int = 1744,
    val tdee: Int = 2703,
    val dailyKcalTarget: Int = 2293,
    val weekendKcalTarget: Int? = null,
    val proteinGTarget: Double = 149.0,
    val carbsGTarget: Double = 264.0,
    val fatGTarget: Double = 71.0,
    val waterMlTarget: Int = 2750,
    val addExerciseToGoal: Boolean = false,
    val onboardingCompleted: Boolean = false,
    val trainingDaysPerWeek: Int? = null,
    val dailyRoutine: String? = null,
    val socialPrivacy: String = "private",
    val bio: String? = null,
)

/* Alimentação ------------------------------------------------------------------------------------ */

@Serializable
data class Medida(val id: String, val label: String, val amountInBase: Double, val isDefault: Boolean = false)

@Serializable
data class Alimento(
    val id: String,
    val source: String,
    val barcode: String? = null,
    val name: String,
    val brand: String? = null,
    val category: String? = null,
    val baseUnit: String = "g",
    val kcalPer100: Double = 0.0,
    val proteinPer100: Double = 0.0,
    val carbsPer100: Double = 0.0,
    val fatPer100: Double = 0.0,
    val fiberPer100: Double = 0.0,
    val sodiumMgPer100: Double = 0.0,
    val isVerified: Boolean = false,
    val isFavorite: Boolean = false,
    val servings: List<Medida> = emptyList(),
) {
    val medidaPadrao: Medida? get() = servings.firstOrNull { it.isDefault } ?: servings.firstOrNull()

    /** Veio dentro do app: não existe na conta. */
    val soDoAparelho: Boolean get() = id.startsWith("local-")
}

@Serializable
data class PaginaAlimentos(val data: List<Alimento> = emptyList())

@Serializable
data class ItemRefeicao(
    val id: String,
    val mealSlotId: String,
    val foodId: String? = null,
    val foodName: String,
    val servingLabel: String,
    val quantity: Double = 1.0,
    val gramsTotal: Double,
    val kcal: Double,
    val proteinG: Double = 0.0,
    val carbsG: Double = 0.0,
    val fatG: Double = 0.0,
    val fiberG: Double = 0.0,
    val sodiumMg: Double = 0.0,
)

@Serializable
data class Refeicao(
    val id: String,
    val slug: String,
    val name: String,
    val sortOrder: Int = 0,
    val isArchived: Boolean = false,
    val totalKcal: Double = 0.0,
    val totalProteinG: Double = 0.0,
    val totalCarbsG: Double = 0.0,
    val totalFatG: Double = 0.0,
    val entries: List<ItemRefeicao> = emptyList(),
)

@Serializable
data class ExercicioFeito(
    val id: String,
    val activityName: String,
    val durationMin: Int? = null,
    val kcalBurned: Int,
    val source: String = "manual",
)

@Serializable
data class Atividade(val id: String, val slug: String, val name: String, val category: String, val metValue: Double)

@Serializable
data class DiaSemana(val date: String, val dayLabel: String, val dayNum: Int, val hasLogs: Boolean = false)

@Serializable
data class Diario(
    val date: String,
    val dailyKcalTarget: Int = 0,
    val effectiveKcalTarget: Int = 0,
    val consumedKcal: Double = 0.0,
    val exerciseKcal: Int = 0,
    val remainingKcal: Double = 0.0,
    val addExerciseToGoal: Boolean = false,
    val proteinG: Double = 0.0,
    val proteinTargetG: Double = 0.0,
    val carbsG: Double = 0.0,
    val carbsTargetG: Double = 0.0,
    val fatG: Double = 0.0,
    val fatTargetG: Double = 0.0,
    val fiberG: Double = 0.0,
    val sodiumMg: Double = 0.0,
    val waterMl: Int = 0,
    val waterTargetMl: Int = 0,
    val streakDays: Int = 0,
    val insight: String? = null,
    val weekDays: List<DiaSemana> = emptyList(),
    val meals: List<Refeicao> = emptyList(),
    val exercises: List<ExercicioFeito> = emptyList(),
) {
    /** Uma refeição apagada só aparece nos dias em que ainda tem alimentos. */
    val refeicoes: List<Refeicao> get() = meals.filter { !it.isArchived || it.entries.isNotEmpty() }
}

@Serializable
data class DiasDoMes(val loggedDates: List<String> = emptyList())

@Serializable
data class Copiados(val copiedCount: Int = 0)

@Serializable
data class ItemReceita(
    val id: String,
    val foodId: String,
    val foodName: String,
    val gramsTotal: Double,
    val kcal: Double,
    val proteinG: Double = 0.0,
    val carbsG: Double = 0.0,
    val fatG: Double = 0.0,
)

@Serializable
data class Receita(
    val id: String,
    val kind: String = "recipe",
    val name: String,
    val servingsYield: Double = 1.0,
    val totalGrams: Double = 0.0,
    val kcalPerServing: Double = 0.0,
    val proteinPerServing: Double = 0.0,
    val carbsPerServing: Double = 0.0,
    val fatPerServing: Double = 0.0,
    val items: List<ItemReceita> = emptyList(),
)

/* Progresso -------------------------------------------------------------------------------------- */

@Serializable
data class Pesagem(
    val id: String,
    val logDate: String,
    val weightKg: Double,
    val movingAvg7d: Double = weightKg,
    val waistCm: Double? = null,
    val hipCm: Double? = null,
    val armCm: Double? = null,
    val bodyFatPct: Double? = null,
)

@Serializable
data class CaloriasDoDia(
    val date: String,
    val label: String,
    val kcal: Double = 0.0,
    val overTarget: Boolean = false,
    val isToday: Boolean = false,
)

@Serializable
data class ParteDaRefeicao(val slug: String, val name: String, val kcal: Double = 0.0, val pct: Double = 0.0)

@Serializable
data class AlimentoFrequente(
    val name: String,
    val count: Int = 0,
    val totalKcal: Double = 0.0,
    val avgKcal: Double = 0.0,
    val sharePct: Double = 0.0,
)

@Serializable
data class Nutriente(
    val key: String,
    val label: String,
    val unit: String,
    val avgValue: Double = 0.0,
    val targetValue: Double = 0.0,
    val pct: Double = 0.0,
)

@Serializable
data class MediaMacros(
    val avgProteinG: Double = 0.0,
    val avgCarbsG: Double = 0.0,
    val avgFatG: Double = 0.0,
    val proteinPct: Double = 30.0,
    val carbsPct: Double = 43.0,
    val fatPct: Double = 27.0,
)

@Serializable
data class Resumo(
    val range: String = "30d",
    val dailyKcalTarget: Int = 0,
    val avgKcal: Double = 0.0,
    val daysOnTarget: Int = 0,
    val totalDaysTracked: Int = 0,
    val streakDays: Int = 0,
    val initialWeightKg: Double? = null,
    val currentWeightKg: Double = 0.0,
    val targetWeightKg: Double? = null,
    val lostWeightKg: Double? = null,
    val remainingWeightKg: Double? = null,
    val bmi: Double = 0.0,
    val bmiLabel: String = "",
    val weightDeltaKg: Double = 0.0,
    val weeklyPaceKg: Double = 0.0,
    val weightSeries: List<Pesagem> = emptyList(),
    val calorieSeries: List<CaloriasDoDia> = emptyList(),
    val macros: MediaMacros = MediaMacros(),
    val mealBreakdown: List<ParteDaRefeicao> = emptyList(),
    val topFoods: List<AlimentoFrequente> = emptyList(),
    val nutrients: List<Nutriente> = emptyList(),
)

@Serializable
data class Lembrete(
    val id: String,
    val mealName: String,
    val timeHhmm: String,
    val daysMask: String = "all",
    val enabled: Boolean = true,
) {
    /** Ainda não existe no servidor. */
    val soDoAparelho: Boolean get() = id.startsWith("local-") || id.startsWith("rem-")
}

@Serializable
data class Conquista(
    val id: String,
    val title: String,
    val subtitle: String,
    val category: String,
    val achieved: Boolean = false,
    val progress: Int = 0,
    val target: Int = 1,
)

/* Comunidade ------------------------------------------------------------------------------------- */

@Serializable
data class Comentario(
    val id: String,
    val authorId: String,
    val authorName: String,
    val body: String,
    val createdAt: String,
)

@Serializable
data class Publicacao(
    val id: String,
    val authorId: String,
    val authorName: String,
    val authorInitials: String = "",
    val kind: String = "note",
    val caption: String = "",
    val mealLabel: String? = null,
    val kcal: Int? = null,
    val proteinG: Double? = null,
    val photoData: String? = null,
    val visibility: String = "private",
    val likesCount: Int = 0,
    val likedByMe: Boolean = false,
    val commentsCount: Int = 0,
    val isMine: Boolean = false,
    val createdAt: String = "",
)

@Serializable
data class Jornal(
    val postsCount: Int = 0,
    val followersCount: Int = 0,
    val followingCount: Int = 0,
    val socialPrivacy: String = "private",
    val initialWeightKg: Double = 0.0,
    val currentWeightKg: Double = 0.0,
    val targetWeightKg: Double? = null,
    val posts: List<Publicacao> = emptyList(),
)

@Serializable
data class FotoAlbum(
    val postId: String,
    val mealLabel: String? = null,
    val caption: String = "",
    val kcal: Int? = null,
    val photoData: String,
    val createdAt: String = "",
)

@Serializable
data class Pessoa(
    val id: String,
    val displayName: String,
    val initials: String = "",
    val bio: String? = null,
    val goalType: String = "",
    val isFollowing: Boolean = false,
    val postsCount: Int = 0,
)

@Serializable
data class Curtida(val liked: Boolean, val likesCount: Int)

/* Fila de envio ---------------------------------------------------------------------------------- */

@Serializable
data class Alteracao(
    val idempotencyKey: String,
    val op: String,
    val payload: JsonObject,
    val createdAt: Long,
    val retries: Int = 0,
    /** Conta que fez a alteração. Vazio: feita antes de existir uma conta neste aparelho. */
    val ownerId: String? = null,
)

@Serializable
data class ResultadoEnvio(val idempotencyKey: String, val status: String, val retryable: Boolean? = null) {
    val feito: Boolean get() = status == "ok" || status == "replayed"
}

@Serializable
data class LoteEnviado(val results: List<ResultadoEnvio> = emptyList())

/* Treino ----------------------------------------------------------------------------------------- */

@Serializable
data class SerieAnterior(
    val setNumber: Int,
    val setType: String = "working",
    val weightKg: Double? = null,
    val reps: Int? = null,
    val durationSec: Int? = null,
    val distanceM: Double? = null,
)

@Serializable
data class Exercicio(
    val id: String,
    val isCustom: Boolean = false,
    val slug: String? = null,
    val namePt: String,
    val muscleGroup: String,
    val primaryMuscles: List<String> = emptyList(),
    val secondaryMuscles: List<String> = emptyList(),
    val equipment: String,
    val trackingMode: String = "weight_reps",
    val level: String = "beginner",
    val metValue: Double = 5.0,
    val instructionsPt: List<String> = emptyList(),
    val commonMistakesPt: List<String> = emptyList(),
    val mediaKind: String = "svg",
    val mediaUrl: String? = null,
    val posterUrl: String? = null,
    val isFavorite: Boolean = false,
    val bestWeightKg: Double? = null,
    val best1rmKg: Double? = null,
    val lastSessionSets: List<SerieAnterior> = emptyList(),
    val pinnedNote: String? = null,
) {
    /** Nas listas, a demonstração tem uma versão leve. */
    val miniatura: String?
        get() = mediaUrl?.let { if (MOVIMENTO.containsMatchIn(it)) it.replace(".webp", "-mini.webp") else it }

    val porTempo: Boolean get() = trackingMode == "duration"

    private companion object {
        val MOVIMENTO = Regex("-motion-[0-9a-f]{8}\\.webp$")
    }
}

@Serializable
data class PaginaExercicios(val items: List<Exercicio> = emptyList(), val total: Int = 0)

@Serializable
data class PontoDoExercicio(
    val date: String,
    val sessionTitle: String,
    val maxWeightKg: Double? = null,
    val bestReps: Int? = null,
    val est1rmKg: Double? = null,
    val volumeKg: Double = 0.0,
)

@Serializable
data class DetalheExercicio(
    val exercise: Exercicio,
    val history: List<PontoDoExercicio> = emptyList(),
    val substitutes: List<Exercicio> = emptyList(),
)

@Serializable
data class PreferenciasTreino(
    val defaultRestSec: Int = 90,
    val soundEnabled: Boolean = true,
    val showRpe: Boolean = false,
    val syncToDiary: Boolean = true,
    val availableEquipment: List<String> = emptyList(),
    val availableAccessories: List<String> = emptyList(),
    val trainingLevel: String? = null,
    val trainingGoal: String? = null,
    val trainingMinutes: Int? = null,
)

@Serializable
data class ExercicioDaFicha(
    val id: String,
    val exerciseId: String,
    val position: Int = 0,
    val targetSets: Int = 3,
    val targetRepsMin: Int? = null,
    val targetRepsMax: Int? = null,
    val restSeconds: Int = 90,
    val supersetGroup: Int? = null,
    val pinnedNote: String? = null,
    val exercise: Exercicio,
)

@Serializable
data class Ficha(
    val id: String,
    val name: String,
    val description: String? = null,
    val weekdays: List<Int> = emptyList(),
    val position: Int = 0,
    val updatedAt: String = "",
    val exercises: List<ExercicioDaFicha> = emptyList(),
)

@Serializable
data class ExercicioDoModelo(val slug: String, val sets: Int, val repsMin: Int, val repsMax: Int, val restSec: Int)

@Serializable
data class FichaDoModelo(
    val name: String,
    val description: String? = null,
    val weekdays: List<Int> = emptyList(),
    val exercises: List<ExercicioDoModelo> = emptyList(),
)

@Serializable
data class Modelo(
    val slug: String,
    val name: String,
    val subtitle: String = "",
    val environment: String = "",
    val daysPerWeek: Int = 0,
    val routineCount: Int = 0,
    val exerciseCount: Int = 0,
    val routines: List<FichaDoModelo> = emptyList(),
)

@Serializable
data class Serie(
    val id: String,
    val setNumber: Int,
    val setType: String = "working",
    val weightKg: Double? = null,
    val reps: Int? = null,
    val durationSec: Int? = null,
    val distanceM: Double? = null,
    val rpe: Double? = null,
    val completed: Boolean = false,
)

@Serializable
data class ExercicioAoVivo(
    val id: String,
    val exerciseId: String,
    val exercise: Exercicio,
    val supersetGroup: Int? = null,
    val restSeconds: Int = 90,
    val targetRepsMin: Int? = null,
    val targetRepsMax: Int? = null,
    val notes: String = "",
    val sets: List<Serie> = emptyList(),
)

@Serializable
data class TreinoAoVivo(
    val id: String,
    val routineId: String? = null,
    val title: String,
    val logDate: String,
    val startedAt: String,
    val notes: String = "",
    val exercises: List<ExercicioAoVivo> = emptyList(),
) {
    val seriesFeitas: Int get() = exercises.sumOf { ex -> ex.sets.count { it.completed } }
}

@Serializable
data class SerieFeita(
    val id: String,
    val setNumber: Int,
    val setType: String = "working",
    val weightKg: Double? = null,
    val reps: Int? = null,
    val durationSec: Int? = null,
    val distanceM: Double? = null,
    val rpe: Double? = null,
    val est1rmKg: Double? = null,
    val isPr: Boolean = false,
)

@Serializable
data class ExercicioDoTreino(
    val id: String,
    val exerciseId: String,
    val exerciseNamePt: String,
    val muscleGroup: String,
    val equipment: String,
    val trackingMode: String = "weight_reps",
    val mediaUrl: String? = null,
    val posterUrl: String? = null,
    val position: Int = 0,
    val supersetGroup: Int? = null,
    val restSeconds: Int = 90,
    val notes: String? = null,
    val sets: List<SerieFeita> = emptyList(),
)

@Serializable
data class Treino(
    val id: String,
    val routineId: String? = null,
    val exerciseLogId: String? = null,
    val title: String,
    val logDate: String,
    val startedAt: String,
    val finishedAt: String? = null,
    val durationSec: Int = 0,
    val totalVolumeKg: Double = 0.0,
    val totalSets: Int = 0,
    val kcalBurned: Int = 0,
    val prCount: Int = 0,
    val notes: String? = null,
    val exercises: List<ExercicioDoTreino> = emptyList(),
)

@Serializable
data class Recorde(
    val exerciseId: String,
    val exerciseNamePt: String,
    val kind: String = "",
    val valueLabel: String = "",
    val weightKg: Double? = null,
    val reps: Int? = null,
    val est1rmKg: Double? = null,
)

@Serializable
data class TreinoConcluido(
    val session: Treino,
    val prs: List<Recorde> = emptyList(),
    val diaryExerciseLogId: String? = null,
    val kcalBurned: Int = 0,
)

@Serializable
data class VolumeMuscular(val muscleGroup: String, val weeklySets: Double = 0.0, val totalSets: Int = 0)

@Serializable
data class ExercicioAcompanhado(
    val exerciseId: String,
    val namePt: String,
    val muscleGroup: String = "",
    val best1rmKg: Double? = null,
    val sessionsCount: Int = 0,
)

@Serializable
data class PontoDeForca(
    val date: String,
    val maxWeightKg: Double = 0.0,
    val est1rmKg: Double = 0.0,
    val volumeKg: Double = 0.0,
)

@Serializable
data class RecordeRecente(
    val date: String,
    val exerciseId: String,
    val exerciseNamePt: String,
    val weightKg: Double = 0.0,
    val reps: Int = 0,
    val est1rmKg: Double = 0.0,
)

@Serializable
data class ResumoForca(
    val rangeDays: Int = 30,
    val totalSessions: Int = 0,
    val totalVolumeKg: Double = 0.0,
    val totalWorkingSets: Int = 0,
    val totalPrs: Int = 0,
    val muscleVolume: List<VolumeMuscular> = emptyList(),
    val trackedExercises: List<ExercicioAcompanhado> = emptyList(),
    val selectedExerciseId: String? = null,
    val progression: List<PontoDeForca> = emptyList(),
    val recentPrs: List<RecordeRecente> = emptyList(),
)

/* Primeira configuração -------------------------------------------------------------------------- */

/** Respostas ainda não enviadas. Os números ficam como a pessoa digitou. */
@Serializable
data class Respostas(
    val name: String = "",
    val birth: String = "",
    val sex: String = "",
    val height: String = "",
    val weight: String = "",
    val goal: String = "",
    val target: String = "",
    val routine: String = "",
    val days: Int? = null,
    val level: String = "",
    val minutes: Int = 45,
    val place: String = "",
    val equipment: List<String> = emptyList(),
    val accessories: List<String> = emptyList(),
    val passo: Int = 0,
)
