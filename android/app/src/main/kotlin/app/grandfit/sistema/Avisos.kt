package app.grandfit.sistema

import android.Manifest
import android.annotation.SuppressLint
import android.app.AlarmManager
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import android.os.Build
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import androidx.core.net.toUri
import app.grandfit.MainActivity
import app.grandfit.R
import app.grandfit.dados.Arquivos
import app.grandfit.dados.Lembrete
import app.grandfit.estado.LembretesLoja
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import java.time.DayOfWeek
import java.time.LocalTime
import java.time.ZonedDateTime
import kotlin.concurrent.thread
import kotlin.math.PI
import kotlin.math.exp
import kotlin.math.pow
import kotlin.math.sin

/** Notificações, alarmes, vibração e som. Tudo sai do próprio aparelho, sem depender de internet. */
object Avisos {
    private const val LEMBRETES = "lembretes"
    private const val DESCANSO = "descanso"
    private const val PASTA = "avisos"

    fun prepararCanais(context: Context) {
        context.getSystemService(NotificationManager::class.java).createNotificationChannels(
            listOf(
                NotificationChannel(LEMBRETES, "Lembretes de refeição", NotificationManager.IMPORTANCE_DEFAULT),
                NotificationChannel(DESCANSO, "Fim do descanso", NotificationManager.IMPORTANCE_HIGH),
            ),
        )
    }

    fun permitidos(context: Context): Boolean =
        NotificationManagerCompat.from(context).areNotificationsEnabled() &&
            (Build.VERSION.SDK_INT < 33 || ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED)

    /* Alarmes ------------------------------------------------------------------------------------ */

