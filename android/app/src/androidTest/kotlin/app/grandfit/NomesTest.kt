package app.grandfit

import app.grandfit.dados.arredondar
import app.grandfit.estado.Entrar
import app.grandfit.estado.Janela
import app.grandfit.estado.PublicacaoNova
import app.grandfit.estado.Tela
import org.junit.Test

/** Nomes compridos em todas as telas e janelas, no claro e no escuro: nada pode ficar cortado. */
class NomesTest : NaTela() {
    private val comprido = "Hambúrguer artesanal de grão-de-bico com queijo coalho e molho especial"

    @Test
    fun nomesCompridosNuncaCortados() {
        contaNova("Maria Aparecida dos Santos Albuquerque Cavalcanti")
        fazer("preparar o dia") {
            loja.diario.dia // garante o dia aberto
            loja.alimentos.criarAlimento(comprido, "Cozinha da Vovó Aparecida", "7891000100103", "g", "1 unidade grande", 180.0, 1450.0, 32.5, 120.0, 60.0, false, loja.diario.hoje.refeicoes.first().id)
            loja.diario.renomearRefeicao(loja.diario.hoje.refeicoes.first().id, "Lanche da tarde depois da caminhada")
            loja.diario.beber(1250)
            loja.diario.registrarExercicio("Musculação intensa com circuito e corrida intervalada na esteira", null, null, 1250)
            loja.comunidade.publicar(PublicacaoNova("meal", "Experimentando $comprido", "Lanche da tarde depois da caminhada", 1450, 132.5, null, "public"))
            loja.treino.adicionarModelo(loja.treino.modelos.first())
        }
        for (tema in listOf("light", "dark")) {
            tela.runOnUiThread { loja.mudarTema(tema) }
            for (nome in listOf("Dieta", "Treino", "Corpo", "Comunidade", "Perfil")) {
                aba(nome)
                conferir("$tema-${nome.lowercase()}")
                if (nome == "Dieta" || nome == "Treino") {
                    tocar("Evolução")
                    conferir("$tema-${nome.lowercase()}-evolucao")
                }
            }
        }
        val alimento = loja.alimentos.ingredientes(comprido).first()
        val refeicao = loja.diario.hoje.refeicoes.first()
        aba("Dieta")
        val janelas = mapOf(
            "refeicao" to Janela.Refeicao(refeicao.id), "organizar" to Janela.OrganizarRefeicoes, "renomear" to Janela.RenomearRefeicao(refeicao.id),
            "porcao" to Janela.Porcao(alimento), "erro" to Janela.AvisarErro(alimento), "agua" to Janela.Agua, "atividade" to Janela.Atividade,
            "peso" to Janela.Peso, "metas" to Janela.Metas, "dados" to Janela.MeusDados, "lembretes" to Janela.Lembretes, "conquistas" to Janela.Conquistas,
            "seguranca" to Janela.Seguranca, "privacidade" to Janela.Privacidade, "simulacao" to Janela.Simulacao, "preferencias" to Janela.PreferenciasTreino,
            "criar-exercicio" to Janela.CriarExercicio, "anilhas" to Janela.Anilhas(142.5), "publicar" to Janela.Publicar(), "pessoas" to Janela.Pessoas,
            "comentarios" to Janela.Comentarios(loja.comunidade.feed.first()), "opcoes" to Janela.OpcoesDaPublicacao(loja.comunidade.feed.first()),
            "confirmar-email" to Janela.Conta(Entrar.ConfirmarEmail), "esqueci" to Janela.Conta(Entrar.Esqueci),
        )
        for ((nome, janela) in janelas) {
            tela.runOnUiThread { loja.nav.abrir(janela) }
            conferir("janela-$nome")
            fecharTudo()
        }
        tela.runOnUiThread { loja.treino.abrirDetalhe(loja.treino.fichas.first().exercises.first().exercise) }
        conferir("janela-exercicio")
        fecharTudo()
        val telas = mapOf(
            "busca" to Tela.Busca(refeicao.id), "criar" to Tela.Criar(), "criar-receita" to Tela.Criar(app.grandfit.estado.RascunhoAlimento(receita = true)),
            "biblioteca" to Tela.Biblioteca(), "historico" to Tela.Historico, "editar-ficha" to Tela.EditarFicha(app.grandfit.estado.RascunhoFicha(loja.treino.fichas.first())),
        )
        for ((nome, t) in telas) {
            tela.runOnUiThread {
                loja.diario.mirar(refeicao.id)
                loja.nav.abrir(t)
            }
            conferir("tela-$nome")
            fecharTudo()
        }
        fazer { loja.treino.comecarFicha(loja.treino.fichas.first()) }
        conferir("tela-ao-vivo")
        fazer { loja.treino.descartar() }
        tela.runOnUiThread { loja.mudarTema("light") }
        check(arredondar(loja.diario.hoje.consumedKcal) == 1450)
        semTextoCortado()
    }
}
