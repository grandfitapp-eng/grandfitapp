package app.grandfit

import app.grandfit.dados.Diario
import app.grandfit.dados.Perfil
import app.grandfit.dados.Resumo
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.FixMethodOrder
import org.junit.Test
import org.junit.runners.MethodSorters

/** Do aplicativo recém-instalado até o primeiro dia registrado, só pela tela. */
@FixMethodOrder(MethodSorters.NAME_ASCENDING)
class PrimeiroUsoTest : NaTela() {
    @Test
    fun a_semConta() {
        ver("Com uma conta, você ganha")
        semAba("Dieta", "Corpo", "Comunidade")
        semRepeticao("Treino", "Perfil")
        conferir("sem-conta-perfil")
        tocar("Simular IMC e calorias", true)
        tocar("Feminino")
        escrever("Idade", "29")
        escrever("Altura (cm)", "165")
        escrever("Peso (kg)", "68,5")
        ver("IMC")
        conferir("sem-conta-simulacao")
        tocar("Fechar")
        aba("Treino")
        ver("Comece sua rotina de treino")
        naoVer("Outra atividade") // só soma no dia da Dieta, que precisa de conta
        conferir("sem-conta-treino")
        tocar("Evolução")
        ver("Nenhum treino de força")
        tocar("Hoje")
        tocar("Iniciar treino livre")
        ver("Treino livre pronto para começar")
        tocar("Adicionar exercício")
        escrever("Buscar exercícios", "agachamento")
        tocar("Selecionar", true)
        ver("Concluir série 1")
        conferir("sem-conta-ao-vivo")
        tocar("Descartar treino")
        tocar("Descartar")
        semTextoCortado()
    }

    @Test
    fun b_criarContaEPlano() {
        aba("Perfil")
        tocar("Criar conta")
        escrever("Seu nome", "Marina")
        escrever("E-mail", "marina-${System.nanoTime()}@exemplo.com")
        escrever("Senha (mínimo 8 caracteres)", SENHA)
        conferir("criar-conta")
        tocar("Criar conta e continuar")
        ver("Digite o código de 6 dígitos", 40_000)
        conferir("confirmar-email")
        tocar("Confirmar depois")
        ver("Passo 1 de")
        digitar("Data de nascimento", "22081994")
        ver("22/08/1994")
        tocar("Feminino")
        conferir("plano-1-sobre")
        tocar("Continuar")
        escrever("Altura (cm)", "165")
        escrever("Peso (kg)", "68,5")
        conferir("plano-2-corpo")
        tocar("Continuar")
        tocar("Perder peso", true)
        conferir("plano-3-objetivo")
        tocar("Continuar")
        escrever("Peso desejado (kg)", "62")
        conferir("plano-4-peso")
        tocar("Continuar")
        tocar("Quase sempre sentado", true)
        conferir("plano-5-rotina")
        tocar("Continuar")
        tocar("3")
        conferir("plano-6-dias")
        tocar("Continuar")
        ver("Sua experiência")
        tocar("Iniciante", true)
        conferir("plano-7-experiencia")
        tocar("Continuar")
        tocar("Academia completa", true)
        conferir("plano-8-lugar")
        tocar("Continuar")
        ver("Seu plano está pronto")
        conferir("plano-9-resultado")
        tocar("Salvar e começar")
        ver("Refeições")
        tudoEnviado()
        val salvo = fazer { loja.api.ler<Perfil>("/profile") }
        assertTrue(salvo.onboardingCompleted)
        assertEquals(62.0, salvo.targetWeightKg!!, 0.01)
        assertEquals(3, salvo.trainingDaysPerWeek)
        assertEquals("1994-08-22", salvo.birthDate)
        semTextoCortado()
    }

