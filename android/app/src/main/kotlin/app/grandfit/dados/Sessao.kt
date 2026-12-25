package app.grandfit.dados

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import androidx.core.content.edit
import java.security.GeneralSecurityException
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Guarda o código de renovação da sessão cifrado por uma chave que não sai do aparelho. */
class Sessao(context: Context) {
    private val prefs = context.getSharedPreferences("sessao", Context.MODE_PRIVATE)

    /** Vale poucos minutos e fica só na memória. */
    @Volatile
    var acesso: String? = null

    val conectada: Boolean get() = prefs.contains(RENOVACAO)

    fun renovacao(): String? = abrir(RENOVACAO)

    /** Saída feita sem internet: o servidor ainda precisa encerrar esta sessão. */
    fun saidaPendente(): String? = abrir(SAIDA)

    fun concluirSaida() = prefs.edit(commit = true) { remove(SAIDA) }

    private fun abrir(campo: String): String? {
        val guardado = prefs.getString(campo, null) ?: return null
        return try {
            val bytes = Base64.decode(guardado, Base64.NO_WRAP)
            val cipher = Cipher.getInstance(MODO)
            cipher.init(Cipher.DECRYPT_MODE, chave(), GCMParameterSpec(128, bytes, 0, IV))
            String(cipher.doFinal(bytes, IV, bytes.size - IV), Charsets.UTF_8)
        } catch (_: GeneralSecurityException) {
            // A chave do aparelho mudou: só entrando de novo.
            prefs.edit(commit = true) { remove(campo) }
            null
        }
    }

    /** Grava antes de continuar: cada código só pode ser usado uma vez. */
    fun guardar(renovacao: String) {
        val cipher = Cipher.getInstance(MODO)
        cipher.init(Cipher.ENCRYPT_MODE, chave())
        val bytes = cipher.iv + cipher.doFinal(renovacao.toByteArray(Charsets.UTF_8))
        prefs.edit(commit = true) { putString(RENOVACAO, Base64.encodeToString(bytes, Base64.NO_WRAP)) }
    }

    /** O servidor já encerrou esta sessão. */
    fun encerrar() {
        acesso = null
        prefs.edit(commit = true) { remove(RENOVACAO) }
    }

    /** A pessoa saiu: guarda o código só para avisar o servidor. */
    fun sair() {
        acesso = null
        prefs.edit(commit = true) {
            prefs.getString(RENOVACAO, null)?.let { putString(SAIDA, it) }
            remove(RENOVACAO)
        }
    }

    private fun chave(): SecretKey {
        val cofre = KeyStore.getInstance(COFRE).apply { load(null) }
        (cofre.getKey(APELIDO, null) as? SecretKey)?.let { return it }
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, COFRE).run {
            init(
                KeyGenParameterSpec.Builder(APELIDO, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                    .setKeySize(256)
                    .build(),
            )
            generateKey()
        }
    }

    private companion object {
        const val RENOVACAO = "renovacao"
        const val SAIDA = "saida"
        const val COFRE = "AndroidKeyStore"
        const val APELIDO = "grandfit-sessao"
        const val MODO = "AES/GCM/NoPadding"
        const val IV = 12
    }
}
