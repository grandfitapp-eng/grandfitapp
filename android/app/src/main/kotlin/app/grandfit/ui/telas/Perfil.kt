package app.grandfit.ui.telas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import app.grandfit.dados.arredondar
import app.grandfit.dados.decimal
import app.grandfit.dados.inteiro
import app.grandfit.dados.quantos
import app.grandfit.estado.Janela
import app.grandfit.ui.Divisa
import app.grandfit.ui.Icone
import app.grandfit.ui.Icones
import app.grandfit.ui.JUSTA
import app.grandfit.ui.LadoALado
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.Pagina
import app.grandfit.ui.Pilula
import app.grandfit.ui.Quadro
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.TituloDaTela
import app.grandfit.ui.cores
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.janelas.Nutrientes
import app.grandfit.ui.toque

/** Quem eu sou, minha meta e as configurações. */
@Composable
fun Perfil() = Pagina {
    val loja = LocalLoja.current
    val c = cores
    TituloDaTela("Perfil")
    if (!loja.temConta) {
        Convite(
            Icones.userDuotone, "Crie sua conta para montar seu plano",
            "Sua meta e tudo o que você registrar ficam salvos, mesmo se trocar de celular.",
        )
        Column(Modifier.fillMaxWidth().grupo()) {
            Aparencia()
            Divisa()
            Dados()
        }
        return@Pagina
    }
    QuemSou()
    MetaDiaria()
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Titulo("Configurações", 13.5f, Modifier.padding(horizontal = 8.dp))
        Column(Modifier.fillMaxWidth().grupo()) {
            val ligados = loja.lembretes.lista.count { it.enabled }
            val falta = loja.conta?.emailVerified == false
            Ajuste(
                Icones.bellDuotone, c.mealBreakfast, c.mealBreakfastSoft, "Lembretes",
                if (!loja.lembretes.ligados || ligados == 0) "Desligados" else quantos(ligados, "ativo", "ativos"),
            ) { loja.nav.abrir(Janela.Lembretes) }
            Divisa()
            Aparencia()
            Divisa()
            Ajuste(Icones.lockKeyDuotone, c.accent, c.accentSoft, "Conta e segurança", if (falta) "Confirmar e-mail" else "", falta) { loja.nav.abrir(Janela.Seguranca) }
            Divisa()
            Dados()
        }
    }
    Rodape()
}

@Composable
private fun QuemSou() {
    val loja = LocalLoja.current
    val c = cores
    val p = loja.perfil
    Row(
        Modifier.fillMaxWidth().toque { loja.nav.abrir(Janela.MeusDados) }.grupo().padding(16.dp),
        Arrangement.spacedBy(14.dp), Alignment.CenterVertically,
    ) {
        Box(Modifier.size(48.dp).fundo(c.accentSoft, CircleShape), Alignment.Center) { Texto(iniciais(p.displayName), 16f, peso = 700, cor = c.accent) }
        LadoALado(Modifier.weight(1f), 14.dp, 8.dp) {
            Column {
                Texto(p.displayName, 16.5f, peso = 700)
                Texto("${decimal(p.currentWeightKg)} kg, ${arredondar(p.heightCm)} cm", 13f, Modifier.padding(top = 2.dp), cor = c.inkSecondary)
            }
            Texto("Meus dados", 13.5f, peso = 600, cor = c.accent)
        }
        Simbolo(Icones.caretRightBold, 13, c.inkTertiary)
    }
}

fun iniciais(nome: String): String =
    nome.trim().split(Regex("\\s+")).filter { it.isNotEmpty() }.take(2).joinToString("") { it.first().uppercase() }.ifEmpty { "GF" }

