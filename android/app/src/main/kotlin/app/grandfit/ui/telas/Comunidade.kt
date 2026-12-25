package app.grandfit.ui.telas

import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.background
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import app.grandfit.dados.FotoAlbum
import app.grandfit.dados.Jornal
import app.grandfit.dados.Publicacao
import app.grandfit.dados.arredondar
import app.grandfit.dados.decimal
import app.grandfit.dados.haQuanto
import app.grandfit.dados.inteiro
import app.grandfit.estado.ComunidadeLoja
import app.grandfit.estado.Janela
import app.grandfit.estado.Navegacao
import app.grandfit.estado.nomeDaVisibilidade
import app.grandfit.ui.Barra
import app.grandfit.ui.BotaoIcone
import app.grandfit.ui.Divisa
import app.grandfit.ui.Filtro
import app.grandfit.ui.IconeQueTroca
import app.grandfit.ui.Icones
import app.grandfit.ui.LocalLoja
import app.grandfit.ui.NomeDoCampo
import app.grandfit.ui.Pagina
import app.grandfit.ui.PaginaLista
import app.grandfit.ui.Pilula
import app.grandfit.ui.Segmentos
import app.grandfit.ui.Simbolo
import app.grandfit.ui.Texto
import app.grandfit.ui.TituloDaTela
import app.grandfit.ui.TituloDoGrupo
import app.grandfit.ui.canto
import app.grandfit.ui.cores
import app.grandfit.ui.fundo
import app.grandfit.ui.grupo
import app.grandfit.ui.toque
import coil3.compose.AsyncImage

private enum class Parte(val nome: String) { Feed("Feed"), Jornal("Meu Jornal"), Album("Álbum") }

val VISIBILIDADES = listOf("private", "followers", "public").map { it to nomeDaVisibilidade(it) }

