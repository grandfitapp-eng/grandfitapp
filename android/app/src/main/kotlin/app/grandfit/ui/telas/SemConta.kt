package app.grandfit.ui.telas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import app.grandfit.estado.Aba
import app.grandfit.estado.Entrar
import app.grandfit.estado.Janela
import app.grandfit.ui.Botao
import app.grandfit.ui.Divisa
import app.grandfit.ui.Icone
import app.grandfit.ui.Icones
import app.grandfit.ui.Linha
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.MEDIA
import app.grandfit.ui.Pagina
import app.grandfit.ui.Pilula
import app.grandfit.ui.Quadro
import app.grandfit.ui.SOLTA
import app.grandfit.ui.Texto
import app.grandfit.ui.Titulo
import app.grandfit.ui.TituloDaTela
import app.grandfit.ui.cores
import app.grandfit.ui.grupo

/** Diário e Progresso guardam a história da pessoa: só com conta. */
@Composable
fun SemConta(aba: Aba) = Pagina {
    val loja = LocalLoja.current
    val diario = aba == Aba.Diario
    TituloDaTela(if (diario) "Diário" else "Progresso")
    if (diario) {
        Convite(
            Icones.forkKnifeDuotone, "Crie sua conta para usar o diário",
            "Refeições, água e calorias ficam salvas e aparecem sempre que você abrir o app.",
        )
    } else {
        Convite(
            Icones.chartLineUpDuotone, "Crie sua conta para ver seu progresso",
            "Peso, calorias e força viram gráficos conforme você registra.",
        )
    }
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Texto("Sem conta, você já pode", 13.5f, Modifier.padding(horizontal = 8.dp), peso = 600, cor = cores.inkSecondary)
        Column(Modifier.fillMaxWidth().grupo()) {
            Linha("Simular IMC e calorias", detalhe = "O resultado aparece na hora", icone = Icones.calculatorDuotone) { loja.nav.abrir(Janela.Simulacao) }
            Divisa()
            Linha("Treinar", detalhe = "Exercícios, fichas prontas e treino gerado", icone = Icones.barbellDuotone) { loja.nav.irPara(Aba.Treino) }
        }
    }
}

/** Convite das partes que só funcionam com conta. */
@Composable
fun Convite(icone: Icone, titulo: String, texto: String) {
    val loja = LocalLoja.current
    val c = cores
    val volta = loja.jaUsouConta
    fun abrir(v: Entrar) = loja.nav.abrir(Janela.Conta(v))
    Column(Modifier.fillMaxWidth().grupo().padding(horizontal = 20.dp, vertical = 32.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Quadro(icone, c.accentSoft, c.accent, 64, 20, 32)
        Titulo(
            if (volta) "Entre na sua conta para continuar" else titulo, 19f, Modifier.padding(top = 16.dp),
            peso = 700, altura = MEDIA, espaco = -0.02f, alinhar = TextAlign.Center,
        )
        Texto(texto, 14.5f, Modifier.padding(top = 6.dp), cor = c.inkSecondary, altura = SOLTA, alinhar = TextAlign.Center)
        if (loja.fila.pendentes > 0) {
            Texto(
                "O que você já registrou neste aparelho vai para a sua conta quando você entrar.",
                14.5f, Modifier.padding(top = 6.dp), altura = SOLTA, alinhar = TextAlign.Center,
            )
        }
        Botao(if (volta) "Entrar" else "Criar conta", Modifier.padding(top = 20.dp)) { abrir(if (volta) Entrar.Senha else Entrar.CriarConta) }
        Pilula(if (volta) "Criar outra conta" else "Já tenho conta", Modifier.padding(top = 6.dp).fillMaxWidth(), cor = c.accent, tamanho = 14.5f) {
            abrir(if (volta) Entrar.CriarConta else Entrar.Senha)
        }
    }
}
