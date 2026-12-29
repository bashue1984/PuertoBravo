package org.puertobravo.mobile;

import android.app.Activity;
import android.content.Context;
import android.content.res.AssetFileDescriptor;
import android.content.res.AssetManager;
import android.media.AudioAttributes;
import android.media.SoundPool;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.util.Log;
import android.util.SparseArray;

import org.json.JSONArray;
import org.json.JSONObject;
import java.io.File;
import java.io.FileDescriptor;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.function.IntConsumer;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Voz y señales cortas. La actividad llama a los métodos públicos en el hilo principal. */
public final class Sonido {
    private static final String TAG = "PuertoBravo";
    private static final int CANALES = 8;
    private static final int HZ = 24000;
    private static final int MAX_ORIGINALES = 24;
    private static final int MAX_CARGAS = 8;
    private static final Pattern ORIGINAL = Pattern.compile("pb/([a-zA-Z0-9_-]{1,96})(?:\\.flac)?");
    private static final String[] NOMBRES = {
        "menu", "aceptar", "cancelar", "paso", "pared", "error",
        "objetivo", "dinero", "llegada", "coche", "agua"
    };

    private final Handler principal = new Handler(Looper.getMainLooper());
    private final ArrayDeque<String> mensajes = new ArrayDeque<>();
    private TextToSpeech voz;
    private boolean lista, motorListo;
    private final Runnable sinVoz;
    private boolean avisado;

    private void avisarFallo() {
        if (!cerrado && !avisado) {
            avisado = true;
            sinVoz.run();
        }
    }

    void callar() {
        mensajes.clear();
        if (lista) voz.stop();
    }
    private long secuencia;
    private boolean pausa;
    private volatile boolean cerrado;

    private final SoundPool sonidos;
    private final Canales largos;
    private final Motores motores;
    private JSONArray paisaje;
    private int portadaActual;
    private String subtitulo = "";
    private boolean escuchaCorta;

    public void entorno(JSONObject vista) {
        if (cerrado || pausa) return;
        if (vista.optBoolean("grabada")) {
            callar();
            subtitulo = vista.optString("texto");
        } else if (vista.has("opciones")) {
            subtitulo = "";
        }
        if (vista.has("entorno")) {
            paisaje = vista.optJSONArray("entorno");
            aplicarPaisaje();
        }
        JSONArray lista = vista.optJSONArray("precarga");
        if (lista != null) {
            for (int i = 0; i < lista.length() && i < 6; ++i) {
                String ruta = lista.optString(i);
                if (Canales.valida(ruta)) pedirOriginal("pb/" + ruta);
            }
        }
    }

    void portada(File raiz) {
        if (cerrado || pausa) return;
        final int n = ++portadaActual;
        generador.execute(() -> {
            JSONArray lista = MusicaPortada.leer(recursos, raiz);
            if (lista != null) principal.post(() -> {
                if (!cerrado && !pausa && n == portadaActual) largos.actualizar(lista);
            });
        });
    }

    // Volver a aplicar la última selección al completar una carga, sin esperar otro paso.
    private void aplicarPaisaje() {
        if (paisaje == null) return;
        motores.preparar();
        JSONArray otros = new JSONArray();
        for (int i = 0; i < paisaje.length() && i < CANALES; ++i) {
            JSONArray fila = paisaje.optJSONArray(i);
            if (fila == null) continue;
            String ruta = fila.optString(1);
            long id = fila.optLong(0, -1);
            if (id > 0 && fila.optBoolean(5) && fila.optBoolean(6) && Canales.valida(ruta)
                    && motores.poner(id, "pb/" + ruta, (float)fila.optDouble(2, 0.),
                        (float)fila.optDouble(3, 0.), (float)fila.optDouble(4, 1.))) continue;
            otros.put(fila);
        }
        motores.terminar();
        largos.actualizar(otros);
    }

    public void detenerJuego() {
        subtitulo = "";
        ++portadaActual;
        paisaje = null;
        if (!cerrado) {
            motores.detener();
            largos.detener();
        }
    }

