package app.grandfit.estado

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.grandfit.dados.Comentario
import app.grandfit.dados.Curtida
import app.grandfit.dados.FotoAlbum
import app.grandfit.dados.Jornal
import app.grandfit.dados.Pessoa
import app.grandfit.dados.Publicacao
import app.grandfit.dados.RecusaApi
import app.grandfit.dados.SemConexao
import app.grandfit.dados.corpo
import app.grandfit.dados.novoId
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import java.net.URLEncoder
import java.time.Instant

data class PublicacaoNova(
    val tipo: String,
    val texto: String,
    val refeicao: String? = null,
    val kcal: Int? = null,
    val proteina: Double? = null,
    val foto: String? = null,
    val quemVe: String = "private",
)

fun nomeDaVisibilidade(v: String): String = when (v) {
    "public" -> "Público"
    "followers" -> "Seguidores"
    else -> "Privado"
}

/** Feed, jornal, álbum e pessoas. */
class ComunidadeLoja(private val loja: Loja) {
    var feed by mutableStateOf(emptyList<Publicacao>())
        private set
    var jornal by mutableStateOf(Jornal())
        private set
    var album by mutableStateOf(emptyList<FotoAlbum>())
        private set
    var pessoas by mutableStateOf(emptyList<Pessoa>())
        private set
    var carregando by mutableStateOf(false)
        private set

    suspend fun abrir() {
        feed = loja.arquivos.ler<List<Publicacao>>(FEED).orEmpty()
        jornal = loja.arquivos.ler<Jornal>(JORNAL) ?: Jornal()
        album = doAlbum()
    }

    fun zerar() {
        feed = emptyList()
        jornal = Jornal()
        album = emptyList()
        pessoas = emptyList()
    }

    private fun doAlbum() = jornal.posts.mapNotNull { p ->
        p.photoData?.let { FotoAlbum(p.id, p.mealLabel, p.caption, p.kcal, it, p.createdAt) }
    }

    suspend fun buscar(filtro: String) {
        if (loja.conta == null || !loja.internet.ligada) return
        carregando = true
        try {
            loja.enviar()
            coroutineScope {
                val f = async { loja.api.ler<List<Publicacao>>("/community/feed?scope=$filtro") }
                val j = async { loja.api.ler<Jornal>("/community/journal") }
                val a = async { loja.api.ler<List<FotoAlbum>>("/community/album") }
                val p = async { loja.api.ler<List<Pessoa>>("/community/people?q=") }
                feed = f.await()
                jornal = j.await()
                album = a.await()
                pessoas = p.await()
            }
            loja.arquivos.guardarLogo(FEED, feed)
            loja.arquivos.guardarLogo(JORNAL, jornal)
        } catch (_: SemConexao) {
        } catch (_: RecusaApi) {
        } finally {
            carregando = false
        }
    }

    suspend fun publicar(nova: PublicacaoNova) {
        val nome = loja.perfil.displayName
        val criada = Publicacao(
            id = novoId(),
            authorId = loja.conta?.id ?: "local",
            authorName = nome,
            authorInitials = nome.trim().split(Regex("\\s+")).take(2).mapNotNull { it.firstOrNull()?.uppercase() }.joinToString("").ifEmpty { "GF" },
            kind = nova.tipo,
            caption = nova.texto.trim(),
            mealLabel = nova.refeicao,
            kcal = nova.kcal,
            proteinG = nova.proteina,
            photoData = nova.foto,
            visibility = nova.quemVe,
            isMine = true,
            createdAt = Instant.now().toString(),
        )
        feed = listOf(criada) + feed
        jornal = jornal.copy(posts = listOf(criada) + jornal.posts, postsCount = jornal.postsCount + 1)
        album = doAlbum()
        loja.registrar(
            "community_post.create",
            corpo(
                "id" to criada.id, "kind" to nova.tipo, "caption" to criada.caption, "mealLabel" to nova.refeicao,
                "kcal" to nova.kcal, "proteinG" to nova.proteina, "photoData" to nova.foto, "visibility" to nova.quemVe,
            ),
        )
        loja.avisar("Publicação salva no seu jornal")
    }

