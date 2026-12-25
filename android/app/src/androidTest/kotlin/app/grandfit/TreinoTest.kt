package app.grandfit

import app.grandfit.dados.Treino
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class TreinoTest : NaTela() {
    @Test
    fun fichaProntaAteOResumo() {
        contaNova()
        aba("Treino")
        conferir("treino")
        tocar("Adicionar modelo", true)
        esperar("ficha importada") { loja.treino.fichas.isNotEmpty() }
        val ficha = loja.treino.fichas.first()
        tocar("Iniciar ${ficha.name}")
        ver("Finalizar")
        val exercicio = loja.treino.aoVivo!!.exercises.first()
        val nome = exercicio.exercise.namePt
        fazer { loja.treino.mudarSerie(0, 0) { it.copy(weightKg = 40.0, reps = 10) } }
        tocar("Concluir série 1 de $nome")
        ver("Descanso")
        conferir("treino-ao-vivo")
        tocar("Minimizar treino")
        tocar("Retomar treino", true)
        tocar("Finalizar", true)
        ver("Treino concluído")
        conferir("treino-resumo")
        fecharTudo()
        tudoEnviado()
        val feitos = fazer { loja.api.ler<List<Treino>>("/workouts/sessions?limit=5") }
        assertEquals(1, feitos.size)
        assertEquals(400.0, feitos.first().totalVolumeKg, 0.01)
        aba("Treino")
        tocar("Ver histórico")
        conferir("treino-historico")
        fecharTudo()
        aba("Progresso")
        tocar("Força")
        ver("Evolução de força (1RM)")
        conferir("progresso-forca-com-treino")
        semTextoCortado()
    }

    @Test
    fun gerarTreino() {
        contaNova()
        aba("Treino")
        tocar("Gerar treino")
        ver("O que você quer treinar?")
        esperar("catálogo dos exercícios", 40_000) { loja.treino.catalogo != null }
        tocar("Peito")
        tocar("Tríceps")
        tocar("Halteres")
        conferir("gerador-escolhas")
        tocar("Gerar treino")
        if (loja.treino.preferencias.trainingLevel == null) {
            ver("Conte a sua experiência.")
            tocar("Iniciante", true)
            tocar("Gerar treino")
        }
        ver("Começar agora")
        conferir("gerador-treino")
        tocar("Salvar como ficha")
        tocar("Salvar ficha")
        esperar("ficha salva") { loja.treino.fichas.isNotEmpty() }
        fecharTudo()
        tudoEnviado()
        fazer("buscar as fichas") { loja.sincronizar() }
        assertTrue(loja.treino.fichas.isNotEmpty())
        semTextoCortado()
    }

    @Test
    fun montarFicha() {
        contaNova()
        aba("Treino")
        tocar("Montar ficha")
        escrever("Nome da ficha", "Treino de pernas e panturrilhas da semana inteira")
        tocar("Escolher exercícios")
        conferir("biblioteca")
        escrever("Buscar exercícios", "agachamento")
        esperar("busca de exercícios") { !loja.treino.buscando }
        tocar("Selecionar", true)
        ver("Exercícios (1)")
        conferir("editar-ficha")
        tocar("Salvar ficha")
        esperar("ficha salva") { loja.treino.fichas.size == 1 && loja.nav.tela == null }
        conferir("treino-com-ficha")
        semTextoCortado()
    }
}