    private fun pendente(context: Context, tipo: String, id: String, titulo: String = ""): PendingIntent =
        PendingIntent.getBroadcast(
            context, 0,
            Intent(context, AoTocar::class.java).setAction(tipo).setData("grandfit:$tipo/$id".toUri())
                .putExtra("id", id).putExtra("titulo", titulo),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

    private fun marcar(context: Context, quando: Long, intent: PendingIntent) {
        val alarmes = context.getSystemService(AlarmManager::class.java)
        if (alarmes.canScheduleExactAlarms()) {
            alarmes.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, quando, intent)
        } else {
            alarmes.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, quando, intent)
        }
    }

    fun marcarDescanso(context: Context, quando: Long) = marcar(context, quando, pendente(context, DESCANSO, "treino"))

    fun desmarcarDescanso(context: Context) =
        context.getSystemService(AlarmManager::class.java).cancel(pendente(context, DESCANSO, "treino"))

    /** Deixa marcado só o próximo toque de cada lembrete ligado. Ao tocar, marca o seguinte. */
    fun marcarLembretes(context: Context, lembretes: List<Lembrete>) {
        val salvos = context.getSharedPreferences(PASTA, Context.MODE_PRIVATE)
        val alarmes = context.getSystemService(AlarmManager::class.java)
        salvos.getStringSet(LEMBRETES, null)?.forEach { alarmes.cancel(pendente(context, LEMBRETES, it)) }
        val ligados = lembretes.filter { it.enabled }
        for (l in ligados) {
            marcar(context, proximoToque(l, ZonedDateTime.now()).toInstant().toEpochMilli(), pendente(context, LEMBRETES, l.id, l.mealName))
        }
        salvos.edit().putStringSet(LEMBRETES, ligados.mapTo(HashSet()) { it.id }).apply()
    }

    fun proximoToque(l: Lembrete, agora: ZonedDateTime): ZonedDateTime {
        val hora = LocalTime.parse(l.timeHhmm.take(5))
        return (0L..7L).map { agora.plusDays(it).with(hora).withSecond(0).withNano(0) }.first { quando ->
            val fimDeSemana = quando.dayOfWeek >= DayOfWeek.SATURDAY
            quando > agora && when (l.daysMask) {
                "weekdays" -> !fimDeSemana
                "weekends" -> fimDeSemana
                else -> true
            }
        }
    }

    @SuppressLint("MissingPermission") // `permitidos` confere
    fun notificar(context: Context, tipo: String, id: String, titulo: String) {
        if (!permitidos(context)) return
        val abrir = PendingIntent.getActivity(
            context, 0, Intent(context, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val descanso = tipo == DESCANSO
        val aviso = NotificationCompat.Builder(context, tipo)
            .setSmallIcon(R.drawable.ic_marca)
            .setContentTitle(if (descanso) "Descanso concluído" else titulo)
            .setContentText(if (descanso) "Hora da próxima série." else "Toque para registrar no GrandFit.")
            .setPriority(if (descanso) NotificationCompat.PRIORITY_HIGH else NotificationCompat.PRIORITY_DEFAULT)
            .setContentIntent(abrir).setAutoCancel(true).build()
        NotificationManagerCompat.from(context).notify("$tipo/$id", 1, aviso)
    }

    /** O app está na tela: a própria tela avisa. */
    @Volatile
    var naTela = false

    fun ehDescanso(tipo: String?) = tipo == DESCANSO

    /* Vibração e som ----------------------------------------------------------------------------- */

    /** [ritmo] alterna vibração e pausa, em milissegundos. */
    fun vibrar(context: Context, vararg ritmo: Long) {
        val motor: Vibrator = context.getSystemService(VibratorManager::class.java).defaultVibrator
        motor.vibrate(
            if (ritmo.size == 1) VibrationEffect.createOneShot(ritmo[0], VibrationEffect.DEFAULT_AMPLITUDE)
            else VibrationEffect.createWaveform(longArrayOf(0) + ritmo, -1),
        )
    }

    /** O mesmo toque curto e suave do app do navegador: sobe de 660 a 880 Hz. */
    fun tocar() {
        thread(name = "som", isDaemon = true) {
            val taxa = 44_100
            val total = (taxa * 0.36).toInt()
            var fase = 0.0
            val ondas = ShortArray(total) { i ->
                val t = i.toDouble() / taxa
                fase += 2 * PI * 660 * (880.0 / 660).pow((t / 0.14).coerceAtMost(1.0)) / taxa
                val volume = if (t < 0.03) t / 0.03 else exp(-(t - 0.03) * 16)
                (sin(fase) * volume * 0.32 * Short.MAX_VALUE).toInt().toShort()
            }
            val saida = AudioTrack.Builder()
                .setAudioAttributes(
                    AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ASSISTANCE_SONIFICATION)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build(),
                )
                .setAudioFormat(
                    AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT).setSampleRate(taxa)
                        .setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build(),
                )
                .setTransferMode(AudioTrack.MODE_STATIC).setBufferSizeInBytes(total * 2).build()
            saida.write(ondas, 0, total)
            saida.play()
            Thread.sleep(500)
            saida.release()
        }
    }
}

/** Hora de avisar: mostra a notificação e marca o próximo toque do lembrete. */
class AoTocar : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val tipo = intent.action ?: return
        if (Avisos.ehDescanso(tipo) && Avisos.naTela) return
        Avisos.notificar(context, tipo, intent.getStringExtra("id").orEmpty(), intent.getStringExtra("titulo").orEmpty())
        if (!Avisos.ehDescanso(tipo)) remarcar(context)
    }
}

/** O celular reiniciou, mudou de hora ou recebeu uma versão nova do app: os alarmes precisam ser refeitos. */
class AoReiniciar : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) = remarcar(context)
}

private fun BroadcastReceiver.remarcar(context: Context) {
    val espera = goAsync()
    val app = context.applicationContext
    CoroutineScope(Dispatchers.Default).launch {
        try {
            if (LembretesLoja.ligados(app)) {
                Arquivos(app).ler<List<Lembrete>>(LembretesLoja.LEMBRETES)?.let { Avisos.marcarLembretes(app, it) }
            }
        } finally {
            espera.finish()
        }
    }
}
