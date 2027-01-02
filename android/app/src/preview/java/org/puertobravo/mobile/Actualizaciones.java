package org.puertobravo.mobile;

import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.net.ConnectivityManager;
import android.net.Uri;
import android.os.Build;
import android.os.SystemClock;
import android.provider.Settings;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.Arrays;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.function.BiConsumer;
import javax.net.ssl.HttpsURLConnection;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Exclusivo del APK de GitHub. La red y la verificación nunca usan el hilo del juego. */
final class Actualizaciones {
    private static final ExecutorService RED = Executors.newSingleThreadExecutor();
    private static final String MODO = "modo";
    private static final int MANUAL = 0, AVISAR = 1, DESCARGAR = 2;
    private final PuertoBravo juego;
    private final SharedPreferences ajustes;
    private final File apk, temporal;
    private final int instalada;
    private PaqueteAndroid oferta, guardada;
    private String mensaje = "";
    private boolean ocupado;
    private volatile boolean cerrar, cancelar;
    private volatile int porcentaje = -1;

    Actualizaciones(PuertoBravo juego) {
        this.juego = juego;
        ajustes = juego.getSharedPreferences("actualizaciones", Context.MODE_PRIVATE);
        apk = ProveedorActualizacion.archivo(juego);
        temporal = new File(juego.getCacheDir(), "PuertoBravo.part.apk");
        int codigo;
        try { codigo = juego.getPackageManager().getPackageInfo(juego.getPackageName(), 0).versionCode; }
        catch (PackageManager.NameNotFoundException e) { codigo = -1; }
        instalada = codigo;
        if (!disponible()) return;
        int version = ajustes.getInt("version", 0);
        if (version > instalada && apk.isFile()) {
            try {
                guardada = new PaqueteAndroid(version, ajustes.getLong("bytes", 0),
                        PaqueteAndroid.enlace(version), ajustes.getString("sha", ""));
                if (guardada.bytes != apk.length()) guardada = null;
            } catch (IOException e) { guardada = null; }
        }
        if (guardada == null) apk.delete();
        RED.execute(temporal::delete);
        if (modo() != MANUAL) buscar(true);
    }

    boolean disponible() { return instalada > 0 && "org.puertobravo.mobile.preview2".equals(juego.getPackageName()); }
    void cerrar() { cerrar = true; }
    private int modo() { return ajustes.getInt(MODO, MANUAL); }

    private String detalle(PaqueteAndroid p) {
        return "Preview " + p.version + ", " + (p.bytes + 999999) / 1000000 + " MB";
    }

    String estado() {
        String s = Idioma.t("Updates");
        if (!mensaje.isEmpty()) s += ". " + Idioma.t(mensaje);
        if (ocupado) return porcentaje >= 0 ? s + " " + porcentaje + "%" : s;
        if (oferta != null) s += ". " + Idioma.t("Available") + " " + detalle(oferta);
        if (guardada != null) s += ". " + Idioma.t("Ready to install") + " " + detalle(guardada);
        return s;
    }

    void acciones(BiConsumer<String, Runnable> agregar) {
        if (ocupado) {
            agregar.accept(Idioma.t("Refresh progress"), juego::menuActualizaciones);
            agregar.accept(Idioma.t("Cancel"), () -> { cancelar = true; juego.menuActualizaciones(); });
            return;
        }
        if (guardada != null) {
            agregar.accept(Idioma.t("Save first. Open Android installer") + ". " + detalle(guardada), this::instalar);
            agregar.accept(Idioma.t("Remove downloaded APK"), () -> {
                borrar();
                mensaje = "";
                juego.menuActualizaciones();
            });
        }
        if (oferta != null) {
            PaqueteAndroid elegida = oferta;
            agregar.accept(Idioma.t("Download now, including on mobile data") + ". " + detalle(elegida),
                    () -> ejecutar("Downloading", () -> descargar(elegida, false)));
        }
        agregar.accept(Idioma.t("Check GitHub now"), () -> buscar(false));
        String[] modos = {"Manual only", "Check GitHub at startup", "Check at startup and download on unmetered networks"};
        for (int i = 0; i < modos.length; i++) {
            final int opcion = i;
            agregar.accept(Idioma.t(modos[i]) + ", " + Idioma.t(i == modo() ? "on" : "off"), () -> {
                ajustes.edit().putInt(MODO, opcion).apply();
                juego.menuActualizaciones();
            });
        }
    }

