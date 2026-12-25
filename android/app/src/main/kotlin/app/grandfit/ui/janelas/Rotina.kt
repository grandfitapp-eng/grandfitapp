package app.grandfit.ui.janelas

import android.Manifest
import android.content.Intent
import android.os.Build
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts.RequestPermission
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import app.grandfit.dados.Lembrete
import app.grandfit.dados.arredondar
import app.grandfit.estado.Entrar
import app.grandfit.estado.Janela
import app.grandfit.sistema.Avisos
import app.grandfit.ui.Barra
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.Campo
import app.grandfit.ui.Chave
import app.grandfit.ui.Divisa
import app.grandfit.ui.Entrando
import app.grandfit.ui.Filtro
import app.grandfit.ui.Folha
import app.grandfit.ui.Icones
import app.grandfit.ui.LadoALado
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.Quadro
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Texto
import app.grandfit.ui.cores
import app.grandfit.ui.fecharEsta
import app.grandfit.ui.grupo

private val DIAS_DO_LEMBRETE = listOf("all" to "Todos", "weekdays" to "Seg–Sex", "weekends" to "Sáb–Dom")

private fun nomeDosDias(quais: String) = when (quais) {
    "weekdays" -> "Seg a sex"
    "weekends" -> "Sáb e dom"
    else -> "Todos os dias"
}

/** Lembretes de refeição. O próprio celular avisa, mesmo sem internet. */
@Composable
fun Lembretes() {
    val loja = LocalLoja.current
    val lembretes = loja.lembretes
    val c = cores
    val context = LocalContext.current
    val fechar = fecharEsta()
    var nome by remember { mutableStateOf("") }
    var hora by remember { mutableStateOf("12:30") }
    var dias by remember { mutableStateOf("all") }
    var negado by remember { mutableStateOf(false) }
    val pedir = rememberLauncherForActivityResult(RequestPermission()) { sim ->
        negado = !sim
        if (sim) loja.fazer { lembretes.ligar() }
    }
    fun ligar() {
        when {
            Avisos.permitidos(context) -> loja.fazer { lembretes.ligar() }
            negado || Build.VERSION.SDK_INT < 33 -> context.startActivity(
                Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName),
            )
            else -> pedir.launch(Manifest.permission.POST_NOTIFICATIONS)
        }
    }

    Folha("Lembretes de refeição", "Rotina configurável para não esquecer seus registros") {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            if (lembretes.lista.isNotEmpty()) {
                Column(Modifier.fillMaxWidth().grupo()) {
                    lembretes.lista.forEachIndexed { i, l ->
                        if (i > 0) Divisa()
                        key(l.id) { LinhaDoLembrete(l) }
                    }
                }
            }
            Column(Modifier.fillMaxWidth().grupo().padding(14.dp), Arrangement.spacedBy(12.dp)) {
                Texto("Novo lembrete", 13.5f, peso = 600)
                LadoALado(espaco = 8.dp, entreLinhas = 8.dp, fatia = 0.296f) {
                    Campo(nome, { nome = it }, "Nome do lembrete", Modifier.fillMaxWidth(), "Ex.: Café da manhã, Água", limite = 40, tamanho = 15f, altura = 44.dp, raio = 12, fundo = c.bgCanvas)
                    CampoHora("Horário do lembrete", hora, Modifier.fillMaxWidth()) { hora = it }
                }
                Segmentos(DIAS_DO_LEMBRETE, dias, "Frequência de dias do lembrete") { dias = it }
                BotaoCalmo("Adicionar lembrete", fundo = c.accent, cor = c.onAccent, altura = 44.dp, raio = 12, ligado = nome.isNotBlank()) {
                    val novo = nome
                    nome = ""
                    loja.fazer { lembretes.adicionar(novo, hora, dias) }
                }
            }
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                if (!loja.temConta) {
                    BotaoCalmo("Entrar para receber alertas", icone = Icones.bellDuotone, altura = 44.dp, tamanho = 13.5f) {
                        fechar()
                        loja.nav.abrir(Janela.Conta(Entrar.Senha))
                    }
                } else if (lembretes.ligados) {
                    BotaoCalmo("Desativar notificações neste aparelho", icone = Icones.bellDuotone, altura = 44.dp, tamanho = 13.5f) {
                        lembretes.desligar()
                        loja.avisar("Notificações desativadas neste aparelho", 2800)
                    }
                } else {
                    BotaoCalmo(if (negado) "Abrir ajustes do celular" else "Ativar notificações neste aparelho", icone = Icones.bellDuotone, altura = 44.dp, tamanho = 13.5f, aoTocar = ::ligar)
                }
                Texto(
                    when {
                        !loja.temConta -> "Os lembretes ficam salvos na sua conta. Entre para receber neste aparelho."
                        lembretes.ligados -> "Você recebe os lembretes ligados acima mesmo com o app fechado."
                        negado -> "As notificações do GrandFit estão bloqueadas. Libere nos ajustes do celular."
                        else -> "Ative para receber os lembretes mesmo com o app fechado."
                    },
                    12.5f, Modifier.padding(horizontal = 4.dp), cor = c.inkSecondary, altura = MEDIA,
                )
            }
        }
    }
}