    private fun trocar(id: String, como: (Publicacao) -> Publicacao) {
        feed = feed.map { if (it.id == id) como(it) else it }
        jornal = jornal.copy(posts = jornal.posts.map { if (it.id == id) como(it) else it })
    }

    private fun tirar(quais: (Publicacao) -> Boolean) {
        feed = feed.filterNot(quais)
        jornal = jornal.copy(posts = jornal.posts.filterNot(quais))
        album = doAlbum()
    }

    /** Curtir, seguir e comentar acontecem na hora, com outras pessoas: não entram na fila. */
    suspend fun curtir(p: Publicacao) {
        if (loja.faltaInternet()) return
        val curtiu = !p.likedByMe
        trocar(p.id) { it.copy(likedByMe = curtiu, likesCount = maxOf(0, it.likesCount + if (curtiu) 1 else -1)) }
        val certa = try {
            loja.api.enviar<Curtida>("POST", "/community/posts/${p.id}/like")
        } catch (_: SemConexao) {
            Curtida(p.likedByMe, p.likesCount)
        } catch (_: RecusaApi) {
            Curtida(p.likedByMe, p.likesCount)
        }
        trocar(p.id) { it.copy(likedByMe = certa.liked, likesCount = certa.likesCount) }
    }

    suspend fun comentarios(id: String): List<Comentario> = loja.api.ler("/community/posts/$id/comments")

    suspend fun comentar(id: String, texto: String): Comentario {
        val novo = loja.api.enviar<Comentario>("POST", "/community/posts/$id/comments", corpo("body" to texto))
        trocar(id) { it.copy(commentsCount = it.commentsCount + 1) }
        return novo
    }

    suspend fun apagar(id: String) {
        tirar { it.id == id }
        loja.registrar("community_post.delete", corpo("id" to id))
        loja.avisar("Publicação excluída", 2200)
    }

    suspend fun denunciar(id: String, motivo: String) {
        tirar { it.id == id }
        loja.registrar("community_post.report", corpo("id" to id, "reason" to motivo))
        loja.avisar("Denúncia enviada. Publicação ocultada.", 3000)
    }

    suspend fun bloquear(autorId: String) {
        tirar { it.authorId == autorId }
        pessoas = pessoas.filterNot { it.id == autorId }
        loja.registrar("community_user.block", corpo("id" to autorId))
        loja.avisar("Usuário bloqueado")
    }

    suspend fun mudarPrivacidade(nova: String) {
        val antes = jornal
        jornal = antes.copy(socialPrivacy = nova)
        if (loja.mudarPerfil(loja.perfil.copy(socialPrivacy = nova), corpo("socialPrivacy" to nova))) {
            loja.avisar("Privacidade definida para ${nomeDaVisibilidade(nova)}", 2400)
        } else {
            jornal = antes
        }
    }

    suspend fun procurar(texto: String) {
        pessoas = try {
            loja.api.ler("/community/people?q=${URLEncoder.encode(texto, "UTF-8")}")
        } catch (_: SemConexao) {
            emptyList()
        } catch (_: RecusaApi) {
            emptyList()
        }
    }

    suspend fun seguir(p: Pessoa) {
        if (loja.faltaInternet()) return
        fun marcar(segue: Boolean) {
            pessoas = pessoas.map { if (it.id == p.id) it.copy(isFollowing = segue) else it }
        }
        marcar(!p.isFollowing)
        try {
            loja.api.pedir("POST", "/community/users/${p.id}/follow")
        } catch (_: SemConexao) {
            marcar(p.isFollowing)
        } catch (_: RecusaApi) {
            marcar(p.isFollowing)
        }
    }

    private companion object {
        const val FEED = "feed.json"
        const val JORNAL = "jornal.json"
    }
}