    private interface Tarea { Runnable hacer() throws Exception; }

    private void ejecutar(String titulo, Tarea tarea) {
        if (cerrar || ocupado) return;
        ocupado = true;
        cancelar = false;
        porcentaje = -1;
        mensaje = titulo;
        if (juego.portadaActiva()) juego.menuActualizaciones();
        RED.execute(() -> {
            Runnable fin;
            try { fin = tarea.hacer(); }
            catch (Exception e) { fin = () -> mensaje = "Update failed. Check connection and storage."; }
            Runnable resultado = fin;
            juego.runOnUiThread(() -> {
                if (cerrar) return;
                ocupado = false;
                mensaje = "";
                if (!cancelar) resultado.run();
                juego.cambioActualizaciones();
            });
        });
    }

    private void buscar(boolean automatica) {
        int anterior = guardada == null ? instalada : guardada.version;
        ejecutar("Checking GitHub", () -> {
            PaqueteAndroid nueva = consultar(anterior);
            if (nueva == null) return () -> {
                oferta = null;
                if (!automatica && guardada == null) mensaje = "Up to date";
            };
            if (automatica && modo() == DESCARGAR && sinTarifa()) {
                juego.runOnUiThread(() -> {
                    oferta = nueva;
                    mensaje = "Downloading";
                    if (!cerrar) juego.cambioActualizaciones();
                });
                return descargar(nueva, true);
            }
            return () -> oferta = nueva;
        });
    }

    private boolean sinTarifa() {
        ConnectivityManager red = juego.getSystemService(ConnectivityManager.class);
        return red != null && red.getActiveNetwork() != null && !red.isActiveNetworkMetered();
    }

    private void continuar() throws IOException {
        if (cerrar || cancelar) throw new IOException("Cancelada");
    }

    private HttpsURLConnection abrir(String enlace, boolean paquete) throws IOException {
        URL url = new URL(enlace);
        for (int paso = 0; paso < 4; paso++) {
            continuar();
            HttpsURLConnection con = (HttpsURLConnection) url.openConnection();
            try {
                con.setConnectTimeout(15000);
                con.setReadTimeout(25000);
                con.setInstanceFollowRedirects(false);
                con.setUseCaches(false);
                con.setRequestProperty("User-Agent", "PuertoBravo-Android");
                con.setRequestProperty("Accept", paquete ? "application/octet-stream" : "application/vnd.github+json");
                con.setRequestProperty("Accept-Encoding", "identity");
                int codigo = con.getResponseCode();
                if (codigo == 200) return con;
                String ruta = con.getHeaderField("Location");
                if (!paquete || ruta == null || !(codigo == 301 || codigo == 302 || codigo == 303 ||
                        codigo == 307 || codigo == 308)) throw new IOException("HTTP " + codigo);
                url = new URL(url, ruta);
                if (!PaqueteAndroid.destino(url)) throw new IOException("Servidor");
            } catch (IOException | RuntimeException e) {
                con.disconnect();
                throw e;
            }
            con.disconnect();
        }
        throw new IOException("Redirecciones");
    }

    private PaqueteAndroid consultar(int anterior) throws IOException, JSONException {
        HttpsURLConnection con = abrir(PaqueteAndroid.API, false);
        ByteArrayOutputStream datos = new ByteArrayOutputStream();
        try (InputStream entrada = con.getInputStream()) {
            byte[] bloque = new byte[16384];
            int n;
            while ((n = entrada.read(bloque)) != -1) {
                continuar();
                if (datos.size() + n > 4 * 1024 * 1024) throw new IOException("Catálogo");
                datos.write(bloque, 0, n);
            }
        } finally { con.disconnect(); }
        return CatalogoAndroid.elegir(new JSONArray(datos.toString(StandardCharsets.UTF_8.name())), anterior);
    }

