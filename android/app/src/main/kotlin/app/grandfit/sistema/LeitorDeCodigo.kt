package app.grandfit.sistema

import android.content.Context
import android.util.Size
import androidx.camera.core.Camera
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import androidx.camera.core.Preview
import androidx.camera.core.SurfaceRequest
import androidx.camera.core.resolutionselector.ResolutionSelector
import androidx.camera.core.resolutionselector.ResolutionStrategy
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.lifecycle.awaitInstance
import androidx.lifecycle.LifecycleOwner
import kotlinx.coroutines.awaitCancellation
import zxingcpp.BarcodeReader
import java.util.concurrent.Executors

/** Lê códigos de barras de embalagens com a câmera de trás. Tudo acontece no aparelho. */
class LeitorDeCodigo(private val context: Context) {
    /**
     * Mantém a câmera aberta até ser cancelado. [aoLer] vem em outra linha de execução,
     * só depois de duas leituras iguais seguidas.
     */
    suspend fun ler(dono: LifecycleOwner, aoMostrar: (SurfaceRequest) -> Unit, aoAbrir: (Camera) -> Unit, aoLer: (String) -> Unit) {
        val cameras = ProcessCameraProvider.awaitInstance(context)
        val fila = Executors.newSingleThreadExecutor()
        val imagem = Preview.Builder().build().apply { setSurfaceProvider { aoMostrar(it) } }
        val analise = ImageAnalysis.Builder()
            .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
            .setResolutionSelector(
                ResolutionSelector.Builder()
                    .setResolutionStrategy(ResolutionStrategy(Size(1280, 720), ResolutionStrategy.FALLBACK_RULE_CLOSEST_HIGHER_THEN_LOWER))
                    .build(),
            )
            .build()
        val leitor = novoLeitor()
        var ultimo = ""
        analise.setAnalyzer(fila) { quadro ->
            val codigo = quadro.use { decifrar(leitor, it) }
            if (codigo != null) {
                if (codigo == ultimo) {
                    ultimo = ""
                    aoLer(codigo)
                } else {
                    ultimo = codigo
                }
            }
        }
        try {
            aoAbrir(cameras.bindToLifecycle(dono, CameraSelector.DEFAULT_BACK_CAMERA, imagem, analise))
            awaitCancellation()
        } finally {
            cameras.unbind(imagem, analise)
            analise.clearAnalyzer()
            fila.shutdown()
        }
    }

    private fun decifrar(leitor: BarcodeReader, quadro: ImageProxy): String? =
        leitor.read(quadro).firstOrNull()?.text?.filter(Char::isDigit)?.takeIf { it.length in 8..14 }

    companion object {
        private val FORMATOS = setOf(
            BarcodeReader.Format.EAN_13, BarcodeReader.Format.EAN_8, BarcodeReader.Format.UPC_A, BarcodeReader.Format.UPC_E,
        )

        fun novoLeitor() = BarcodeReader(BarcodeReader.Options(formats = FORMATOS, tryHarder = true, tryRotate = true, maxNumberOfSymbols = 1))
    }
}