@Composable
private fun LinhaDoLembrete(l: Lembrete) {
    val loja = LocalLoja.current
    val c = cores
    Row(
        Modifier.fillMaxWidth().alpha(if (l.enabled) 1f else 0.68f).padding(start = 16.dp, end = 8.dp, top = 8.dp, bottom = 8.dp),
        Arrangement.spacedBy(4.dp), Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f).semantics(true) { }) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Texto(l.mealName, 15f, Modifier.weight(1f, false).alignByBaseline(), peso = 600)
                Texto(l.timeHhmm, 14f, Modifier.alignByBaseline(), peso = 700, cor = c.accent)
            }
            Texto(nomeDosDias(l.daysMask), 12f, cor = c.inkSecondary)
        }
        Chave(l.enabled, "Ativar lembrete ${l.mealName}") { loja.fazer { loja.lembretes.alternar(l) } }
        BotaoIcone(Icones.trashDuotone, "Excluir lembrete ${l.mealName}", cor = c.inkTertiary) { loja.fazer { loja.lembretes.remover(l) } }
    }
}

private val TIPOS = listOf("all" to "Todos", "sequencia" to "Sequência", "diario" to "Diário", "peso" to "Peso", "rotina" to "Rotina")

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun Conquistas() {
    val todas = LocalLoja.current.progresso.conquistas
    val c = cores
    var tipo by remember { mutableStateOf("all") }
    val feitas = todas.count { it.achieved }
    val parte = if (todas.isEmpty()) 0f else feitas / todas.size.toFloat()
    Folha("Marcos de consistência", "$feitas de ${todas.size} conquistados") {
        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Column(Modifier.fillMaxWidth().grupo().padding(14.dp), Arrangement.spacedBy(8.dp)) {
                Row {
                    Texto("Evolução geral", 12.5f, Modifier.weight(1f), peso = 600)
                    Texto("${arredondar(parte * 100.0)}%", 12.5f, peso = 700, cor = c.accent)
                }
                Barra(parte, c.signalExercise, altura = 8.dp)
            }
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                for ((id, nome) in TIPOS) Filtro(nome, tipo == id) { tipo = id }
            }
            key(tipo) {
                Entrando {
                    Column(Modifier.fillMaxWidth().grupo()) {
                        todas.filter { tipo == "all" || it.category == tipo }.forEachIndexed { i, m ->
                            if (i > 0) Divisa()
                            Row(Modifier.padding(horizontal = 16.dp, vertical = 14.dp).semantics(true) { }, Arrangement.spacedBy(12.dp)) {
                                Quadro(
                                    if (m.achieved) Icones.trophyDuotone else Icones.medalDuotone,
                                    if (m.achieved) c.signalFireSoft else c.bgWell, if (m.achieved) c.signalFire else c.inkTertiary, 40, tamanho = 20,
                                )
                                Column(Modifier.weight(1f), Arrangement.spacedBy(6.dp)) {
                                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        Texto(m.title, 14.5f, Modifier.weight(1f), peso = 600)
                                        Texto(if (m.achieved) "Conquistado" else "${m.progress}/${m.target}", 12f, peso = 600, cor = if (m.achieved) c.signalExercise else c.inkTertiary)
                                    }
                                    Texto(m.subtitle, 12.5f, cor = c.inkSecondary, altura = MEDIA)
                                    Barra(if (m.target > 0) m.progress / m.target.toFloat() else 0f, if (m.achieved) c.signalExercise else c.accent)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
