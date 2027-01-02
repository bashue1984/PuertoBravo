package org.puertobravo.mobile;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.net.URL;
import java.nio.charset.StandardCharsets;

public final class PruebaActualizacion {
    private static final String HUELLA = "sha256:ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
    private static final String RUTA = "https://github.com/bashue1984/PuertoBravo/releases/download/android-preview-21/PuertoBravo-Android-preview-21.apk";
    private interface Caso { void ejecutar() throws IOException; }

    private static void rechazar(Caso prueba) throws IOException {
        try { prueba.ejecutar(); }
        catch (IOException previsto) { return; }
        throw new AssertionError("Se aceptó una descarga no válida");
    }

    private static void enviar(String contenido, PaqueteAndroid paquete, boolean cancelar) throws IOException {
        byte[] entrada = contenido.getBytes(StandardCharsets.UTF_8);
        ByteArrayOutputStream salida = new ByteArrayOutputStream();
        paquete.verificar(new ByteArrayInputStream(entrada), salida, enviados -> {
            if (cancelar) throw new IOException("Cancelada");
        });
        assert java.util.Arrays.equals(entrada, salida.toByteArray());
    }

    public static void main(String[] args) throws Exception {
        assert PaqueteAndroid.version("android-preview-21") == 21;
        for (String etiqueta : new String[]{"v1.8.11.1", "android-preview-02", "android-preview-2147483648",
                "ANDROID-PREVIEW-21", "android-preview-21-dev", "android-preview-21/otra"})
            assert PaqueteAndroid.version(etiqueta) == -1 : etiqueta;
        PaqueteAndroid p = new PaqueteAndroid(21, 3, RUTA, HUELLA);
        enviar("abc", p, false);
        rechazar(() -> enviar("abc", p, true));
        rechazar(() -> enviar("ab", p, false));
        rechazar(() -> enviar("abd", p, false));
        rechazar(() -> enviar("abcd", p, false));
        rechazar(() -> new PaqueteAndroid(20, 3, RUTA, HUELLA));
        rechazar(() -> new PaqueteAndroid(21, 0, RUTA, HUELLA));
        rechazar(() -> new PaqueteAndroid(21, 1L << 31, RUTA, HUELLA));
        rechazar(() -> new PaqueteAndroid(21, 3, RUTA, ""));
        rechazar(() -> new PaqueteAndroid(21, 3, RUTA.replace("bashue1984", "otro"), HUELLA));
        assert PaqueteAndroid.destino(new URL("https://release-assets.githubusercontent.com/apk?ejemplo"));
        for (String ruta : new String[]{"http://objects.githubusercontent.com/prueba", "https://otro.com/",
                "https://objects.githubusercontent.com.otro.com/", "https://otro@objects.githubusercontent.com/",
                "https://objects.githubusercontent.com:8080/"}) assert !PaqueteAndroid.destino(new URL(ruta));
        System.out.println("Canal Android, origen, tamaño, SHA-256 y cancelación correctos");
    }
}
