package app.grandfit.ui

import android.app.Activity
import android.view.inputmethod.InputMethodManager
import androidx.activity.compose.LocalActivity
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.onFocusChanged
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat

/** O campo em que a pessoa está escrevendo, em qualquer tela. */
private var emUso: Any? = null

/**
 * Todo campo de texto usa: o teclado fecha quando nenhum campo está em uso. O Android 12 às vezes o deixa
 * aberto depois que o campo sai da tela, ou o abre atrasado, por cima de uma tela que não tem onde escrever.
 */
@Composable
fun Modifier.comTeclado(aoFocar: (Boolean) -> Unit = {}): Modifier {
    val eu = remember { Any() }
    val atividade = LocalActivity.current
    DisposableEffect(atividade) { onDispose { largar(eu, atividade) } }
    return onFocusChanged {
        if (it.isFocused) emUso = eu else largar(eu, atividade)
        aoFocar(it.isFocused)
    }
}

private fun largar(campo: Any, atividade: Activity?) {
    if (emUso !== campo) return
    emUso = null
    val raiz = atividade?.window?.decorView ?: return
    // Espera um pouco: outro campo pode receber a vez, e o pedido de abrir pode chegar depois.
    for (espera in listOf(150L, 600L, 1500L, 3000L)) raiz.postDelayed({
        val aberto = ViewCompat.getRootWindowInsets(raiz)?.isVisible(WindowInsetsCompat.Type.ime()) == true
        if (emUso == null && aberto) {
            WindowCompat.getInsetsController(atividade.window, raiz).hide(WindowInsetsCompat.Type.ime())
            atividade.getSystemService(InputMethodManager::class.java).hideSoftInputFromWindow(raiz.windowToken, 0)
        }
    }, espera)
}
