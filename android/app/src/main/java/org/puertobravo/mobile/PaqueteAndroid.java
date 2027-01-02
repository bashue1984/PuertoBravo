package org.puertobravo.mobile;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.URL;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Reglas del canal de pruebas. Nunca seguir un enlace arbitrario de las notas. */
final class PaqueteAndroid {
    static final String REPO = "bashue1984/PuertoBravo";
    static final String API = "https://api.github.com/repos/" + REPO + "/releases?per_page=10";
    private static final Pattern ETIQUETA = Pattern.compile("android-preview-([1-9][0-9]{0,5})");
    final int version;
    final long bytes;
    final String url, sha;

    static int version(String etiqueta) {
        Matcher m = ETIQUETA.matcher(etiqueta);
        return m.matches() ? Integer.parseInt(m.group(1)) : -1;
    }

    static String nombre(int numero) { return "PuertoBravo-Android-preview-" + numero + ".apk"; }

    static String enlace(int numero) {
        return "https://github.com/" + REPO + "/releases/download/android-preview-" + numero + "/" + nombre(numero);
    }

    PaqueteAndroid(int numero, long bytes, String enlace, String firma) throws IOException {
        if (numero < 1 || numero > 999999 || bytes < 1 || bytes > 2147483647L ||
                !enlace(numero).equals(enlace) || !firma.matches("sha256:[a-f0-9]{64}"))
            throw new IOException("APK");
        this.version = numero;
        this.bytes = bytes;
        this.url = enlace;
        this.sha = firma;
    }

    static boolean destino(URL destino) {
        String dominio = destino.getHost();
        return "https".equals(destino.getProtocol()) && destino.getUserInfo() == null &&
                (destino.getPort() == -1 || destino.getPort() == 443) &&
                ("release-assets.githubusercontent.com".equals(dominio) ||
                 "objects.githubusercontent.com".equals(dominio));
    }

    interface Progreso { void comprobar(long enviados) throws IOException; }

    void verificar(InputStream entrada, OutputStream salida, Progreso progreso) throws IOException {
        MessageDigest resumen;
        try { resumen = MessageDigest.getInstance("SHA-256"); }
        catch (NoSuchAlgorithmException e) { throw new IOException(e); }
        byte[] bloque = new byte[128 * 1024];
        long total = 0;
        int n;
        while ((n = entrada.read(bloque)) != -1) {
            total += n;
            if (total > bytes) throw new IOException("Tamaño");
            progreso.comprobar(total);
            resumen.update(bloque, 0, n);
            salida.write(bloque, 0, n);
        }
        StringBuilder real = new StringBuilder("sha256:");
        for (byte b : resumen.digest()) real.append(String.format(Locale.ROOT, "%02x", b & 255));
        if (total != bytes || !sha.contentEquals(real)) throw new IOException("SHA-256");
    }
}