@Composable
private fun MetaDiaria() {
    val loja = LocalLoja.current
    val c = cores
    val p = loja.perfil
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Titulo("Meta diária", 16f, Modifier.weight(1f))
            Pilula("Editar", fundo = c.accentSoft, cor = c.accent, lados = 16.dp, rotulo = "Editar meta diária") { loja.nav.abrir(Janela.Metas) }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            Texto(inteiro(p.dailyKcalTarget), 34f, Modifier.alignByBaseline(), peso = 700, altura = JUSTA, espaco = -0.03f)
            Texto("kcal por dia", 13.5f, Modifier.alignByBaseline(), peso = 500, cor = c.inkSecondary)
        }
        val objetivo = when (p.goalType) {
            "lose" -> "Perder peso"
            "gain" -> "Ganhar massa"
            else -> "Manter peso"
        }
        val ate = p.targetWeightKg?.takeIf { p.goalType != "maintain" }?.let { ", até ${decimal(it)} kg" }.orEmpty()
        val fim = p.weekendKcalTarget?.let { ". Fim de semana: ${inteiro(it)} kcal" }.orEmpty()
        Texto("$objetivo$ate$fim", 13f, Modifier.padding(top = 6.dp), cor = c.inkSecondary)
        Nutrientes(arredondar(p.proteinGTarget), arredondar(p.carbsGTarget), arredondar(p.fatGTarget), p.waterMlTarget)
    }
}

@Composable
private fun Ajuste(icone: Icone, cor: Color, suave: Color, nome: String, valor: String, atencao: Boolean = false, aoTocar: () -> Unit) {
    val c = cores
    Row(
        Modifier.fillMaxWidth().toque(afunda = false, aoTocar = aoTocar).heightIn(min = 54.dp).padding(horizontal = 16.dp, vertical = 8.dp),
        Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
    ) {
        Quadro(icone, suave, cor, 32, 10, 17)
        LadoALado(Modifier.weight(1f), entreLinhas = 0.dp) {
            Texto(nome, 15f, peso = 500)
            Texto(valor, 13.5f, peso = if (atencao) 600 else 400, cor = if (atencao) c.mealBreakfast else c.inkSecondary)
        }
        Simbolo(Icones.caretRightBold, 13, c.inkTertiary)
    }
}

@Composable
private fun Aparencia() {
    val loja = LocalLoja.current
    val c = cores
    Row(Modifier.fillMaxWidth().heightIn(min = 60.dp).padding(start = 16.dp, end = 12.dp, top = 6.dp, bottom = 6.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
        Quadro(Icones.moonStarsDuotone, c.mealDinnerSoft, c.mealDinner, 32, 10, 17)
        LadoALado(Modifier.weight(1f), fatia = 2.2f / 3.2f) {
            Texto("Tema", 15f, peso = 500)
            Segmentos(listOf("light" to "Claro", "dark" to "Escuro", "system" to "Auto"), loja.tema, "Escolher tema de aparência", aoMudar = loja::mudarTema)
        }
    }
}

@Composable
private fun Dados() {
    val loja = LocalLoja.current
    Ajuste(Icones.shieldCheckDuotone, cores.signalExercise, cores.signalExerciseSoft, "Privacidade e dados", "") { loja.nav.abrir(Janela.Privacidade) }
}

@Composable
private fun Rodape() {
    val loja = LocalLoja.current
    val c = cores
    val ligada = loja.internet.ligada
    val n = loja.fila.pendentes
    val situacao = when {
        !ligada -> if (n > 0) quantos(n, "item a enviar", "itens a enviar") else "Sem internet"
        loja.sincronizando -> "Sincronizando..."
        n > 0 -> quantos(n, "item a enviar", "itens a enviar")
        loja.sincronizacoes == 0 -> "Conectando..."
        else -> "Em dia"
    }
    Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp), Arrangement.SpaceBetween, Alignment.CenterVertically) {
        Row(
            Modifier.toque("Sincronização: $situacao") { loja.fazer { loja.sincronizar() } }.heightIn(min = 44.dp),
            Arrangement.spacedBy(6.dp), Alignment.CenterVertically,
        ) {
            Simbolo(if (ligada) Icones.cloudCheckDuotone else Icones.cloudSlashDuotone, 17, if (ligada) c.signalExercise else c.inkTertiary)
            Texto(situacao, 13.5f, cor = c.inkSecondary)
        }
        Pilula("Sair da conta", cor = c.signalOver, lados = 0.dp) { loja.fazer { loja.sair() } }
    }
}