    private Runnable descargar(PaqueteAndroid p, boolean automatica) throws Exception {
        continuar();
        if (apk.getParentFile().getUsableSpace() < p.bytes + 64L * 1024 * 1024)
            return () -> { oferta = p; mensaje = "Not enough free space"; };
        long[] proxima = {0};
        HttpsURLConnection con = abrir(p.url, true);
        try {
            long n = con.getContentLengthLong();
            if (n >= 0 && n != p.bytes) throw new IOException("Tamaño");
            try (InputStream entrada = con.getInputStream(); FileOutputStream salida = new FileOutputStream(temporal)) {
                p.verificar(entrada, salida, total -> {
                    continuar();
                    long ahora = SystemClock.elapsedRealtime();
                    if (automatica && ahora >= proxima[0]) {
                        if (!sinTarifa()) throw new IOException("Tarifa");
                        proxima[0] = ahora + 500;
                    }
                    porcentaje = (int) (total * 100 / p.bytes);
                });
            }
            verificarFirma(temporal, p);
            continuar();
            Files.move(temporal.toPath(), apk.toPath(), StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
            ajustes.edit().putInt("version", p.version).putLong("bytes", p.bytes).putString("sha", p.sha).apply();
            juego.runOnUiThread(() -> {
                if (!cerrar) { oferta = null; guardada = p; }
            });
            return () -> {};
        } finally {
            con.disconnect();
            temporal.delete();
        }
    }

    @SuppressWarnings("deprecation")
    private Signature[] firmas(PackageInfo info) {
        if (Build.VERSION.SDK_INT >= 28)
            return info.signingInfo == null ? null : info.signingInfo.getApkContentsSigners();
        return info.signatures;
    }

    @SuppressWarnings("deprecation")
    private void verificarFirma(File fichero, PaqueteAndroid p) throws Exception {
        PackageManager gestor = juego.getPackageManager();
        int banderas = Build.VERSION.SDK_INT >= 28 ? PackageManager.GET_SIGNING_CERTIFICATES : PackageManager.GET_SIGNATURES;
        PackageInfo actual = gestor.getPackageInfo(juego.getPackageName(), banderas);
        PackageInfo nueva = gestor.getPackageArchiveInfo(fichero.getAbsolutePath(), banderas);
        if (nueva == null || !actual.packageName.equals(nueva.packageName) || nueva.versionCode != p.version ||
                nueva.versionCode <= actual.versionCode || firmas(actual) == null || firmas(actual).length != 1 ||
                !Arrays.equals(firmas(actual), firmas(nueva))) throw new IOException("Firma del APK");
    }

    private void borrar() {
        guardada = null;
        apk.delete();
        ajustes.edit().remove("version").remove("bytes").remove("sha").apply();
    }

    private void instalar() {
        if (!juego.getPackageManager().canRequestPackageInstalls()) {
            mensaje = "Allow this app in Android, then choose Install again.";
            juego.menuActualizaciones();
            abrirAndroid(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + juego.getPackageName())));
            return;
        }
        PaqueteAndroid paquete = guardada;
        ejecutar("Checking APK", () -> {
            try (FileInputStream entrada = new FileInputStream(apk)) {
                paquete.verificar(entrada, new OutputStream() {
                    @Override public void write(int b) {}
                    @Override public void write(byte[] b, int i, int n) {}
                }, total -> { continuar(); porcentaje = (int) (total * 100 / paquete.bytes); });
                verificarFirma(apk, paquete);
            } catch (Exception e) {
                return () -> { borrar(); mensaje = "APK verification failed"; };
            }
            return () -> {
                if (juego.enActualizaciones())
                    abrirAndroid(new Intent(Intent.ACTION_VIEW)
                            .setDataAndType(ProveedorActualizacion.uri(juego), ProveedorActualizacion.TIPO)
                            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION));
            };
        });
    }

    private void abrirAndroid(Intent intent) {
        try { juego.startActivity(intent); }
        catch (RuntimeException e) { mensaje = "Android installer unavailable"; juego.cambioActualizaciones(); }
    }
}
