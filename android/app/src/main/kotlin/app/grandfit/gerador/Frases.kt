package app.grandfit.gerador

val SEGURANCA = listOf(
    "Aqueça por 5 minutos e faça a primeira série com pouco peso.",
    "Comece leve. Aumente o peso quando completar todas as repetições com facilidade, e termine cada série sentindo que ainda faria mais duas.",
    "Pare se sentir dor, tontura, enjoo ou falta de ar fora do normal, e procure um profissional de saúde.",
    "Se você tem alguma condição de saúde, está grávida ou voltando de uma lesão, converse com um profissional antes.",
    "Este treino é uma sugestão geral e não substitui a orientação de um profissional de Educação Física.",
)

fun juntar(palavras: List<String>, ultima: String = "e"): String =
    if (palavras.size < 2) palavras.firstOrNull().orEmpty()
    else "${palavras.dropLast(1).joinToString(", ")} $ultima ${palavras.last()}"

private val Parte.minusculo: String get() = nome.lowercase()

fun tituloDoPlano(escolhidas: Collection<Parte>, treinadas: List<Parte>, corpoInteiro: Boolean): String {
    if (corpoInteiro) return "Corpo inteiro"
    ATALHOS.firstOrNull { it.second.toSet() == escolhidas.toSet() }?.let { return it.first }
    val nomes = treinadas.mapIndexed { i, p -> if (i == 0) p.nome else p.minusculo }
    return if (nomes.size > 3) "${nomes.take(2).joinToString(", ")} e mais ${nomes.size - 2}" else juntar(nomes)
}

fun paraQueServe(treinadas: List<Parte>, corpoInteiro: Boolean, foco: Foco): String {
    val fim = "As séries e os descansos foram escolhidos para ${foco.curto}."
    if (corpoInteiro) {
        return "Este treino passa pelo corpo inteiro. É uma boa escolha para quem treina de duas a três vezes por semana. $fim"
    }
    return "Este treino trabalha ${juntar(treinadas.map { it.trabalha })}. $fim"
}

fun textoDaDose(item: Planejado): String {
    val unidade = if (item.porTempo) "segundos" else "repetições"
    val lado = if (item.umLado) " de cada lado" else ""
    return "${item.dose.series} séries de ${item.dose.repsMin} a ${item.dose.repsMax} $unidade$lado"
}

fun textoDoDescanso(segundos: Int): String = when {
    segundos < 120 -> "Descanso de $segundos segundos"
    segundos % 60 == 0 -> "Descanso de ${segundos / 60} minutos"
    else -> "Descanso de ${segundos / 60} minutos e ${segundos % 60} segundos"
}

/** Só o fato: nada de cobrança, e a pessoa decide se inclui. */
fun textoDasParadas(partes: List<Parte>): String =
    "Nos últimos 7 dias, você não fez exercícios de ${juntar(partes.map { it.minusculo }, "nem de")}."

fun textoIncluir(partes: List<Parte>): String = "Incluir ${juntar(partes.map { it.minusculo })}"

/** [minutos] é o tempo mostrado na tela. */
fun textoDaObservacao(o: Observacao, escolhas: Escolhas, minutos: Int): String = when (o) {
    is Observacao.Falta -> {
        val com = if (escolhas.equipamentos.size <= 2) {
            "só com ${juntar(Equipamento.entries.filter { it in escolhas.equipamentos }.map { it.nome.lowercase() })}"
        } else {
            "com o que você marcou"
        }
        "Não há exercícios de ${juntar(o.partes.map { it.minusculo }, "nem de")} $com no nível ${escolhas.nivel.nome.lowercase()}."
    }
    is Observacao.SemTempo -> "Em ${escolhas.minutos} minutos não coube ${juntar(o.partes.map { it.minusculo }, "nem")}."
    is Observacao.MaisCurto -> {
        val somar = if (o.somar.isEmpty()) "" else " Para usar o tempo todo, some ${juntar(o.somar.map { it.minusculo }, "ou")}."
        val quem = escolhas.partes.singleOrNull()?.let { "Só ${it.minusculo} cabe" } ?: "Este treino cabe"
        "$quem em cerca de $minutos minutos.$somar"
    }
    Observacao.ForcaPedeCarga -> "Para ganhar força, exercícios com peso ajudam mais do que só o peso do corpo."
    is Observacao.TreinadaHaPouco ->
        "Você treinou ${juntar(o.partes.map { it.minusculo })} ${if (o.dias == 0) "hoje" else "ontem"}. Pode valer dar mais um dia de descanso."
}
