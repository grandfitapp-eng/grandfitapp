package app.grandfit

import org.junit.Assert.assertEquals
import org.junit.Test
import java.io.File

/** Cada mensagem tem um lugar só. Vale a mesma regra do app do navegador (`frontend/unit/repeticao.test.ts`). */
class RepeticaoTest {
    private val telas = File("src/main/kotlin/app/grandfit/ui").walk().filter { it.extension == "kt" }
        .associate { it.name to it.readText().replace(Regex("""/\*[\s\S]*?\*/"""), "") }

    /** O mesmo erro do mesmo campo, em formulários diferentes, precisa ter as mesmas palavras. */
    private val permitidas = setOf(
        "Informe a altura em centímetros, como 176.",
        "Informe o peso em quilos, como 78,4.",
        "Digite os 6 dígitos enviados para o seu e-mail.",
    )

    @Test
    fun conviteParaCriarContaEmUmLugarSo() {
        check(telas.size > 20)
        assertEquals(setOf("Perfil.kt"), telas.filterValues { Regex("""(?m)^\s+Convite\(""").containsMatchIn(it) }.keys)
        assertEquals(emptySet<String>(), telas.filterValues { Regex("Cri(e|ar) (sua|uma) conta para").containsMatchIn(it) }.keys)
    }

    @Test
    fun nenhumaFraseEmDuasTelas() {
        val lugares = mutableMapOf<String, MutableSet<String>>()
        for ((arquivo, codigo) in telas) for (m in Regex(""""([^"\n]+)"""").findAll(codigo)) {
            val frase = m.groupValues[1].trim()
            if (frase.split(' ').size >= 6 && frase.first().isUpperCase()) lugares.getOrPut(frase) { mutableSetOf() } += arquivo
        }
        assertEquals(emptyMap<String, Set<String>>(), lugares.filter { it.value.size > 1 && it.key !in permitidas })
    }
}