    private final AssetManager recursos;
    private final ExecutorService generador = Executors.newSingleThreadExecutor(
        tarea -> new Thread(tarea, "PuertoBravo-audio"));
    private final SparseArray<String> cargando = new SparseArray<>();
    private final Map<String, Integer> muestras = new HashMap<>();
    private final LinkedHashMap<String, Integer> originales = new LinkedHashMap<>(32, .75f, true);
    private final Set<String> pedidos = new HashSet<>();
    private final Map<String, IntConsumer> pendientes = new HashMap<>();

    public Sonido(Activity activity, Runnable sinVoz) {
        this.sinVoz = sinVoz;
        Context contexto = activity.getApplicationContext();
        recursos = contexto.getAssets();
        largos = new Canales(recursos, () -> principal.post(() -> {
            if (!subtitulo.isEmpty()) decir(subtitulo, true);
        }));
        sonidos = new SoundPool.Builder().setMaxStreams(2 * CANALES)
            .setAudioAttributes(new AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_GAME)
                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build())
            .build();
        motores = new Motores(new Motores.Salida() {
            public Integer pedir(String nombre) { return pedirOriginal(nombre); }
            public int iniciar(int muestra, float izq, float der, float tono) {
                return sonidos.play(muestra, izq, der, 2, -1, tono);
            }
            public void cambiar(int flujo, float izq, float der, float tono) {
                sonidos.setVolume(flujo, izq, der);
                sonidos.setRate(flujo, tono);
            }
            public void parar(int flujo) { sonidos.stop(flujo); }
        });
        sonidos.setOnLoadCompleteListener((pool, id, estado) -> cargado(id, estado));
        generador.execute(() -> preparar(contexto.getCacheDir()));
        // Un motor ausente puede devolver el error desde el propio constructor.
        voz = new TextToSpeech(contexto, estado -> principal.post(() -> iniciarVoz(estado)));
    }

    void cambiarIdioma() {
        callar();
        avisado = false;
        if (motorListo) iniciarVoz(TextToSpeech.SUCCESS);
    }

    private boolean vozLocal(Voice v) {
        return v != null && !v.isNetworkConnectionRequired()
            && (v.getFeatures() == null || !v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED));
    }

    private void iniciarVoz(int estado) {
        if (cerrado) return;
        motorListo = estado == TextToSpeech.SUCCESS;
        if (motorListo) {
            // Puede faltar la voz por defecto aunque otra variante local ya esté instalada.
            Voice anterior = voz.getVoice();
            lista = voz.setLanguage(Idioma.locale()) >= 0 && vozLocal(voz.getVoice())
                && Idioma.codigo().equals(voz.getVoice().getLocale().getLanguage());
            if (!lista) {
                Set<Voice> opciones = voz.getVoices();
                if (opciones != null) for (Voice v : opciones) {
                    if (vozLocal(v) && Idioma.codigo().equals(v.getLocale().getLanguage()) && voz.setVoice(v) == TextToSpeech.SUCCESS) {
                        lista = true;
                        break;
                    }
                }
                // Conservar una voz local para que se pueda volver al selector.
                if (!lista) {
                    lista = vozLocal(anterior) && voz.setVoice(anterior) == TextToSpeech.SUCCESS;
                    if (!lista && opciones != null) for (Voice v : opciones) {
                        if (vozLocal(v) && voz.setVoice(v) == TextToSpeech.SUCCESS) {
                            lista = true;
                            break;
                        }
                    }
                    avisarFallo();
                }
            }
        }
        Log.i(TAG, Idioma.locale().getDisplayLanguage(Locale.ENGLISH)
            + (lista ? " TTS initialized" : " TTS unavailable"));
        if (!lista) {
            mensajes.clear();
            avisarFallo();
            return;
        }
        voz.setOnUtteranceProgressListener(new UtteranceProgressListener() {
            private boolean primero = true;
            @Override public synchronized void onStart(String id) {
                if (primero) {
                    primero = false;
                    Log.i(TAG, "Speech synthesis started");
                }
            }
            @Override public void onDone(String id) {}
            @Override public void onError(String id) {
                principal.post(Sonido.this::avisarFallo);
            }
        });
        voz.setAudioAttributes(new AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY)
            .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());
        while (!mensajes.isEmpty()) decir(mensajes.removeFirst(), false);
    }

    public boolean disponibles() {
        return lista;
    }

    public void decir(String texto, boolean interrumpir) {
        if (cerrado || pausa || voz == null || texto == null || texto.trim().isEmpty()) return;
        if (!lista) {
            if (interrumpir) mensajes.clear();
            if (mensajes.size() >= 8) mensajes.removeFirst();
            mensajes.addLast(texto);
            return;
        }
        int modo = interrumpir ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD;
        int limite = TextToSpeech.getMaxSpeechInputLength();
        for (int inicio = 0; inicio < texto.length();) {
            int fin = Math.min(inicio + limite, texto.length());
            if (fin < texto.length()) {
                int espacio = texto.lastIndexOf(' ', fin - 1);
                if (espacio > inicio + limite / 2) fin = espacio + 1;
                if (Character.isHighSurrogate(texto.charAt(fin - 1))) fin--;
            }
            if (voz.speak(texto.substring(inicio, fin), modo, null, Long.toString(++secuencia))
                    == TextToSpeech.ERROR) avisarFallo();
            inicio = fin;
            modo = TextToSpeech.QUEUE_ADD;
        }
    }

    private void preparar(File directorio) {
        for (String nombre : NOMBRES) {
            if (cerrado) return;
            File archivo = null;
            try {
                archivo = File.createTempFile("pb-", ".wav", directorio);
                try (FileOutputStream salida = new FileOutputStream(archivo)) {
                    salida.write(generar(nombre));
                }
                try (FileInputStream entrada = new FileInputStream(archivo)) {
                    cargar(nombre, entrada.getFD(), 0, archivo.length());
                }
            } catch (IOException e) {
                Log.w(TAG, "No se pudo preparar la señal " + nombre, e);
            } finally {
                if (archivo != null && !archivo.delete()) Log.w(TAG, "Señal temporal sin borrar");
            }
        }
    }

    private void cargarOriginal(String nombre) {
        if (cerrado) return;
        String ruta = nombre.startsWith("pb/media/") ? nombre.substring(3)
                : "sonidos/" + nombre.substring(3) + ".ogg";
        try (AssetFileDescriptor f = recursos.openFd(ruta)) {
            cargar(nombre, f.getFileDescriptor(), f.getStartOffset(), f.getLength());
        } catch (IOException e) {
            // No todos los packs traen las mismas señales.
            principal.post(() -> terminarCarga(nombre, 0));
        }
    }

    private void cargar(String nombre, FileDescriptor fd, long inicio, long longitud) {
        // SoundPool duplica el descriptor. La notificación puede llegar enseguida.
        synchronized (cargando) {
            if (cerrado) return;
            int id = sonidos.load(fd, inicio, longitud, 1);
            if (id != 0) cargando.put(id, nombre);
            else principal.post(() -> terminarCarga(nombre, 0));
        }
    }

    private void cargado(int id, int estado) {
        if (cerrado) return;
        String nombre;
        synchronized (cargando) {
            nombre = cargando.get(id);
            cargando.remove(id);
        }
        if (nombre == null) return;
        if (estado != 0) sonidos.unload(id);
        terminarCarga(nombre, estado == 0 ? id : 0);
    }

    private void terminarCarga(String nombre, int id) {
        if (cerrado) return;
        if (pedidos.remove(nombre)) {
            // El ID cero también se guarda para evitar abrir un archivo ausente a cada paso.
            originales.put(nombre, id);
            if (originales.size() > MAX_ORIGINALES) {
                for (java.util.Iterator<Map.Entry<String, Integer>> i = originales.entrySet().iterator(); i.hasNext();) {
                    Map.Entry<String, Integer> antiguo = i.next();
                    if (motores.ocupado(antiguo.getKey())) continue;
                    if (antiguo.getValue() != 0) sonidos.unload(antiguo.getValue());
                    i.remove();
                    break;
                }
            }
        } else {
            muestras.put(nombre, id);
        }
        if (!pausa && motores.ocupado(nombre)) aplicarPaisaje();
        IntConsumer pendiente = pendientes.remove(nombre);
        if (!pausa && id != 0 && pendiente != null) pendiente.accept(id);
    }

    private Integer pedirOriginal(String clave) {
        Integer id = originales.get(clave);
        if (id == null && !pedidos.contains(clave)) {
            if (pedidos.size() >= MAX_CARGAS) return 0;
            pedidos.add(clave);
            generador.execute(() -> cargarOriginal(clave));
        }
        return id;
    }

    public void efecto(String nombre, float volumen, float balance, float velocidad) {
        if (cerrado || pausa || nombre == null || volumen <= 0 || !Float.isFinite(volumen)
                || !Float.isFinite(balance) || !Float.isFinite(velocidad)) return;
        Integer id;
        if (nombre.startsWith("pb/")) {
            String clave;
            if (nombre.startsWith("pb/media/")) {
                if (!Canales.valida(nombre.substring(3))) return;
                clave = nombre;
            } else {
                Matcher coincidencia = ORIGINAL.matcher(nombre);
                if (!coincidencia.matches()) return;
                clave = "pb/" + coincidencia.group(1);
            }
            id = pedirOriginal(clave);
            nombre = clave;
        } else {
            id = muestras.get(nombre);
            if (id == null && !java.util.Arrays.asList(NOMBRES).contains(nombre)) return;
        }
        if (id == null) {
            // Nunca reproducir una cola de pasos atrasados al terminar la carga.
            long cuando = SystemClock.elapsedRealtime();
            pendientes.put(nombre, muestra -> {
                if (SystemClock.elapsedRealtime() - cuando < 300)
                    reproducir(muestra, volumen, balance, velocidad);
            });
        } else if (id != 0) {
            reproducir(id, volumen, balance, velocidad);
        }
    }

    private void reproducir(int id, float volumen, float balance, float velocidad) {
        double angulo = (1 + Math.max(-1, Math.min(1, balance))) * Math.PI / 4;
        float nivel = Math.min(1, volumen);
        float izquierda = nivel * (float) Math.cos(angulo);
        float derecha = nivel * (float) Math.sin(angulo);
        int canal = sonidos.play(id, izquierda, derecha, 1, 0, Math.max(0.5f, Math.min(2, velocidad)));
        if (canal != 0 && !escuchaCorta) {
            escuchaCorta = true;
            Log.i(TAG, "SoundPool playback started");
        }
    }

    public void pausar() {
        if (cerrado) return;
        pausa = true;
        detenerJuego();
        mensajes.clear();
        pendientes.clear();
        if (lista) voz.stop();
        // Al volver se oyen sólo las señales nuevas. No reanudar sonidos anteriores.
        sonidos.autoPause();
    }

    public void reanudar() {
        if (!cerrado) pausa = false;
    }

    public void cerrar() {
        if (cerrado) return;
        pausar();
        cerrado = true;
        largos.cerrar();
        lista = false;
        generador.shutdownNow();
        if (voz != null) voz.shutdown();
        voz = null;
        synchronized (cargando) {
            sonidos.setOnLoadCompleteListener(null);
            sonidos.release();
            cargando.clear();
        }
        muestras.clear();
        originales.clear();
        pedidos.clear();
    }

    // PCM mono de 16 bits. Cada capa tiene un ataque suave y un final a cero.
    private static byte[] generar(String nombre) {
        double[] pcm = new double[HZ / 2];
        int ms;
        switch (nombre) {
            case "paso":
                ms = 130;
                ruido(pcm, 0, 84, .31, .38);
                tono(pcm, 0, 95, 165, 78, .21);
                ruido(pcm, 48, 80, .15, .58);
                break;
            case "pared":
                ms = 190;
                tono(pcm, 0, 153, 242, 126, .48);
                tono(pcm, 0, 72, 527, 353, .16);
                tono(pcm, 82, 105, 152, 123, .21);
                break;
            case "menu":
                ms = 52;
                tono(pcm, 0, 52, 960, 730, .29);
                break;
            case "aceptar":
                ms = 184;
                tono(pcm, 0, 100, 587, 587, .32);
                tono(pcm, 66, 118, 880, 880, .36);
                break;
            case "cancelar":
                ms = 160;
                tono(pcm, 0, 88, 660, 660, .3);
                tono(pcm, 54, 106, 440, 440, .32);
                break;
            case "error":
                ms = 230;
                for (int t : new int[]{0, 130}) {
                    tono(pcm, t, 100, 222, 170, .37);
                    tono(pcm, t, 95, 666, 510, .13);
                }
                break;
            case "objetivo":
                ms = 215;
                tono(pcm, 0, 128, 700, 1330, .42);
                tono(pcm, 123, 92, 1330, 1330, .22);
                break;
            case "dinero":
                ms = 260;
                tono(pcm, 0, 115, 1680, 1680, .32);
                tono(pcm, 0, 76, 3220, 3220, .13);
                tono(pcm, 76, 184, 2100, 2100, .31);
                break;
            case "llegada":
                ms = 394;
                tono(pcm, 0, 150, 523, 523, .36);
                tono(pcm, 90, 150, 659, 659, .36);
                tono(pcm, 180, 214, 784, 784, .42);
                break;
            case "coche":
                ms = 375;
                for (int i = 1; i <= 4; i++)
                    tono(pcm, 0, ms, 91 * i, 202 * i, .34 / i);
                ruido(pcm, 0, ms, .12, .18);
                break;
            case "agua":
                ms = 300;
                ruido(pcm, 0, ms, .32, .5);
                tono(pcm, 22, 95, 431, 815, .18);
                tono(pcm, 140, 130, 355, 656, .21);
                break;
            default:
                throw new IllegalArgumentException(nombre);
        }
        int muestras = ms * HZ / 1000;
        int bytes = 2 * muestras;
        ByteBuffer wav = ByteBuffer.allocate(44 + bytes).order(ByteOrder.LITTLE_ENDIAN);
        wav.putInt(0x46464952).putInt(36 + bytes).putInt(0x45564157); // RIFF y WAVE
        wav.putInt(0x20746d66).putInt(16).putShort((short) 1).putShort((short) 1);
        wav.putInt(HZ).putInt(HZ * 2).putShort((short) 2).putShort((short) 16);
        wav.putInt(0x61746164).putInt(bytes);
        for (int i = 0; i < muestras; i++)
            wav.putShort((short) (32767 * Math.max(-1, Math.min(1, pcm[i]))));
        return wav.array();
    }

    private static double envolvente(int i, int total) {
        double cola = 1.0 - (double) i / (total - 1);
        return Math.min(1, i * 500.0 / HZ) * cola * cola;
    }

    private static void tono(double[] pcm, int ms, int duracion, double bajo, double alto, double nivel) {
        int inicio = ms * HZ / 1000;
        int n = duracion * HZ / 1000;
        for (int i = 0; i < n; i++) {
            double fase = i * (bajo + (alto - bajo) * i / (2 * n)) / HZ;
            pcm[inicio + i] += nivel * envolvente(i, n) * Math.sin(2 * Math.PI * fase);
        }
    }

    private static void ruido(double[] pcm, int ms, int duracion, double nivel, double filtro) {
        Random azar = new Random(ms + duracion);
        int inicio = ms * HZ / 1000;
        int n = duracion * HZ / 1000;
        double valor = 0;
        for (int i = 0; i < n; i++) {
            valor += filtro * (2 * azar.nextDouble() - 1 - valor);
            pcm[inicio + i] += nivel * envolvente(i, n) * valor;
        }
    }
}