@Composable
fun Comunidade() {
    val loja = LocalLoja.current
    val c = cores
    if (!loja.temConta) {
        Pagina {
            TituloDaTela("Comunidade")
            Convite(
                Icones.usersThreeDuotone, "Crie sua conta para participar",
                "Guarde fotos das refeições, escreva seu jornal e acompanhe outras pessoas. Nada é publicado sem você escolher.",
            )
        }
        return
    }
    val com = loja.comunidade
    var parte by remember { mutableStateOf(Parte.Feed) }
    var alcance by remember { mutableStateOf("all") }
    LaunchedEffect(alcance, loja.conta?.id) { loja.fazer { com.buscar(alcance) } }
    PaginaLista {
        item("titulo") {
            Row(Modifier.padding(top = 4.dp, bottom = 16.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                TituloDaTela("Comunidade", Modifier.weight(1f))
                BotaoIcone(Icones.magnifyingGlassDuotone, "Encontrar pessoas", tamanho = 19, cor = c.inkPrimary, fundo = c.bgSurface, borda = c.lineHairline) { loja.nav.abrir(Janela.Pessoas) }
                BotaoIcone(Icones.cameraDuotone, "Nova publicação ou foto de refeição", tamanho = 19, cor = c.onAccent, fundo = c.accent) { loja.nav.abrir(Janela.Publicar()) }
            }
        }
        item("partes") { Segmentos(Parte.entries.map { it to it.nome }, parte, "Seções da comunidade", Modifier.padding(bottom = 16.dp)) { parte = it } }
        when (parte) {
            Parte.Feed -> feed(com, alcance, loja.nav) { alcance = it }
            Parte.Jornal -> jornal(com, loja.nav)
            Parte.Album -> album(com, loja.nav)
        }
    }
}

/* Feed ------------------------------------------------------------------------------------------- */

private fun LazyListScope.feed(com: ComunidadeLoja, alcance: String, nav: Navegacao, aoMudar: (String) -> Unit) {
    item("alcance") {
        Row(Modifier.padding(bottom = 16.dp), Arrangement.spacedBy(8.dp)) {
            for ((v, nome) in listOf("all" to "Explorar", "following" to "Seguindo")) Filtro(nome, alcance == v) { aoMudar(v) }
        }
    }
    item("privacidade") {
        Row(
            Modifier.padding(bottom = 16.dp).fillMaxWidth().fundo(cores.accentSoft, 14).padding(horizontal = 14.dp, vertical = 10.dp),
            Arrangement.spacedBy(10.dp), Alignment.CenterVertically,
        ) {
            Simbolo(Icones.shieldCheckDuotone, 17, cores.accent)
            Texto("Seu diário é privado por padrão. Você escolhe o que publicar.", 12.5f, peso = 500, cor = cores.accent)
        }
    }
    if (com.feed.isEmpty()) item("vazio") {
        if (alcance == "following") QuadroVazio("Nada por aqui ainda", "As publicações de quem você segue aparecem aqui.", Icones.magnifyingGlassDuotone, "Encontrar pessoas") { nav.abrir(Janela.Pessoas) }
        else QuadroVazio("Nenhuma publicação ainda", "Compartilhe uma refeição, marco de peso ou salve fotos privadas no seu álbum.", Icones.cameraDuotone, "Publicar agora") { nav.abrir(Janela.Publicar()) }
    }
    items(com.feed, { "feed-${it.id}" }) { Cartao(it, Modifier.animateItem().padding(bottom = 12.dp)) }
}

@Composable
private fun QuadroVazio(titulo: String, texto: String, icone: app.grandfit.ui.Icone, acao: String, aoTocar: () -> Unit) = Column(
    Modifier.fillMaxWidth().grupo().padding(24.dp), Arrangement.spacedBy(10.dp), Alignment.CenterHorizontally,
) {
    Texto(titulo, 15.5f, peso = 600, alinhar = TextAlign.Center)
    Texto(texto, 13.5f, cor = cores.inkSecondary, alinhar = TextAlign.Center)
    Pilula(acao, icone = icone, fundo = cores.accent, cor = cores.onAccent, lados = 16.dp, aoTocar = aoTocar)
}

/** As iniciais de uma pessoa, no lugar da foto. */
@Composable
fun Retrato(iniciais: String) = Box(Modifier.size(36.dp).fundo(cores.accentSoft, CircleShape), Alignment.Center) {
    Texto(iniciais, 12.5f, peso = 700, cor = cores.accent)
}

@Composable
private fun Cartao(p: Publicacao, modifier: Modifier) {
    val loja = LocalLoja.current
    val c = cores
    Column(modifier.fillMaxWidth().grupo()) {
        Row(Modifier.padding(start = 16.dp, end = 8.dp, top = 12.dp, bottom = 10.dp), Arrangement.spacedBy(10.dp), Alignment.CenterVertically) {
            Retrato(p.authorInitials)
            Column(Modifier.weight(1f)) {
                Texto(p.authorName, 14f, peso = 600)
                Texto(listOfNotNull(haQuanto(p.createdAt), p.mealLabel, nomeDaVisibilidade(p.visibility)).joinToString(" · "), 11.5f, cor = c.inkSecondary)
            }
            BotaoIcone(Icones.dotsThreeBold, "Opções da publicação de ${p.authorName}", tamanho = 18, cor = c.inkTertiary) { loja.nav.abrir(Janela.OpcoesDaPublicacao(p)) }
        }
        if (p.photoData != null) {
            Box(Modifier.padding(start = 14.dp, end = 14.dp, bottom = 10.dp).fillMaxWidth().clip(canto(16)).background(c.bgWell).border(1.dp, c.lineHairline, canto(16))) {
                AsyncImage(p.photoData, p.caption, Modifier.fillMaxWidth().heightIn(min = 160.dp, max = 260.dp), contentScale = ContentScale.Crop)
                if (p.kcal != null || p.proteinG != null) Row(
                    Modifier.align(Alignment.BottomCenter).fillMaxWidth().background(Brush.verticalGradient(listOf(Color.Transparent, Color(0xC70A0E18)))).padding(horizontal = 12.dp, vertical = 8.dp),
                    Arrangement.spacedBy(8.dp),
                ) {
                    Texto(p.mealLabel ?: "Refeição", 12f, Modifier.weight(1f), peso = 600, cor = Color.White)
                    Texto(
                        listOfNotNull(p.kcal?.let { "${inteiro(it)} kcal" }, p.proteinG?.let { "${arredondar(it)} g de proteína" }).joinToString(" · "),
                        12f, peso = 600, cor = Color.White,
                    )
                }
            }
        }
        Texto(p.caption, 14.5f, Modifier.padding(start = 16.dp, end = 16.dp, bottom = 10.dp))
        Divisa()
        Row(Modifier.padding(horizontal = 6.dp), verticalAlignment = Alignment.CenterVertically) {
            Contador(p.likesCount, if (p.likedByMe) "Descurtir. ${p.likesCount} curtidas" else "Curtir. ${p.likesCount} curtidas", { cor ->
                IconeQueTroca(if (p.likedByMe) Icones.heartFill else Icones.heartDuotone, 18, cor)
            }, if (p.likedByMe) c.accent else c.inkSecondary) { loja.fazer { loja.comunidade.curtir(p) } }
            Contador(p.commentsCount, "Comentários: ${p.commentsCount}", { Simbolo(Icones.chatCircleDuotone, 18, it) }, c.inkSecondary) { loja.nav.abrir(Janela.Comentarios(p)) }
        }
    }
}

@Composable
private fun Contador(n: Int, rotulo: String, icone: @Composable (Color) -> Unit, cor: Color, aoTocar: () -> Unit) = Row(
    Modifier.toque(rotulo, aoTocar = aoTocar).heightIn(min = 44.dp).padding(horizontal = 10.dp), Arrangement.spacedBy(6.dp), Alignment.CenterVertically,
) {
    icone(cor)
    Texto("$n", 13f, peso = 600, cor = cor)
}

/* Jornal ----------------------------------------------------------------------------------------- */

private fun LazyListScope.jornal(com: ComunidadeLoja, nav: Navegacao) {
    val j = com.jornal
    item("resumo") { Resumo(j) }
    item("suas") {
        Box(Modifier.padding(top = 12.dp, bottom = 6.dp)) { TituloDoGrupo("Suas publicações", "Nova nota", Icones.plusBold) { nav.abrir(Janela.Publicar()) } }
    }
    if (j.posts.isEmpty()) item("sem-notas") {
        Box(Modifier.fillMaxWidth().grupo().padding(20.dp), Alignment.Center) {
            Texto("Registre notas de evolução ou fotos de refeições para montar sua linha do tempo.", 13.5f, cor = cores.inkSecondary, alinhar = TextAlign.Center)
        }
    }
    items(j.posts, { "jornal-${it.id}" }) { p ->
        val loja = LocalLoja.current
        Column(Modifier.animateItem().padding(bottom = 10.dp).fillMaxWidth().grupo().padding(start = 16.dp, end = 6.dp, top = 6.dp, bottom = 14.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Texto("${haQuanto(p.createdAt)} · ${nomeDaVisibilidade(p.visibility)}", 12f, Modifier.weight(1f), cor = cores.inkSecondary)
                BotaoIcone(Icones.trashDuotone, "Excluir publicação", tamanho = 16, cor = cores.inkTertiary) { loja.fazer { loja.comunidade.apagar(p.id) } }
            }
            Texto(p.caption, 14.5f, Modifier.padding(end = 10.dp))
        }
    }
}

@Composable
private fun RowScope.Contagem(nome: String, n: Int) = Column(
    Modifier.weight(1f).fillMaxHeight().fundo(cores.bgWell, 12).padding(horizontal = 4.dp, vertical = 8.dp), horizontalAlignment = Alignment.CenterHorizontally,
) {
    Texto(nome, 11f, cor = cores.inkSecondary, alinhar = TextAlign.Center)
    Texto("$n", 17f, peso = 700)
}

@Composable
private fun Resumo(j: Jornal) {
    val loja = LocalLoja.current
    val c = cores
    Column(Modifier.fillMaxWidth().grupo().padding(16.dp), Arrangement.spacedBy(14.dp)) {
        Row(Modifier.height(IntrinsicSize.Min), Arrangement.spacedBy(8.dp)) {
            Contagem("Publicações", j.postsCount)
            Contagem("Seguidores", j.followersCount)
            Contagem("Seguindo", j.followingCount)
        }
        // Antes da primeira busca não há peso para mostrar.
        if (j.currentWeightKg > 0) Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                Texto("Inicial: ${decimal(j.initialWeightKg)} kg", 12.5f, Modifier.weight(1f), cor = c.inkSecondary)
                Texto("Atual: ${decimal(j.currentWeightKg)} kg", 12.5f, Modifier.weight(1f), peso = 700, cor = c.accent, alinhar = TextAlign.Center)
                Texto(j.targetWeightKg?.let { "Meta: ${decimal(it)} kg" }.orEmpty(), 12.5f, Modifier.weight(1f), cor = c.inkSecondary, alinhar = TextAlign.End)
            }
            Barra(j.targetWeightKg?.let { caminhoDoPeso(j.initialWeightKg, j.currentWeightKg, it) } ?: 0f, c.accent)
        }
        Divisa()
        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            NomeDoCampo("Quem pode ver seu perfil social")
            Segmentos(VISIBILIDADES, j.socialPrivacy, "Privacidade do perfil social") { loja.fazer { loja.comunidade.mudarPrivacidade(it) } }
        }
    }
}

