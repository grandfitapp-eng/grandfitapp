package app.grandfit.sistema

import android.content.Context
import android.graphics.Bitmap
import android.graphics.ImageDecoder
import android.net.Uri
import android.util.Base64
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.IOException
import kotlin.math.max
import kotlin.math.roundToInt

/** Fotos das publicações: menores antes de sair do aparelho, e sem o local em que foram tiradas. */
object Fotos {
    private const val LADO = 900
    private const val LIMITE = 320_000

    private fun arquivo(context: Context) = File(context.cacheDir, "fotos/nova.jpg")

    /** Onde o app da câmera grava a foto. */
    fun lugarParaCamera(context: Context): Uri {
        val foto = arquivo(context)
        foto.parentFile?.mkdirs()
        return FileProvider.getUriForFile(context, "${context.packageName}.fotos", foto)
    }

    fun esquecer(context: Context) {
        arquivo(context).delete()
    }

    /** A foto pronta para publicar, ou nulo quando não deu para abrir. */
    suspend fun preparar(context: Context, origem: Uri): String? = withContext(Dispatchers.Default) {
        try {
            val foto = ImageDecoder.decodeBitmap(ImageDecoder.createSource(context.contentResolver, origem)) { d, info, _ ->
                d.allocator = ImageDecoder.ALLOCATOR_SOFTWARE
                val escala = minOf(1f, LADO / max(info.size.width, info.size.height).toFloat())
                d.setTargetSize((info.size.width * escala).roundToInt().coerceAtLeast(1), (info.size.height * escala).roundToInt().coerceAtLeast(1))
            }
            // O servidor aceita até 350 mil letras: a qualidade cai até caber.
            intArrayOf(78, 60, 45, 30).firstNotNullOfOrNull { qualidade -> emTexto(foto, qualidade).takeIf { it.length <= LIMITE } }
        } catch (_: IOException) {
            null
        } catch (_: SecurityException) {
            null
        }
    }

    private fun emTexto(foto: Bitmap, qualidade: Int): String {
        val saida = ByteArrayOutputStream()
        foto.compress(Bitmap.CompressFormat.JPEG, qualidade, saida)
        return "data:image/jpeg;base64," + Base64.encodeToString(saida.toByteArray(), Base64.NO_WRAP)
    }
}
