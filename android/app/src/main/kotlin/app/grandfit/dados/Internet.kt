package app.grandfit.dados

import android.content.Context
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.launch

class Internet(context: Context, private val escopo: CoroutineScope) {
    private val gerente = context.getSystemService(ConnectivityManager::class.java)

    var ligada by mutableStateOf(
        gerente.getNetworkCapabilities(gerente.activeNetwork)
            ?.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET) == true,
    )
        private set

    fun acompanhar(aoVoltar: () -> Unit) {
        gerente.registerDefaultNetworkCallback(object : ConnectivityManager.NetworkCallback() {
            override fun onAvailable(network: Network) = mudar(true)
            override fun onLost(network: Network) = mudar(false)

            private fun mudar(agora: Boolean) {
                escopo.launch {
                    val voltou = agora && !ligada
                    ligada = agora
                    if (voltou) aoVoltar()
                }
            }
        })
    }
}
