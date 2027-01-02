package org.puertobravo.mobile;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import java.io.File;
import java.io.FileNotFoundException;

/** Concede al instalador acceso temporal de lectura a un solo APK del caché privado. */
public final class ProveedorActualizacion extends ContentProvider {
    static final String TIPO = "application/vnd.android.package-archive";
    static Uri uri(Context c) { return Uri.parse("content://" + c.getPackageName() + ".updates/PuertoBravo.apk"); }
    static File archivo(Context c) { return new File(c.getCacheDir(), "PuertoBravo.apk"); }

    @Override public boolean onCreate() { return true; }
    @Override public String getType(Uri u) { return uri(getContext()).equals(u) ? TIPO : null; }
    @Override public ParcelFileDescriptor openFile(Uri u, String modo) throws FileNotFoundException {
        if (!"r".equals(modo) || getType(u) == null) throw new FileNotFoundException();
        return ParcelFileDescriptor.open(archivo(getContext()), ParcelFileDescriptor.MODE_READ_ONLY);
    }
    @Override public Cursor query(Uri u, String[] campos, String filtro, String[] args, String orden) {
        if (getType(u) == null) return null;
        if (campos == null) campos = new String[]{OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE};
        MatrixCursor tabla = new MatrixCursor(campos);
        File apk = archivo(getContext());
        if (apk.isFile()) {
            MatrixCursor.RowBuilder fila = tabla.newRow();
            for (String campo : campos) {
                if (OpenableColumns.DISPLAY_NAME.equals(campo)) fila.add(apk.getName());
                else if (OpenableColumns.SIZE.equals(campo)) fila.add(apk.length());
                else fila.add(null);
            }
        }
        return tabla;
    }
    @Override public Uri insert(Uri u, ContentValues v) { throw new UnsupportedOperationException(); }
    @Override public int update(Uri u, ContentValues v, String f, String[] a) { throw new UnsupportedOperationException(); }
    @Override public int delete(Uri u, String f, String[] a) { throw new UnsupportedOperationException(); }
}
