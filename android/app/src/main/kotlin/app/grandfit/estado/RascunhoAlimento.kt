package app.grandfit.estado

import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.grandfit.dados.Alimento
import app.grandfit.dados.lerNumero
import app.grandfit.dados.paraCampo

/** Um ingrediente da receita, com o peso como foi digitado. */
@Stable
class Ingrediente(val alimento: Alimento) {
    var gramas by mutableStateOf(paraCampo(alimento.servings.firstOrNull()?.amountInBase ?: 100.0))
}

/** O que está sendo escrito em "Cadastrar". Vive na tela, para sobreviver à ida ao leitor de código. */
@Stable
class RascunhoAlimento(codigo: String = "", receita: Boolean = false) {
    var receita by mutableStateOf(receita)
    var nome by mutableStateOf("")
    var marca by mutableStateOf("")
    var codigo by mutableStateOf(codigo)
    var unidade by mutableStateOf("g")
    var medida by mutableStateOf("1 porção")
    var gramas by mutableStateOf("100")
    var kcal by mutableStateOf("")
    var proteina by mutableStateOf("")
    var carbo by mutableStateOf("")
    var gordura by mutableStateOf("")
    var compartilhar by mutableStateOf(false)

    var combo by mutableStateOf(false)
    var nomeDaReceita by mutableStateOf("")
    var rende by mutableStateOf("2")
    val ingredientes = mutableStateListOf<Ingrediente>()

    /** Kcal, proteína, carboidrato e gordura por porção, ou do combo inteiro. */
    fun totais(): List<Double> {
        val divide = if (combo) 1.0 else (lerNumero(rende) ?: 1.0).coerceAtLeast(0.5)
        fun soma(de: (Alimento) -> Double) = ingredientes.sumOf { de(it.alimento) * (lerNumero(it.gramas) ?: 0.0) / 100 } / divide
        return listOf(soma { it.kcalPer100 }, soma { it.proteinPer100 }, soma { it.carbsPer100 }, soma { it.fatPer100 })
    }

    /** O motivo de ainda não dar para salvar, ou nulo. */
    fun problema(): String? = when {
        !receita && nome.isBlank() -> "Informe o nome do alimento."
        !receita && (lerNumero(gramas) ?: 0.0) <= 0 -> "Informe o peso da porção maior que zero."
        !receita && listOf(kcal, proteina, carbo, gordura).any { it.isNotBlank() && lerNumero(it) == null } -> "Confira os números: use só algarismos e vírgula."
        !receita && lerNumero(gramas)!! > 5000 -> "O peso da porção vai até 5.000 $unidade."
        !receita && codigo.isNotBlank() && !codigo.trim().matches(Regex("\\d{8,14}")) -> "O código de barras tem de 8 a 14 números."
        !receita -> null
        nomeDaReceita.isBlank() -> "Informe o nome da receita ou combo."
        ingredientes.isEmpty() -> "Adicione pelo menos um ingrediente."
        ingredientes.size > 40 -> "Uma receita pode ter até 40 ingredientes."
        ingredientes.any { (lerNumero(it.gramas) ?: 0.0).let { g -> g <= 0 || g > 10_000 } } -> "Informe o peso de cada ingrediente, até 10.000 g."
        !combo && (lerNumero(rende) ?: 0.0).let { it < 0.5 || it > 50 } -> "Informe quantas porções a receita rende, de 1 a 50."
        else -> null
    }
}
