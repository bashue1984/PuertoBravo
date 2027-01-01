package org.puertobravo.mobile;

import android.content.res.AssetFileDescriptor;
import android.content.res.AssetManager;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.media.PlaybackParams;
import android.os.Handler;
import android.os.HandlerThread;
import android.util.Log;
import java.io.IOException;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.function.LongConsumer;
import java.util.regex.Pattern;
import org.json.JSONArray;

/** Canales largos del juego. Cada grabación se lee de su intervalo en el APK. */
final class Canales {
    private static final String TAG = "PuertoBravo";
    private static final Pattern RUTA = Pattern.compile(
        "media/(?:sonidos|voces|datos|musica|radio)/(?:[A-Za-z0-9_ @-]+/){0,5}[A-Za-z0-9_ @.-]+\\.(?:flac|ogg|mp3|wav)");
    private final AssetManager recursos;
    private final HandlerThread hilo = new HandlerThread("PuertoBravo-grabaciones");
    private final Handler cola;
    private final Map<Long, Canal> canales = new HashMap<>();
    private boolean anuncio;

    Canales(AssetManager recursos) {
        this.recursos = recursos;
        hilo.start();
        cola = new Handler(hilo.getLooper());
    }

    static boolean valida(String archivo) {
        return archivo != null && archivo.length() <= 350 && !archivo.contains("..")
                && RUTA.matcher(archivo).matches();
    }

    private final class Canal {
        final long id;
        final String archivo;
        final LongConsumer finVoz;
        MediaPlayer lector;
        boolean listo;
        float velocidad = 1f;
        float izq, der;

        Canal(long id, String archivo, LongConsumer finVoz) {
            this.id = id;
            this.archivo = archivo;
            this.finVoz = finVoz;
        }

        void abrir(boolean bucle) {
            try (AssetFileDescriptor f = recursos.openFd(archivo)) {
                lector = new MediaPlayer();
                lector.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_GAME)
                    .setContentType(archivo.startsWith("media/voces/")
                        ? AudioAttributes.CONTENT_TYPE_SPEECH
                        : archivo.startsWith("media/musica/") || archivo.startsWith("media/radio/")
                            ? AudioAttributes.CONTENT_TYPE_MUSIC : AudioAttributes.CONTENT_TYPE_SONIFICATION).build());
                lector.setDataSource(f.getFileDescriptor(), f.getStartOffset(), f.getLength());
                lector.setLooping(bucle);
                lector.setOnErrorListener((mp, que, extra) -> { fallo(); return true; });
                lector.setOnCompletionListener(mp -> {
                    if (lector == mp) terminar(true);
                });
                lector.setOnPreparedListener(mp -> {
                    if (lector != mp || canales.get(id) != this) return;
                    listo = true;
                    try {
                        mp.setVolume(izq, der);
                        mp.start();
                        if (velocidad != 1f) tono();
                        if (!anuncio) {
                            Log.i(TAG, "MediaPlayer playback started");
                            anuncio = true;
                        }
                    } catch (RuntimeException e) { fallo(); }
                });
                lector.prepareAsync();
            } catch (IOException | RuntimeException e) { fallo(); }
        }

        void fallo() {
            Log.w(TAG, "Game recording unavailable");
            terminar(false);
        }

        void terminar(boolean bien) {
            // Cerrar al saltar una frase, cambiar de pantalla o pausar no es una finalización.
            if (finVoz != null && archivo.startsWith("media/voces/") && canales.get(id) == this)
                finVoz.accept(bien ? id : -id);
            cerrar();
        }

        void tono() {
            try {
                lector.setPlaybackParams(new PlaybackParams().setSpeed(velocidad).setPitch(velocidad));
            } catch (RuntimeException ignored) {
                // El dispositivo puede no admitir alterar el tono. Se conserva la reproducción.
            }
        }

        void ajustar(JSONArray a) {
            float izquierda = (float)a.optDouble(2, 0.);
            float derecha = (float)a.optDouble(3, 0.);
            boolean volumen = izquierda != izq || derecha != der;
            izq = izquierda;
            der = derecha;
            float nueva = (float)Math.max(.5, Math.min(2., a.optDouble(4, 1.)));
            boolean cambio = Math.abs(nueva - velocidad) >= .015;
            if (cambio) velocidad = nueva;
            if (listo && lector != null) {
                try {
                    if (volumen) lector.setVolume(izq, der);
                    if (cambio) tono();
                } catch (RuntimeException e) { fallo(); }
            }
        }

        void cerrar() {
            if (lector == null) return;
            listo = false;
            lector.release();
            lector = null; // Una grabación acabada no se vuelve a abrir con el mismo identificador.
        }
    }

    void actualizar(JSONArray filas, LongConsumer finVoz) {
        if (filas == null) return;
        cola.post(() -> {
            Set<Long> actuales = new HashSet<>();
            for (int i = 0; i < filas.length() && i < 8; i++) {
                JSONArray a = filas.optJSONArray(i);
                if (a == null || !valida(a.optString(1))) continue;
                long id = a.optLong(0, -1);
                if (id > 0) actuales.add(id);
            }
            for (long id : new HashSet<>(canales.keySet())) {
                if (!actuales.contains(id)) canales.remove(id).cerrar();
            }
            for (int i = 0; i < filas.length() && i < 8; i++) {
                JSONArray a = filas.optJSONArray(i);
                if (a == null || !actuales.contains(a.optLong(0, -1))) continue;
                long id = a.optLong(0);
                String archivo = a.optString(1);
                Canal c = canales.get(id);
                if (c == null || !c.archivo.equals(archivo)) {
                    if (c != null) c.cerrar();
                    c = new Canal(id, archivo, finVoz);
                    canales.put(id, c);
                    c.ajustar(a);
                    c.abrir(a.optBoolean(5));
                } else {
                    c.ajustar(a);
                }
            }
        });
    }

    void detener() {
        cola.post(() -> {
            for (Canal c : canales.values()) c.cerrar();
            canales.clear();
            anuncio = false;
        });
    }

    void cerrar() {
        detener();
        hilo.quitSafely();
    }
}