    @Test
    fun c_primeiroDia() {
        aba("Dieta")
        conferir("dieta-vazia")
        naoVer("Outra atividade")
        semRepeticao("Dieta", "Treino", "Corpo", "Comunidade", "Perfil")
        aba("Dieta")
        tocar("Adicionar alimento em Almoço")
        escrever("Buscar alimento ou marca", "arroz")
        ver("Resultados para \"arroz\"")
        esperar("resultados da busca") { loja.alimentos.resultados.any { "arroz" in it.name.lowercase() } && !loja.alimentos.buscando }
        conferir("busca")
        val arroz = loja.alimentos.resultados.first()
        tela.runOnUiThread { loja.nav.abrir(app.grandfit.estado.Janela.Porcao(arroz)) }
        ver("Total da porção")
        conferir("porcao")
        tocar("Adicionar em Almoço")
        esperar("alimento no diário") { loja.diario.hoje.consumedKcal > 0 }
        fecharTudo()
        tocar("Abrir Almoço", true)
        ver(arroz.name)
        conferir("refeicao")
        fecharTudo()

        tocar("Abrir detalhes de hidratação")
        tocar("+500 ml")
        conferir("agua")
        fecharTudo()
        conferir("dieta-cheia")
        tocar("Evolução")
        ver("Aderência calórica")
        conferir("dieta-evolucao")
        tocar("7 dias")
        ver("Distribuição de macros")

        aba("Treino")
        tocar("Outra atividade", true)
        val hoje = loja.diario.dia
        tocar("Dia anterior")
        esperar("dia anterior") { loja.diario.dia == hoje.minusDays(1) }
        ver("kcal gastas neste dia")
        tocar("Próximo dia")
        esperar("voltar para hoje") { loja.diario.dia == hoje }
        desligado("Próximo dia")
        conferir("outra-atividade")
        tocar("Registrar atividade")
        esperar("atividade no dia") { loja.diario.hoje.exercises.isNotEmpty() }
        fecharTudo()
        ver("kcal gastas hoje")
        conferir("treino-com-atividade")

        aba("Corpo")
        tocar("Registrar peso")
        escrever("Peso (kg)", "68,1")
        conferir("registrar-peso")
        tocar("Salvar registro")
        naoVer("Salvar registro")
        tudoEnviado()
        val dia = fazer { loja.api.ler<Diario>("/diary?date=${loja.diario.dia}") }
        assertEquals(loja.diario.hoje.consumedKcal, dia.consumedKcal, 0.5)
        assertEquals(500, dia.waterMl)
        assertEquals(1, dia.exercises.size)
        val resumo = fazer { loja.api.ler<Resumo>("/analytics/summary?range=30d") }
        assertEquals(68.1, resumo.currentWeightKg, 0.01)

        ver("Histórico de pesagens")
        conferir("corpo")
        tocar("Marcos de consistência", true)
        conferir("conquistas")
        fecharTudo()
        semTextoCortado()
    }

    @Test
    fun d_cadastrarEPublicar() {
        aba("Dieta")
        tocar("Adicionar alimento em Lanches")
        tocar("Criar alimento")
        tocar("Salvar e adicionar")
        ver("Informe o nome do alimento.")
        escrever("Nome do alimento", "Pão de queijo da casa")
        escrever("Porção", "1 unidade")
        escrever("Peso da porção em g", "50")
        escrever("Calorias (kcal)", "160")
        escrever("Proteína (g)", "3,5")
        escrever("Carboidratos (g)", "18")
        escrever("Gorduras (g)", "8")
        conferir("cadastrar-alimento")
        tocar("Salvar e adicionar")
        esperar("voltar ao diário") { loja.nav.tela == null }
        assertTrue(loja.diario.hoje.meals.flatMap { it.entries }.any { it.foodName == "Pão de queijo da casa" && it.kcal == 160.0 })

        tocar("Adicionar alimento em Lanches")
        tocar("Criar alimento")
        tocar("Receita / Combo")
        escrever("Nome da receita", "Lanche da tarde")
        escrever("Buscar ingrediente", "Pão de queijo")
        tocar("Adicionar Pão de queijo da casa")
        conferir("cadastrar-receita")
        tocar("Salvar e adicionar")
        esperar("voltar ao diário") { loja.nav.tela == null }

        aba("Comunidade")
        tocar("Nova publicação ou foto de refeição")
        desligado("Publicar")
        escrever("Legenda da publicação", "Primeiro lanche com receita própria")
        tocar("Privado")
        conferir("publicar")
        tocar("Publicar")
        ver("Primeiro lanche com receita própria")
        conferir("comunidade-feed")
        tocar("Meu Jornal")
        conferir("comunidade-jornal")
        tocar("Álbum")
        conferir("comunidade-album")
        tocar("Encontrar pessoas")
        conferir("comunidade-pessoas")
        fecharTudo()
        tudoEnviado()
        fazer("buscar a comunidade") { loja.comunidade.buscar("all") }
        assertTrue(loja.comunidade.feed.any { it.caption == "Primeiro lanche com receita própria" })
        assertFalse(loja.alimentos.receitas.isEmpty())
        semTextoCortado()
    }

    @Test
    fun e_sairEEntrarDeNovo() {
        val email = loja.conta!!.email
        val antes = loja.diario.hoje.consumedKcal
        aba("Perfil")
        conferir("perfil")
        tocar("Sair da conta")
        esperar("sair") { !loja.temConta }
        ver("Entre na sua conta")
        conferir("perfil-ao-sair")
        tocar("Entrar")
        escrever("E-mail", email)
        escrever("Senha", SENHA)
        tocar("Entrar")
        esperar("entrar", 40_000) { loja.temConta && !loja.sincronizando }
        ver("Refeições") // quem entra pelo Perfil começa pela Dieta
        assertEquals("os registros voltam do servidor", antes, loja.diario.hoje.consumedKcal, 0.5)
        semTextoCortado()
    }
}