/* Álbum ------------------------------------------------------------------------------------------ */

private fun LazyListScope.album(com: ComunidadeLoja, nav: Navegacao) {
    item("album") {
        Box(Modifier.padding(bottom = 10.dp)) { TituloDoGrupo("Álbum de refeições", "Adicionar foto", Icones.plusBold) { nav.abrir(Janela.Publicar()) } }
    }
    if (com.album.isEmpty()) item("sem-fotos") {
        QuadroVazio("Seu álbum está vazio", "Fotografe suas refeições (mesmo em modo privado) para manter um diário visual leve.", Icones.cameraDuotone, "Registrar primeira foto") {
            nav.abrir(Janela.Publicar("private"))
        }
    }
    items(com.album.chunked(3), { "album-${it.first().postId}" }) { trio ->
        Row(Modifier.padding(bottom = 8.dp), Arrangement.spacedBy(8.dp)) {
            for (f in trio) Retangulo(f) { nav.abrir(Janela.Foto(f)) }
            repeat(3 - trio.size) { Spacer(Modifier.weight(1f)) }
        }
    }
}

@Composable
private fun RowScope.Retangulo(f: FotoAlbum, aoTocar: () -> Unit) = Box(
    Modifier.weight(1f).aspectRatio(1f).toque("Abrir foto: ${f.caption}", aoTocar = aoTocar).clip(canto(14)).background(cores.bgWell).border(1.dp, cores.lineHairline, canto(14)),
) {
    AsyncImage(f.photoData, null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
    if (f.kcal != null) Texto(
        "${inteiro(f.kcal)} kcal", 10.5f, Modifier.align(Alignment.BottomStart).padding(6.dp).fundo(Color(0xB80A0E18), 7).padding(horizontal = 6.dp, vertical = 2.dp),
        peso = 700, cor = Color.White,
    )
}
