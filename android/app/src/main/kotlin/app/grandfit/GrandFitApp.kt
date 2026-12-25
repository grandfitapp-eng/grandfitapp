package app.grandfit

import android.app.Application
import android.os.Build
import app.grandfit.dados.Api
import app.grandfit.dados.Arquivos
import app.grandfit.dados.Sessao
import app.grandfit.estado.Loja
import app.grandfit.sistema.Avisos
import coil3.ImageLoader
import coil3.PlatformContext
import coil3.SingletonImageLoader
import coil3.disk.DiskCache
import coil3.disk.directory
import coil3.gif.AnimatedImageDecoder
import coil3.network.okhttp.OkHttpNetworkFetcherFactory
import coil3.request.crossfade
import okhttp3.OkHttpClient
import java.util.concurrent.TimeUnit

class GrandFitApp : Application(), SingletonImageLoader.Factory {
    private val http by lazy {
        OkHttpClient.Builder()
            .connectTimeout(8, TimeUnit.SECONDS)
            .callTimeout(20, TimeUnit.SECONDS)
            .addInterceptor { c ->
                // Aparece em "Sessões" para a pessoa reconhecer o aparelho.
                c.proceed(c.request().newBuilder().header("User-Agent", "GrandFit/${BuildConfig.VERSION_NAME} (Android ${Build.VERSION.RELEASE})").build())
            }
            .build()
    }
    val loja by lazy {
        val sessao = Sessao(this)
        Loja(this, Api(BuildConfig.SERVIDOR, http, sessao), Arquivos(this), sessao)
    }

    override fun onCreate() {
        super.onCreate()
        Avisos.prepararCanais(this)
    }

    /** As demonstrações dos exercícios ficam guardadas no aparelho depois do primeiro uso. */
    override fun newImageLoader(context: PlatformContext): ImageLoader =
        ImageLoader.Builder(context)
            .components {
                add(OkHttpNetworkFetcherFactory(callFactory = { http }))
                add(AnimatedImageDecoder.Factory())
            }
            .diskCache {
                DiskCache.Builder()
                    .directory(cacheDir.resolve("demonstracoes"))
                    .maxSizeBytes(256L * 1024 * 1024)
                    .build()
            }
            .crossfade(120)
            .build()
}
