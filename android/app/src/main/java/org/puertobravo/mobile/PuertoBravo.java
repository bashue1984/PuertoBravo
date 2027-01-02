package org.puertobravo.mobile;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.graphics.Typeface;
import android.os.*;
import android.text.InputType;
import android.util.Log;
import android.view.*;
import android.view.accessibility.AccessibilityManager;
import android.view.accessibility.AccessibilityEvent;
import android.view.inputmethod.EditorInfo;
import android.widget.*;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import org.json.*;
import java.util.*;
import java.util.concurrent.Executors;
import java.util.concurrent.ExecutorService;
import static org.puertobravo.mobile.Controles.*;

/** Una partida por modo, siempre en el mismo hilo de Python. */
public final class PuertoBravo extends Activity {
    private static final ExecutorService MOTOR=Executors.newSingleThreadExecutor();
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final Map<Integer,String> pulsadas=new HashMap<>();
    private final HistorialAvisos historial=new HistorialAvisos();
    private Controles c;
    private Sonido sonido;
    private AccessibilityManager lector;
    private LinearLayout raiz, zona, acciones, cruceta, barra, pie;
    private TextView pistaGestos;
    private ScrollView pagina;
    private TextView titulo, mensaje;
    private EditText entrada;
    private String modo="", firma="", ultimo="", pantalla="";
    private int generacion, enCurso;
    private boolean activo, reloj, pendiente, panel, inicializando, caminar;
    private String locutor="";
    private JSONObject vista;
    private JSONObject vozAplazada;
    private String filaMenu="";
    private int versionFoco;
    private AlertDialog ventana, ventanaActualizaciones;
    private Actualizaciones actualizaciones;
    private Button botonActualizaciones;
    private Gestos gestos;
    private ToqueDirecto mixto;
    // Con el lector pausado algunos servicios siguen escuchando eventos de selección.
    // El cursor hablado ya lee esos cambios. Con exploración táctil, conservar todos los eventos nativos.
    private final View.AccessibilityDelegate sinEco = new View.AccessibilityDelegate() {
        @Override public boolean onRequestSendAccessibilityEvent(ViewGroup padre, View hijo, AccessibilityEvent ev) {
            if (navegacionHablada()) {
                switch (ev.getEventType()) {
                    case AccessibilityEvent.TYPE_VIEW_SELECTED:
                    case AccessibilityEvent.TYPE_VIEW_CLICKED:
                    case AccessibilityEvent.TYPE_VIEW_SCROLLED:
                        Log.i("PuertoBravo", "Game speech, skipped redundant navigation event");
                        return false;
                }
            }
            return super.onRequestSendAccessibilityEvent(padre, hijo, ev);
        }
    };
    private boolean directo, falloVoz;
    private boolean posiciones = true, detalles, anunciarVersion;
    private boolean subtitulos = true, seguidas;
    boolean contarOpciones() { return posiciones; }
    String ayudaFila(Object clave) {
        if (!detalles || vista == null || !(clave instanceof String)) return "";
        JSONObject ayudas = vista.optJSONObject("ayudas");
        return ayudas == null ? "" : ayudas.optString((String)clave);
    }
    private final AyudaVoz ayudaVoz=new AyudaVoz();
    private static boolean historiaAbierta;
    private TextView guia;
    private Button usarGestos;
    private final TecladoFisico tecladoFisico = new TecladoFisico(this::presentarControles, this::soltar);
    private final AccessibilityManager.TouchExplorationStateChangeListener ruta = valor -> {
        if(!valor && directo){
            directo=false;
            getPreferences(MODE_PRIVATE).edit().putBoolean("directo8",false).apply();
        }
        cambiarRuta();
    };

    boolean enPortada(){return modo.isEmpty();}
    boolean navegacionHablada(){return !explora();}
    boolean usaGestos(){return !directo && navegacionHablada();}
    void ordenPortada(List<Button> botones){
        if(enPortada() && botones.remove(usarGestos))botones.add(usarGestos);
    }
    boolean puedeCaminar(){return !enPortada() && !inicializando && caminar && !panel;}
    // Solo el toque directo y el lector de pantalla requieren la cruceta y las dos barras.
    void presentarControles(){
        if(enPortada()){
            if(usarGestos!=null)usarGestos.setVisibility(directo && !explora()?View.VISIBLE:View.GONE);
            return;
        }
        boolean libre=gestos.moviendo() && navegacionHablada();
        int visibilidad=usaGestos() || libre?View.GONE:View.VISIBLE;
        acciones.setVisibility(libre?View.GONE:View.VISIBLE);
        barra.setVisibility(visibilidad);
        pie.setVisibility(visibilidad);
        cruceta.setVisibility(tecladoFisico.presente() && !explora()?View.GONE:visibilidad);
        pistaGestos.setVisibility(usaGestos() || libre?View.VISIBLE:View.GONE);
        if(libre)pistaGestos.setText(guiaMovimiento());
    }
    int totalFilas(){return vista==null?0:vista.optInt("totalFilas");}
    void indicador(String posicion,boolean movimiento){
        if(enPortada() || !usaGestos() || pistaGestos==null)return;
        if(movimiento){
            pistaGestos.setText(guiaMovimiento());
            return;
        }
        pistaGestos.setText(posicion+"  ·  "+Idioma.t("Swipe left or right. Double tap to choose. Swipe up for actions, down for back.")+
            (caminar?" "+Idioma.t("Hold still for movement."):""));
    }
    private String ayudaBotones(){
        return Idioma.t("Tap a button, or swipe left or right and double tap anywhere to choose. Drag slowly to scroll.");
    }
    private String guiaRadar(boolean vehiculos){
        return Idioma.t("Top third. Swipe left or right with two fingers for radar. Double tap to mark. Triple tap for auto-walk or autopilot.")+" "+
            Idioma.t("Middle third. Double tap with three fingers to reload.")+" "+
            (vehiculos?Idioma.t("Middle third. Double tap to attack. Hold the second tap to keep firing.")+" "+
                Idioma.t("Bottom third. Double tap to enter, break in or leave a vehicle.")+" "+
                Idioma.t("Driving, bottom third. Triple tap for a shift. Swipe with two fingers up for speed, down for driving style, left for windows or right for radio."):
                Idioma.t("Below the top third, double tap to attack. Hold the second tap to keep firing."));
    }
    private String guiaMovimiento(){
        if(enOrbita())return Idioma.t("Start swipes below the top third to move. Swipe three fingers right for orbital actions.")+" "+
            Idioma.t("At the top, swipe with one finger to scan and two fingers up or down to change radar category.");
        if(admiteRadar())return Idioma.t("Start swipes below the top third to move. Swipe three fingers right for the phone.")+" "+Idioma.t("At the top, swipe with one finger to scan and two fingers up or down to change radar category.");
        return Idioma.t("Swipe to move. Keep your finger down to keep moving. Lift to stop.")+" "+
            (enHistoria()?Idioma.t("Double tap to attack. Hold the second tap to keep firing."):
             Idioma.t("Double tap for controls."))+" "+Idioma.t("Hold still for Quick actions.");
    }
    void avisoMovimiento(){leerControl(guiaMovimiento());}
    private String ayudaGestos(){
        String portada=Idioma.t("On the home screen, hold still to restore spoken gestures. For direct touch, open quick actions.");
        String botones=directo && !explora()?ayudaBotones():
            Idioma.t("Swipe right or left through controls. Double tap anywhere to choose. Tap once to silence game speech. Drag slowly over a choice to hear it. Lift, then double tap to choose.");
        if(enOrbita())return botones+" "+guiaMovimiento()+" "+
            Idioma.t("Top third. Swipe left or right with two fingers for radar. Double tap to mark. Triple tap for auto-walk or autopilot.")+" "+
            Idioma.t("Tap with two fingers to interact. In combat, swipe two fingers left or right in the middle to select an enemy. Hold them still there to hear the target.")+" "+
            Idioma.t("Choose Controls for buttons. In Quick actions choose Movement to return.");
        return botones+" "+Idioma.t("In menus, swipe up for Quick actions and down for Back.")+" "+portada+" "+
            Idioma.t("Start swipes below the top third to move. Swipe three fingers right for the phone.")+" "+
            Idioma.t("At the top, swipe with one finger to scan and two fingers up or down to change radar category.")+" "+
            guiaRadar(true)+" "+
            Idioma.t("On foot, swipe two fingers in the bottom third. Right for inventory, left for location, up to adopt a dog or search by scent, down for the dog menu.")+" "+
            Idioma.t("Swipe four fingers left for the previous announcement or right for the next.")+" "+
            Idioma.t("Tap with two fingers to interact. In the middle, swipe two fingers right to target, left for the next weapon, up to crouch or down for slow motion.")+" "+
            Idioma.t("Swipe three fingers anywhere. Right for the phone, left for Places and GPS, up for Quick actions, down for Pause or Back.")+" "+
            Idioma.t("Hold two fingers still at the top for GPS, in the middle for the mission objective or at the bottom for status.")+" "+
            Idioma.t("Choose Controls for buttons. In Quick actions choose Movement to return.");
    }
    private String bienvenida(){
        String nombre = "Puerto Bravo";
        if (anunciarVersion) {
            try {
                String version = getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
                if (version != null && !version.isEmpty()) nombre += " " + version;
            } catch (android.content.pm.PackageManager.NameNotFoundException ignorada) {
                // La portada puede abrirse aunque el gestor de paquetes no responda.
            }
        }
        return nombre + ". " + indicaciones();
    }
    private String indicaciones(){
        if(explora())return Idioma.t("Use your screen reader to select controls.");
        if(directo)return Idioma.t("Direct touch. Hold anywhere on this home screen for spoken gestures.")+" "+ayudaBotones();
        return Idioma.t("Spoken gestures.")+" "+Idioma.t("Play Puerto Bravo selected. Swipe right or left. Double tap anywhere to choose. Swipe up for quick actions.");
    }
    private void sinVoz(){
        falloVoz=true;
        if(activo && !explora()){
            if(!sonido.disponibles())ayudaVoz.reproducir(this);
            if(guia!=null)guia.setText(avisoVoz());
            Toast.makeText(this,avisoVoz(),Toast.LENGTH_LONG).show();
        }
    }
    private void vozRecuperada(){
        ayudaVoz.parar();
        falloVoz=false;
        actualizarGuia();
    }
    private String avisoVoz(){
        if(sonido.disponibles())return Idioma.t("Using a different offline voice. Install a voice for your language in Android settings.");
        return Idioma.t("Game speech is unavailable. Install an offline voice in Android text to speech settings, or use your screen reader. Hold one finger on the home screen to retry.");
    }
    private void actualizarGuia(){
        if(guia!=null)guia.setText(falloVoz && !explora()?avisoVoz():indicaciones());
    }
    // Mantener pulsado siempre recupera la voz, aunque ya se estuviera en este modo.
    void recuperarGestos(){
        if(explora() || !enPortada() || panel)return;
        sonido.efecto("aceptar",.45f,0,1);
        elegirToque(false);
    }
    private void elegirToque(boolean botones){
        if(explora() || !enPortada())return;
        directo=botones;
        getPreferences(MODE_PRIVATE).edit().putBoolean("directo8",directo).apply();
        cambiarRuta();
    }
    private void cambiarRuta(){
        mixto.cancelar();
        ui.removeCallbacks(restaurar);
        ayudaVoz.parar();
        // No cortar el arranque del sintetizador si se repite el gesto.
        if(explora())sonido.callar();
        else sonido.reintentarVoz();
        gestos.suspender();
        if(entrada!=null){
            entrada.setShowSoftInputOnFocus(!usaGestos());
            if(usaGestos())ocultarTeclado();
        }
        if(enPortada()){
            actualizarGuia();
            ultimo=bienvenida();
        }
        Button elegida=filaElegida();
        gestos.pantalla(raiz,enPortada()?null:acciones,elegida);
        if(ventana!=null && ventana.isShowing())gestos.abrir(ventana.getWindow().getDecorView());
        if(activo && explora() && !panel && elegida!=null){
            // Al mostrar de nuevo todas las filas, la elegida puede quedar fuera de pantalla.
            elegida.post(()->{
                if(!activo || panel || !explora() || elegida!=gestos.actual() ||
                        !elegida.isAttachedToWindow() || !elegida.isShown())return;
                elegida.requestRectangleOnScreen(new android.graphics.Rect(0,0,elegida.getWidth(),elegida.getHeight()),true);
                if(!elegida.performAccessibilityAction(android.view.accessibility.AccessibilityNodeInfo.ACTION_ACCESSIBILITY_FOCUS,null))
                    hablar(gestos.etiqueta());
            });
        }else if(activo)hablar(enPortada()?ultimo:usaGestos()?Idioma.t("Spoken gestures.")+" "+gestos.etiqueta():ultimo);
    }
    void leerControl(String texto){hablar(texto);}
    void repetirMensaje(){leerControl(ultimo);}
    void silenciarLectura(){if(!explora())sonido.callar();}
    void historialAviso(int paso){
        leerControl(historial.repasar(paso, SystemClock.elapsedRealtime(), Idioma.t("No messages yet."),
                Idioma.t("First message"), Idioma.t("Last message")));
    }
    void instrucciones(){leerControl(ayudaGestos());}
    private Button filaElegida(){
        return acciones==null || filaMenu.isEmpty()?null:(Button)acciones.findViewWithTag(filaMenu);
    }
    boolean seleccionar(String clave){
        // Al arrastrar, el motor mueve el cursor sin devolver una pantalla nueva.
        if(!enviar("foco:"+clave.substring(5)))return false;
        filaMenu=clave;
        return true;
    }
    // En el menú real, el motor lleva el cursor, la locución y el efecto de las flechas.
    // Los gestos de portada y de los cuadros Android usan su propio cursor.
    private boolean teclaMenu(String tecla){
        if(panel || !enHistoria() || inicializando || entrada!=null || vista==null || caminar)return false;
        String fila=filaMenu;
        if(!fila.startsWith("fila:"))return false;
        int limite=fila.lastIndexOf(':');
        if(limite<=5)return false;
        enviar("barrido:"+fila.substring(5,limite)+":"+tecla);
        return true;
    }
    boolean navegarMenu(int paso){
        if(teclaMenu(paso>0?"down":"up"))return true;
        sonido.efecto("menu",.55f,0,1);
        return false;
    }
    boolean confirmarMenu(){return teclaMenu("return");}
    String teclaAtaque(){return vista!=null && vista.optBoolean("enVehiculo")?"lctrl":"space";}
    boolean enOrbita(){return enHistoria() && vista!=null && vista.optBoolean("orbital");}
    boolean admiteRadar(){return enHistoria() && vista!=null && vista.optBoolean("radar");}
    boolean accesoVehiculo(){return admiteRadar() && vista.optBoolean("accesoVehiculo");}
    boolean conduciendo(){return accesoVehiculo() && vista.optBoolean("conduciendo");}
    void navegar(String tecla){
        if(!puedeCaminar() || !admiteRadar())return;
        Log.d("PuertoBravo","Navigation gesture "+tecla);
        enviar("calle:tecla:"+tecla);
    }
    void accesoHistoria(String tecla){if(puedeCaminar() && enHistoria())enviar("calle:tecla:"+tecla);}
    void objetivo(){accesoHistoria("q");}
    boolean paso(String tecla, boolean mantener){
        if(!puedeCaminar())return false;
        if(modo.equals("original")){
            Log.d("PuertoBravo","Movement gesture down "+tecla);
            enviar((mantener?"calle:pulsar:":"calle:tecla:")+tecla);
            return false;
        }
        enviar(Teclas.rumbo(tecla));
        return mantener;
    }
    void interactuar(){
        if(puedeCaminar() && modo.equals("original"))enviar("calle:tecla:return");
    }
    boolean enHistoria(){return modo.equals("original");}
    void finPaso(String tecla){
        if(modo.equals("original")){
            Log.d("PuertoBravo","Movement gesture up "+tecla);
            enviar("soltar:"+tecla);
        }
    }
    void retroceder(){
        if(ventana!=null){cerrarPanel();gestos.foco();}
        else if(enPortada())instrucciones();
        else volver();
    }
    private void ocultarTeclado(){
        ((android.view.inputmethod.InputMethodManager)getSystemService(INPUT_METHOD_SERVICE))
            .hideSoftInputFromWindow(entrada.getWindowToken(),0);
    }
    private float toqueX,toqueY;
    private final Runnable restaurar=()->{
        if(!activo || !directo || explora() || !enPortada() || panel)return;
        // Cancelar el toque normal para que levantar el dedo no abra un botón.
        long ahora=SystemClock.uptimeMillis();
        MotionEvent cancelar=MotionEvent.obtain(ahora,ahora,MotionEvent.ACTION_CANCEL,toqueX,toqueY,0);
        super.dispatchTouchEvent(cancelar);
        cancelar.recycle();
        recuperarGestos();
    };
    @Override public boolean dispatchTouchEvent(MotionEvent e){
        if(gestos==null || explora())return super.dispatchTouchEvent(e);
        if(!directo)return gestos.procesar(e);
        if(enPortada()){
            if(e.getActionMasked()==MotionEvent.ACTION_DOWN){
                toqueX=e.getX();toqueY=e.getY();
                ui.removeCallbacks(restaurar);
                ui.postDelayed(restaurar,620);
            }else if(e.getActionMasked()!=MotionEvent.ACTION_MOVE ||
                Math.hypot(e.getX()-toqueX,e.getY()-toqueY)>c.dp(15))ui.removeCallbacks(restaurar);
        }
        return mixto.procesar(e,super::dispatchTouchEvent,puedeCaminar() && enHistoria());
    }
    // Las ventanas de diálogo reciben sus propios eventos antes de la actividad.
    private final class Cuadro extends AlertDialog {
        Cuadro(String nombre){
            super(PuertoBravo.this);
            setTitle(nombre);
            setButton(BUTTON_NEGATIVE,Idioma.t("Close"),(android.content.DialogInterface.OnClickListener)null);
        }
        @Override public boolean dispatchTouchEvent(MotionEvent e){
            if(explora())return super.dispatchTouchEvent(e);
            if(!directo)return gestos.procesar(e);
            return mixto.procesar(e,super::dispatchTouchEvent,false);
        }
    }
    private void accionRapida(LinearLayout lista, String nombre, Runnable accion){
        c.accion(lista,nombre,()->{
            cerrarPanel();
            accion.run();
        });
    }
    void rapidas(){
        LinearLayout lista=c.caja(false);
        accionRapida(lista,Idioma.t("Repeat message"),this::repetirMensaje);
        if(!historial.isEmpty()){
            accionRapida(lista,Idioma.t("Previous announcement"),()->historialAviso(-1));
            accionRapida(lista,Idioma.t("Next announcement"),()->historialAviso(1));
        }
        accionRapida(lista,Idioma.t("Speech settings"),this::ajustesVoz);
        if(!enPortada())accionRapida(lista,Idioma.t("Keys"),this::atajos);
        if(vista!=null && vista.has("seleccion")){
            accionRapida(lista,Idioma.t("Adjust left"),()->enviar("tecla:left"));
            accionRapida(lista,Idioma.t("Adjust right"),()->enviar("tecla:right"));
        }
        if(puedeCaminar() && !explora())
            accionRapida(lista,Idioma.t(gestos.moviendo()?"Controls":"Movement"),gestos::alternarMovimiento);
        // Las acciones de Android no son filas del menú original. Seguir ofreciéndolas
        // aunque las flechas nativas envuelvan la selección de la primera a la última.
        if(vista!=null && vista.has("seleccion")){
            JSONArray opciones=vista.optJSONArray("opciones");
            if(opciones!=null)for(int i=0;i<opciones.length();i++){
                JSONArray par=opciones.optJSONArray(i);
                if(par==null)continue;
                String k=par.optString(0);
                if(k.equals("audio") || k.equals("tecla:shift+h"))
                    accionRapida(lista,par.optString(1),()->enviar(k));
            }
        }
        if(!enPortada()){
            accionRapida(lista,Idioma.t("Status"),()->enviar("estado"));
            if(modo.equals("original") && caminar){
                accionRapida(lista,Idioma.t("Interact"),this::aceptar);
                if(enOrbita()){
                    JSONArray opciones=vista.optJSONArray("opciones");
                    if(opciones!=null)for(int i=0;i<opciones.length();i++){
                        JSONArray par=opciones.optJSONArray(i);
                        if(par==null)continue;
                        String k=par.optString(0);
                        if(k.equals("tecla:m") || k.equals("tecla:i") || k.equals("tecla:j") ||
                                k.equals("tecla:n") || k.equals("tecla:c") || k.equals("tecla:backspace"))
                            accionRapida(lista,par.optString(1),()->enviar(k));
                    }
                }else{
                    accionRapida(lista,Idioma.t("Phone"),()->enviar("tecla:m"));
                    accionRapida(lista,Idioma.t("Inventory"),()->enviar("tecla:i"));
                    accionRapida(lista,Idioma.t("Talk (J)"),()->enviar("tecla:j"));
                    accionRapida(lista,Idioma.t("Read location"),()->enviar("tecla:c"));
                    accionRapida(lista,Idioma.t("Quick save"),()->enviar("tecla:f5"));
                }
            }
            accionRapida(lista,Idioma.t("Game help"),()->enviar("ayuda"));
            accionRapida(lista,Idioma.t("Home"),this::inicio);
        }
        accionRapida(lista,Idioma.t("Gesture help"),this::instrucciones);
        if(enPortada() && !explora())accionRapida(lista,Idioma.t(directo?"Use spoken gestures":"Direct touch"),()->elegirToque(!directo));
        ScrollView scroll=new ScrollView(this);
        scroll.addView(lista);
        mostrarPanel(Idioma.t("Quick actions"),scroll);
    }
    private void mostrarLista(String titulo, LinearLayout lista) {
        ScrollView scroll = new ScrollView(this);
        scroll.addView(lista);
        mostrarPanel(titulo, scroll);
    }
    private String canalVoz(Locucion.Canal canal) {
        if (canal == Locucion.Canal.GPS) return Idioma.t("GPS voice");
        if (canal == Locucion.Canal.AVISOS) return Idioma.t("Event voice");
        return Idioma.t("Main voice");
    }
    private String porDefecto(Locucion.Canal canal) {
        return canal == Locucion.Canal.PRINCIPAL || !sonido.voz().motor(canal).isEmpty()
                ? Idioma.t("Automatic") : Idioma.t("Use main voice");
    }
    private String motorActual(Locucion.Canal canal) {
        VozAndroid voz = sonido.voz();
        String motor = voz.motor(canal);
        if (motor.isEmpty() && canal != Locucion.Canal.PRINCIPAL) return Idioma.t("Use main engine");
        String etiqueta = motor.isEmpty() || "*".equals(motor)
                ? Idioma.t("System default") : voz.motores().getOrDefault(motor, motor);
        return voz.fallido(canal) ? etiqueta + ", " + Idioma.t("Unavailable") : etiqueta;
    }
    private void motoresVoz(Locucion.Canal canal) {
        LinearLayout lista = c.caja(false);
        boolean principal = canal == Locucion.Canal.PRINCIPAL;
        if (!principal) accionRapida(lista, Idioma.t("Use main engine"), () -> asignarMotor(canal, ""));
        accionRapida(lista, Idioma.t("System default"), () -> asignarMotor(canal, principal ? "" : "*"));
        for (Map.Entry<String,String> motor : sonido.voz().motores().entrySet())
            accionRapida(lista, motor.getValue(), () -> asignarMotor(canal, motor.getKey()));
        mostrarLista(canalVoz(canal) + ", " + Idioma.t("Speech engine") + ", " + motorActual(canal), lista);
    }
    private void asignarMotor(Locucion.Canal canal, String motor) {
        sonido.voz().motor(canal, motor);
        ajustesVoz(canalVoz(canal) + ". " + motorActual(canal));
    }
    private void vocesLocales(Locucion.Canal canal) {
        LinearLayout lista = c.caja(false);
        accionRapida(lista, porDefecto(canal), () -> asignarVoz(canal, ""));
        for (Map.Entry<String,String> voz : sonido.voz().voces(canal).entrySet())
            accionRapida(lista, voz.getValue(), () -> asignarVoz(canal, voz.getKey()));
        mostrarLista(canalVoz(canal), lista);
    }
    private void asignarVoz(Locucion.Canal canal, String voz) {
        sonido.voz().elegir(canal, voz);
        ajustesVoz(canalVoz(canal) + ". " + sonido.voz().voces(canal).getOrDefault(voz, porDefecto(canal)));
    }
    private String nombreVelocidad(Locucion.Canal canal) {
        return canalVoz(canal) + ", " + Idioma.t("Speech rate");
    }
    private void velocidades(Locucion.Canal canal) {
        LinearLayout lista = c.caja(false);
        int actual = sonido.voz().velocidad(canal);
        for (int paso : new int[]{1, -1, 10, -10}) {
            int valor = actual + paso;
            if (valor != Locucion.velocidadValida(valor)) continue;
            accionRapida(lista, (paso > 0 ? "+" : "") + paso + "%, " + valor + "%", () -> {
                sonido.voz().ajustarVelocidad(canal, valor);
                velocidades(canal);
            });
        }
        for (int valor : new int[]{50, 65, 75, 90, 100, 110, 125, 150, 175, 200, 250, 300,
                                   350, 400, 450, 500, 550, 600, 650, 700, 750, 800, 850, 900, 950, 1000}) {
            accionRapida(lista, valor + "%", () -> {
                sonido.voz().ajustarVelocidad(canal, valor);
                ajustesVoz(nombreVelocidad(canal) + ", " + valor + "%");
            });
        }
        mostrarLista(nombreVelocidad(canal) + ", " + sonido.voz().velocidad(canal) + "%", lista);
    }
    private void ajustesVoz() { ajustesVoz(""); }
    private void ajustesVoz(String aviso) {
        if (panel) return;
        String indice = Idioma.t("Announce menu positions");
        String ayuda = Idioma.t("Detailed option descriptions");
        LinearLayout lista = c.caja(false);
        accionRapida(lista, indice + ", " + Idioma.t(posiciones ? "on" : "off"), () -> {
            posiciones = !posiciones;
            getPreferences(MODE_PRIVATE).edit().putBoolean("posiciones", posiciones).apply();
            ajustesVoz();
        });
        String version = Idioma.t("Announce version at startup");
        accionRapida(lista, version + ", " + Idioma.t(anunciarVersion ? "on" : "off"), () -> {
            anunciarVersion = !anunciarVersion;
            getPreferences(MODE_PRIVATE).edit().putBoolean("anunciarVersion", anunciarVersion).apply();
            if (enPortada()) ultimo = bienvenida();
            ajustesVoz(version + ", " + Idioma.t(anunciarVersion ? "on" : "off"));
        });
        accionRapida(lista, ayuda + ", " + Idioma.t(detalles ? "on" : "off"), () -> {
            detalles = !detalles;
            getPreferences(MODE_PRIVATE).edit().putBoolean("detalles", detalles).apply();
            ajustesVoz(ayuda + ", " + Idioma.t(detalles ? "on" : "off"));
        });
        String leer = Idioma.t("Read story subtitles aloud");
        String seguir = Idioma.t("Auto-advance story lines");
        accionRapida(lista, leer + ", " + Idioma.t(subtitulos ? "on" : "off"), () -> {
            subtitulos = !subtitulos;
            getPreferences(MODE_PRIVATE).edit().putBoolean("subtitulos", subtitulos).apply();
            ajustesVoz(leer + ", " + Idioma.t(subtitulos ? "on" : "off"));
        });
        accionRapida(lista, seguir + ", " + Idioma.t(seguidas ? "on" : "off"), () -> {
            seguidas = !seguidas;
            getPreferences(MODE_PRIVATE).edit().putBoolean("seguidas", seguidas).apply();
            ajustesVoz(seguir + ", " + Idioma.t(seguidas ? "on" : "off"));
        });
        for (Locucion.Canal canal : Locucion.Canal.values()) {
            if (!explora()) sonido.voz().preparar(canal);
            String nombre = sonido.voz().elegida(canal);
            String elegida = sonido.voz().voces(canal).getOrDefault(nombre,
                    nombre.isEmpty() ? porDefecto(canal) : nombre);
            accionRapida(lista, canalVoz(canal) + ", " + Idioma.t("Speech engine") + ", " + motorActual(canal),
                    () -> motoresVoz(canal));
            accionRapida(lista, canalVoz(canal) + ", " + elegida, () -> vocesLocales(canal));
            accionRapida(lista, nombreVelocidad(canal) + ", " + sonido.voz().velocidad(canal) + "%",
                    () -> velocidades(canal));
        }
        if (explora() || sonido.voz().voces(Locucion.Canal.PRINCIPAL).isEmpty())
            accionRapida(lista, Idioma.t("Offline voices are available when game speech is active."), this::ajustesVoz);
        mostrarLista((aviso.isEmpty() ? "" : aviso + ". ") + Idioma.t("Speech settings"), lista);
    }
    private void mostrarPanel(String nombre, ScrollView scroll){
        Cuadro d=new Cuadro(nombre);
        d.setView(scroll);
        abrirVentana(d);
        if(navegacionHablada())leerControl(nombre+". "+gestos.etiqueta()+" "+Idioma.t("Swipe down to close."));
    }
    private void cerrarPanel(){
        AlertDialog d=ventana;
        if(d==null)return;
        ventana=null;
        panel=false;
        if (d == ventanaActualizaciones) ventanaActualizaciones = null;
        mixto.cancelar();
        gestos.cerrar(d.getWindow().getDecorView());
        d.dismiss();
    }

    @Override protected void onCreate(Bundle guardado) {
        super.onCreate(guardado);
        Idioma.cargar(this,getPreferences(MODE_PRIVATE).getString("idioma","en"));
        lector=(AccessibilityManager)getSystemService(ACCESSIBILITY_SERVICE);
        c=new Controles(this);
        // Una selección de toque directo en las vistas previas antiguas no debe silenciar los gestos al actualizar.
        directo=getPreferences(MODE_PRIVATE).getBoolean("directo8",false);
        posiciones=getPreferences(MODE_PRIVATE).getBoolean("posiciones",true);
        detalles=getPreferences(MODE_PRIVATE).getBoolean("detalles",false);
        anunciarVersion=getPreferences(MODE_PRIVATE).getBoolean("anunciarVersion",false);
        subtitulos=getPreferences(MODE_PRIVATE).getBoolean("subtitulos",true);
        seguidas=getPreferences(MODE_PRIVATE).getBoolean("seguidas",false);
        gestos=new Gestos(this,c);
        mixto=new ToqueDirecto(ui,gestos,c);
        sonido=new Sonido(this,this::sinVoz,this::vozRecuperada);
        actualizaciones = new Actualizaciones(this);
        raiz=c.caja(false);
        raiz.setAccessibilityDelegate(sinEco);
        raiz.setGravity(Gravity.TOP);
        raiz.setBackgroundColor(FONDO);
        if (Build.VERSION.SDK_INT>=30) {
            getWindow().setDecorFitsSystemWindows(false);
            raiz.setOnApplyWindowInsetsListener((v,ins)->{
                android.graphics.Insets i=ins.getInsets(WindowInsets.Type.systemBars()|
                    WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
                v.setPadding(i.left,i.top,i.right,i.bottom);
                return ins;
            });
        } else raiz.setFitsSystemWindows(true);
        setContentView(raiz);
        inicio();
        lector.addTouchExplorationStateChangeListener(ruta);
    }

    private void nuevaPagina() {
        pagina=new ScrollView(this);
        pagina.setFillViewport(false);
        raiz.addView(pagina,new LinearLayout.LayoutParams(-1,0,1));
        zona=c.caja(false);
        int m=c.dp(16);
        zona.setPadding(m,c.dp(8),m,c.dp(28));
        pagina.addView(zona,new ScrollView.LayoutParams(-1,-2));
    }
    private void inicio(){
        historial.clear();
        mixto.cancelar();
        gestos.suspender();
        soltar();
        if(modo.equals("original")) enviar("pausa");
        generacion++;
        sonido.detenerJuego();
        acciones=null; caminar=false;
        barra=pie=cruceta=null;
        pistaGestos=null;
        modo=""; reloj=false; pantalla=""; panel=false; inicializando=false;
        pendiente=false; enCurso=0; firma=""; vista=null; vozAplazada=null; filaMenu=""; entrada=null;
        ui.removeCallbacks(pulso);
        raiz.removeAllViews();
        nuevaPagina();
        CharSequence etiqueta = getApplicationInfo().loadLabel(getPackageManager());
        TextView marca=c.texto("LEY DEL ASFALTO     /     " + etiqueta,13,MENTA,true);
        marca.setLetterSpacing(.08f);
        c.poner(zona,marca,15);
        TextView principal=c.texto("Puerto Bravo",40,TEXTO,true);
        principal.setTypeface(Typeface.create("sans-serif-black",0));
        c.titulo(principal);
        c.poner(zona,principal,4);
        Costa costa=new Costa(this);
        c.poner(zona,costa,12);
        costa.getLayoutParams().height=c.dp(138);
        guia=c.texto("",16,MENTA,false);
        actualizarGuia();
        c.poner(zona,guia,8);
        usarGestos=c.accion(zona,Idioma.t("Use spoken gestures"),this::recuperarGestos);
        c.poner(zona,c.boton(Idioma.t("Play Puerto Bravo"),SOL,()->abrir("original")),20);
        c.poner(zona,c.texto(Idioma.t("Start or load the original offline story. Experimental."),16,SUAVE,false),7);
        c.poner(zona,c.boton(Idioma.t("Guided city walk"),MENTA,()->abrir("paseo")),18);
        c.poner(zona,c.texto(Idioma.t("Follow street directions, deliver parcels and explore eight maps. Saves automatically."),16,SUAVE,false),7);
        c.accion(zona,Idioma.t("Language")+"  ·  "+Idioma.nombre(Idioma.codigo()),this::idiomas);
        c.accion(zona,Idioma.t("Help and credits"),this::acerca);
        if (actualizaciones.disponible())
            botonActualizaciones = c.accion(zona, actualizaciones.estado(), this::menuActualizaciones);
        c.poner(zona,c.texto(Idioma.t("Community edition  /  Offline"),14,SUAVE,false),15);
        gestos.pantalla(raiz,null,null);
        ultimo=bienvenida();
        if(activo){
            sonido.portada(getFilesDir());
            hablar(ultimo);
        }
    }
    boolean portadaActiva() { return enPortada() && activo; }

    boolean enActualizaciones() { return portadaActiva() && ventana != null && ventana == ventanaActualizaciones; }

    void menuActualizaciones() {
        if (!portadaActiva()) return;
        if (enActualizaciones()) cerrarPanel();
        LinearLayout lista = c.caja(false);
        actualizaciones.acciones((nombre, accion) -> accionRapida(lista, nombre, accion));
        mostrarLista(actualizaciones.estado(), lista);
        ventanaActualizaciones = ventana;
    }

    void cambioActualizaciones() {
        if (botonActualizaciones != null) botonActualizaciones.setText(actualizaciones.estado());
        if (enActualizaciones()) menuActualizaciones();
        else if (portadaActiva() && !panel && !actualizaciones.estado().equals(Idioma.t("Updates")))
            hablar(actualizaciones.estado(), false);
    }

    private void idiomas(){
        LinearLayout lista=c.caja(false);
        for(String codigo : Idioma.CODIGOS){
            accionRapida(lista,Idioma.opcion(codigo),()->cambiarIdioma(codigo));
        }
        ScrollView scroll=new ScrollView(this);
        scroll.addView(lista);
        mostrarPanel(Idioma.t("Language"),scroll);
    }
    private void cambiarIdioma(String codigo){
        if(codigo.equals(Idioma.codigo()))return;
        if(!historiaAbierta){aplicarIdioma(codigo);return;}
        LinearLayout lista=c.caja(false);
        accionRapida(lista,Idioma.t("Keep current language"),this::repetirMensaje);
        accionRapida(lista,Idioma.t("Change language"),()->aplicarIdioma(codigo));
        ScrollView scroll=new ScrollView(this);
        scroll.addView(lista);
        mostrarPanel(Idioma.t("Changing language closes both modes. Save your story first."),scroll);
    }
    private void aplicarIdioma(String codigo){
        Idioma.cargar(this,codigo);
        getPreferences(MODE_PRIVATE).edit().putString("idioma",Idioma.codigo()).apply();
        historiaAbierta=false;
        falloVoz=false;
        ayudaVoz.parar();
        sonido.cambiarIdioma();
        inicio();
    }
    private void acerca(){
        String creditos="Puerto Bravo by Héctor J. Benítez Corredera and contributors. https://github.com/hxebolax/PuertoBravo\n\n"+
            "Adapted for Android by the Puerto Bravo community with OpenAI Codex. Original maps, sounds and game code used under Creative Commons Attribution-NonCommercial 4.0 International. https://creativecommons.org/licenses/by-nc/4.0/";
        creditos+="\n\nMeridiano, CC BY 3.0 https://creativecommons.org/licenses/by/3.0/\n"+
            "Robot Blip and Robot Blip 2 by Marianne Gagnon, https://soundbible.com/1682-Robot-Blip.html and https://soundbible.com/1669-Robot-Blip-2.html\n"+
            "Power Failure by Mike Koenig, https://soundbible.com/1610-fower-failure.html";
        String t=ayudaGestos()+" In the guided walk, double tap to get the controls back. For names choose a letter with Next character or Next group, return to Add and double tap. Choose Submit when done.\n\n"+
            "Play Puerto Bravo opens the original offline menus. Select an option by touch or use the arrows and Select. Use Back to go up one level. Save in the game before closing it. Home returns to the launcher.\n\n"+
            "Talk or vehicle jobs sends J. Choose Vehicle windows to speak to someone in another vehicle. Find Toilets under Inventory when bathroom needs are on. During prison waits choose Toilets directly, or press I. To reach a marked destination with the teleport cheat, choose Teleport to target. In prison, choose Select target, then Talk to target or nearest person.\n\n"+
            "For a postponed mission choose Phone, then Available missions. Select the postponed offer to get directions, or to accept at the door. Inside a shop use Indoor landmarks, Interact and movement mode.\n\n"+
            "Guided city walk has an independent save. Choose Courier jobs for your first delivery. Follow the route one step at a time, or use the compass. East sounds on your right, west on your left.\n\n"+
            "With TalkBack, swipe between controls and double-tap to activate. The game speaks through Android if touch exploration is off. Repeat reads the latest message. Keys includes shortcuts and recent messages. A hardware keyboard also works.\n\n"+
            "In the story, open Options, then Game audio to select a sound pack, story voices, street ambience, music and radio. This offline build has no multiplayer, desktop updater or voice generator.\n\n";
        if(!"en".equals(Idioma.codigo())){
            t=ayudaGestos()+"\n\n"+Idioma.t("Choose a character, then Add. Find Submit to finish.")+"\n\n"+
                Idioma.t("Save your story before closing. The guided walk saves independently. Open Options, then Game audio for music, sound packs and recorded voices.")+"\n\n";
        }
        mostrar(Idioma.t("Help and credits"),t+creditos);
    }
    private void mostrar(String titulo,String texto) {
        Cuadro d=new Cuadro(titulo);
        d.setMessage(texto);
        abrirVentana(d);
        if(!explora()) hablar(titulo+". "+texto+(navegacionHablada()?" "+Idioma.t("Swipe down to close."):""));
    }
    private void abrirVentana(AlertDialog d) {
        mixto.cancelar();
        gestos.cancelar();
        soltar();
        panel=true;
        ventana=d;
        d.setOnDismissListener(x->{
            if(ventana==d){
                panel=false;ventana=null;
                gestos.cerrar(d.getWindow().getDecorView());
                mixto.cancelar();
                if(navegacionHablada() && activo)gestos.foco();
            }
        });
        d.getWindow().getDecorView().setAccessibilityDelegate(sinEco);
        d.show();
        gestos.abrir(d.getWindow().getDecorView());
    }
    private void abrir(String tipo){
        mixto.cancelar();
        gestos.suspender();
        guia=null;
        usarGestos=null;
        sonido.detenerJuego();
        generacion++; modo=tipo; inicializando=true;
        if(tipo.equals("original"))historiaAbierta=true;
        raiz.removeAllViews();
        historial.clear();
        barra=c.caja(true);
        barra.setPadding(c.dp(12),c.dp(6),c.dp(12),c.dp(4));
        c.accion(barra,Idioma.t("Home"),this::inicio);
        c.accion(barra,Idioma.t("Repeat"),()->hablar(ultimo));
        c.accion(barra,Idioma.t("Keys"),this::atajos);
        c.poner(raiz,barra,0);
        nuevaPagina();
        titulo=c.texto(tipo.equals("original")?"Puerto Bravo":Idioma.t("Guided city walk"),24,MENTA,true);
        c.titulo(titulo);
        c.poner(zona,titulo,4);
        mensaje=c.texto(Idioma.t("Opening the city…"),18,TEXTO,false);
        mensaje.setBackground(c.fondo(TARJETA,0));
        mensaje.setPadding(c.dp(13),c.dp(12),c.dp(13),c.dp(12));
        c.poner(zona,mensaje,10);
        cruceta=c.caja(false);
        c.poner(zona,cruceta,5);
        acciones=c.caja(false);
        c.poner(zona,acciones,3);
        pistaGestos=c.pista();
        c.poner(zona,pistaGestos,14);
        pie=c.caja(true);
        pie.setPadding(c.dp(12),0,c.dp(12),c.dp(6));
        c.accion(pie,Idioma.t("Back"),this::volver);
        c.accion(pie,Idioma.t("Status"),()->enviar("estado"));
        c.accion(pie,Idioma.t("Help"),()->enviar("ayuda"));
        c.poner(raiz,pie,0);
        gestos.pantalla(raiz,acciones,null);
        ultimo=mensaje.getText().toString();
        hablar(ultimo);
        enviar("inicio");
    }
    private boolean explora(){return lector.isEnabled() && lector.isTouchExplorationEnabled();}
    private void hablar(String texto){hablar(texto,true);}
    private void hablarJuego(JSONObject v, String texto, boolean interrumpir) {
        JSONArray fragmentos = v.optJSONArray("locuciones");
        if (explora() || fragmentos == null || fragmentos.length() == 0 ||
                !v.optBoolean("calle") || !texto.equals(v.optString("texto"))) {
            hablar(texto, interrumpir);
            return;
        }
        for (int i = 0; i < fragmentos.length(); i++) {
            JSONArray parte = fragmentos.optJSONArray(i);
            if (parte == null) continue;
            String tipo = parte.optString(0);
            Locucion.Canal canal = "gps".equals(tipo) ? Locucion.Canal.GPS :
                "avisos".equals(tipo) ? Locucion.Canal.AVISOS : Locucion.Canal.PRINCIPAL;
            hablar(parte.optString(1), interrumpir && i == 0, canal);
        }
    }
    private void hablar(String texto,boolean interrumpir) {
        hablar(texto, interrumpir, Locucion.Canal.PRINCIPAL);
    }
    private void hablar(String texto,boolean interrumpir, Locucion.Canal canal) {
        if(!activo || texto==null || texto.trim().isEmpty())return;
        boolean usarLector=explora();
        String siguiente=usarLector?"touch exploration":"Android TTS";
        if(!locutor.equals(siguiente)){
            locutor=siguiente;
            Log.i("PuertoBravo","Speech route: "+locutor);
        }
        if(usarLector) raiz.announceForAccessibility(texto);
        else sonido.decir(texto,interrumpir,canal);
    }
    private static final double FOTOGRAMA_MS=1000.0/24;
    private double proximoPulso;
    private final Runnable pulso=new Runnable(){
        @Override public void run(){
            if(!activo || modo.isEmpty() || !reloj)return;
            // Un pulso ya enviado al abrir Acciones rápidas puede traer otra frase.
            // Python sólo envía el canal una vez. Recuperarlo al cerrar el último panel.
            if(!panel && vozAplazada!=null && !pendiente && enCurso==0){
                if(vozAplazada==vista){
                    sonido.entorno(vozAplazada);
                    if(subtitulos)hablar(vozAplazada.optString("texto"));
                }
                vozAplazada=null;
            }
            boolean calle=caminar && enHistoria();
            if(!calle || panel){
                proximoPulso=0;
                if(!panel && !pendiente && enCurso==0)enviar("tick");
                ui.postDelayed(this,75);
                return;
            }
            // Una entrada o el audio pueden ocupar el motor justo al vencer el
            // plazo. Esperar a que quede libre sin perder otro fotograma entero.
            if(pendiente || enCurso!=0){
                ui.postDelayed(this,8);
                return;
            }
            // Mismo ritmo que original._FOTOGRAMA. Los plazos absolutos evitan
            // sumar el retraso de cada callback. Nunca encolar pulsos atrasados.
            long ahora=SystemClock.uptimeMillis();
            if(ahora-proximoPulso>FOTOGRAMA_MS/2)proximoPulso=ahora;
            enviar("impulso");
            proximoPulso+=FOTOGRAMA_MS;
            ui.postAtTime(this,Math.round(proximoPulso));
        }
    };
    private boolean enviar(String clave){
        if(modo.isEmpty() || (inicializando && !clave.equals("inicio") && !clave.equals("pausa")))return false;
        final boolean tick=clave.equals("tick") || clave.equals("impulso");
        if(tick)pendiente=true;
        if(enCurso>10 && !clave.startsWith("soltar:") && !clave.equals("pausa"))return false;
        enCurso++;
        if(clave.startsWith("foco:"))versionFoco++;
        final int n=generacion, foco=versionFoco;
        final String tipo=modo, idioma=Idioma.codigo();
        final boolean contar=posiciones, describir=detalles;
        final boolean leer=subtitulos, seguir=seguidas;
        final long finVoz=sonido.finVoz();
        // Los lectores externos no notifican cuándo acabaron de hablar.
        final int locucion=explora() ? -1 : sonido.voz().ocupada() ? 1 : sonido.disponibles() ? 0 : -1;
        Context ctx=getApplicationContext();
        MOTOR.execute(()->{
            try {
                if(!Python.isStarted())Python.start(new AndroidPlatform(ctx));
                String s=Python.getInstance().getModule("puente").callAttr("accion",tipo,clave,
                    ctx.getFilesDir().getAbsolutePath(),idioma,contar,describir,leer,seguir,finVoz,locucion).toString();
                JSONObject dato=s.isEmpty()?null:new JSONObject(s);
                ui.post(()->{
                    if(n!=generacion || isDestroyed())return;
                    enCurso--;
                    if(tick)pendiente=false;
                    if(clave.equals("inicio"))inicializando=false;
                    if(dato!=null && !clave.equals("pausa"))actualizar(dato,tick?"tick":clave,foco!=versionFoco);
                });
            } catch(Exception e){
                Log.e("PuertoBravo","Offline mode failed: "+tipo,e);
                ui.post(()->{
                    if(n!=generacion || isDestroyed())return;
                    enCurso--; inicializando=false; pendiente=false; reloj=false;
                    ui.removeCallbacks(pulso);
                    ultimo=Idioma.t("This action could not run in the Android preview. Try Back or Home.");
                    mensaje.setText(ultimo);
                    hablar(ultimo);
                });
            }
        });
        return true;
    }
    private void actualizar(JSONObject v,String clave,boolean focoAnterior) {
        if(v.optBoolean("salir")){inicio();return;}
        if(v.has("reloj") && v.optBoolean("reloj")!=reloj){
            reloj=v.optBoolean("reloj");
            ui.removeCallbacks(pulso);
            proximoPulso=0;
            if(reloj && activo)ui.postDelayed(pulso,v.optBoolean("calle")?Math.round(FOTOGRAMA_MS):75);
        }
        // Al volver con un panel abierto hay que restaurar el fondo en este único envío.
        // El menú no tiene reloj y no se repetirán los canales hasta que cambien.
        if(activo && (!panel || clave.equals("reanudar")))sonido.entorno(v);
        else if(activo && panel && v.optBoolean("grabada") && v.has("entorno"))vozAplazada=v;
        if(activo && !panel){
            if(v.has("efecto"))sonido.efecto(v.optString("efecto"),.86f,(float)v.optDouble("balance",0),1);
            JSONArray sonidos=v.optJSONArray("sonidos");
            JSONObject guias=v.optJSONObject("guias");
            if(clave.startsWith("barrido:") || clave.equals("norte") || clave.equals("sur"))
                Log.d("PuertoBravo","Game menu effects "+(sonidos==null?0:sonidos.length()));
            if(sonidos!=null)for(int j=0;j<sonidos.length();j++){
                JSONArray a=sonidos.optJSONArray(j);
                if(a!=null)sonido.efecto("pb/"+a.optString(0),(float)a.optDouble(1,1),
                    (float)a.optDouble(2,0),(float)a.optDouble(3,1),a.optLong(4,-1),
                    guias==null?null:guias.optJSONArray(Integer.toString(j)));
            }
        }
        String t=v.optString("titulo",pantalla), texto=v.optString("texto","");
        if(usaGestos())texto=v.optString("textoGestos",texto);
        boolean nueva=!pantalla.equals(t);
        if(nueva){pantalla=t;titulo.setText(t);}
        if(!texto.isEmpty()){
            ultimo=texto;
            if(!texto.contentEquals(mensaje.getText()))mensaje.setText(texto);
            historial.guardar(texto, SystemClock.elapsedRealtime());
        }
        boolean anunciar=!panel && (!v.optBoolean("grabada") || v.optBoolean("leerSubtitulo")) && !texto.isEmpty();
        // Los pulsos, las teclas soltadas y la sincronización del foco esperan el fin de la locución.
        boolean interrumpir=Locucion.interrumpe(clave,caminar && v.optBoolean("calle",v.optBoolean("caminar")));
        if(!v.has("opciones")){
            if(anunciar)hablarJuego(v,texto,interrumpir);
            return;
        }
        JSONArray lista=v.optJSONArray("opciones");
        if(lista==null)return;
        caminar=v.optBoolean("calle",v.optBoolean("caminar"));
        boolean escribir=v.optBoolean("escribir");
        String id=lista.toString()+caminar+escribir+(escribir?t+"#"+v.optInt("campo"):"");
        boolean cambioTipo=vista==null || caminar!=vista.optBoolean("calle",vista.optBoolean("caminar"));
        if (vista!=null && (vista.optBoolean("orbital")!=v.optBoolean("orbital")
                || vista.optBoolean("accesoVehiculo")!=v.optBoolean("accesoVehiculo")
                || vista.optBoolean("conduciendo")!=v.optBoolean("conduciendo"))) gestos.cancelar();
        vista=v;
        if(cambioTipo)dibujarPad();
        if(entrada!=null && escribir && clave.equals("tecla:tab") && id.equals(firma)){
            entrada.setText(v.optString("valor"));
            entrada.setSelection(entrada.length());
        }
        boolean reconstruir=!id.equals(firma);
        // El motor procesa las órdenes en serie. Una respuesta pendiente de la misma
        // página no debe deshacer ni volver a leer una fila ya explorada con el dedo.
        if(focoAnterior && !reconstruir && v.has("seleccion"))return;
        if(reconstruir){
            if(!panel)mixto.cancelar();
            firma=id;
            if(entrada!=null && !escribir){
                ocultarTeclado();
            }
            entrada=null;
            acciones.removeAllViews();
            if(escribir){
                entrada=new EditText(this);
                entrada.setHint(t.isEmpty()?Idioma.t("Enter text"):t);
                entrada.setFilters(new android.text.InputFilter[]{
                    new android.text.InputFilter.LengthFilter(v.optInt("maximo",256))});
                entrada.setShowSoftInputOnFocus(!usaGestos());
                entrada.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS|
                    (v.optBoolean("secreto")?InputType.TYPE_TEXT_VARIATION_PASSWORD:0));
                entrada.setText(v.optString("valor"));
                entrada.setSelection(entrada.length());
                entrada.setSingleLine(true);
                entrada.setImeOptions(EditorInfo.IME_ACTION_DONE);
                entrada.setOnEditorActionListener((a,b,d)->{if(d==null || d.getAction()==KeyEvent.ACTION_DOWN)aceptar(); return true;});
                c.poner(acciones,entrada,4);
                Escritura.agregar(c,acciones,entrada,v.optBoolean("secreto"),this::leerControl,this::aceptar);
            }
            for(int j=0;j<lista.length();j++){
                JSONArray a=lista.optJSONArray(j);
                if(a==null || a.length()<2)continue;
                String key=a.optString(0);
                c.accion(acciones,a.optString(1),()->enviar(key)).setTag(key);
            }
            if(escribir)entrada.requestFocus();
        }
        boolean barrido=clave.startsWith("barrido:");
        boolean tecla=barrido || clave.startsWith("tecla:") || clave.startsWith("pagina:") ||
            clave.equals("norte") || clave.equals("sur") || clave.equals("este") || clave.equals("oeste");
        String seleccion=v.optString("seleccion");
        boolean leerFoco=reconstruir || nueva || (v.has("seleccion") && (tecla || !seleccion.equals(filaMenu)));
        filaMenu=seleccion;
        if(leerFoco)gestos.pantalla(raiz,acciones,filaElegida());
        if(nueva && !escribir && explora())pagina.post(()->{
            if(vista==v && explora() && !panel)pagina.scrollTo(0,0);
        });
        if(!panel && activo && v.optBoolean("abrirVoz")){ajustesVoz();return;}
        if(!panel && navegacionHablada() && !v.optBoolean("grabada") && gestos.moviendo() && (cambioTipo || nueva)){
            hablar((anunciar?texto+" ":"")+guiaMovimiento(),interrumpir);
        }else if(!panel && !v.optBoolean("grabada") && navegacionHablada() && leerFoco && !gestos.moviendo()){
            String encabezado=(nueva && !texto.startsWith(t)?t+". ":"")+(anunciar?texto+" ":"");
            String pista=escribir?" "+Idioma.t("Choose a character, then Add. Find Submit to finish."):"";
            if(caminar && usaGestos() && (cambioTipo || nueva))pista=" "+Idioma.t("Hold still for movement.");
            Button actual=gestos.actual();
            boolean yaLeido=anunciar && v.has("seleccion") && (tecla || (actual!=null &&
                texto.contains(actual.getText())));
            hablar(encabezado+(yaLeido?"":gestos.etiqueta())+pista,interrumpir);
        }else if(anunciar)hablarJuego(v,texto,interrumpir);
    }
    private void aceptar(){
        if(entrada!=null)enviar("texto:"+entrada.getText());
        else enviar("aceptar");
    }
    private void dibujarPad(){
        cruceta.removeAllViews();
        boolean original=modo.equals("original");
        if(!original && !caminar)return;
        LinearLayout f=c.caja(true);
        c.poner(cruceta,f,2);
        direccion(f,original?Idioma.t("Up"):Idioma.t("North"),"norte","up");
        direccion(f,original?Idioma.t("Down"):Idioma.t("South"),"sur","down");
        f=c.caja(true);
        c.poner(cruceta,f,3);
        direccion(f,original?Idioma.t("Left"):Idioma.t("West"),"oeste","left");
        if(original)c.poner(f,c.boton(Idioma.t("Select"),SOL,this::aceptar),6);
        direccion(f,original?Idioma.t("Right"):Idioma.t("East"),"este","right");
    }
    private void direccion(LinearLayout f,String label,String accion,String tecla){
        Button b=c.accion(f,label,()->enviar(accion));
        b.setOnTouchListener(new View.OnTouchListener(){
            boolean sostenida;
            final Runnable repetir=new Runnable(){
                @Override public void run(){
                    if(!activo || !caminar || !b.isPressed() || !b.isAttachedToWindow())return;
                    if(modo.equals("original")){
                        enviar("pulsar:"+tecla);
                    }else{
                        enviar(accion);
                        b.postDelayed(this,270);
                    }
                    sostenida=true;
                }
            };
            @Override public boolean onTouch(View v,MotionEvent e){
                if(e.getActionMasked()==MotionEvent.ACTION_DOWN){
                    sostenida=false;
                    if(caminar && !explora())b.postDelayed(repetir,270);
                }else if(e.getActionMasked()==MotionEvent.ACTION_UP || e.getActionMasked()==MotionEvent.ACTION_CANCEL){
                    b.removeCallbacks(repetir);
                    if(sostenida){
                        if(modo.equals("original"))enviar("soltar:"+tecla);
                        sostenida=false;
                        b.setPressed(false);
                        return true;
                    }
                }
                return false;
            }
        });
    }
    private void atajos(){
        if(modo.isEmpty())return;
        ScrollView scroll=new ScrollView(this);
        LinearLayout l=c.caja(false);
        l.setPadding(c.dp(12),c.dp(8),c.dp(12),c.dp(16));
        scroll.addView(l);
        c.accion(l,Idioma.t("Recent messages"),()->{
            cerrarPanel();
            mostrar(Idioma.t("Recent messages"),historial.isEmpty()?Idioma.t("No messages yet."):android.text.TextUtils.join("\n\n",historial.recientes()));
        });
        if(modo.equals("original")){
            String[][] rapidas={{Idioma.t("Phone"),"m"},{Idioma.t("Inventory"),"i"},{Idioma.t("Interact"),"enter"},{Idioma.t("Use vehicle"),"f"},
                {Idioma.t("Talk or vehicle jobs"),"j"},{Idioma.t("Vehicle windows"),"shift+p"},{Idioma.t("Select target"),"q"},
                {Idioma.t("Read location"),"c"},{Idioma.t("Previous message"),"pageup"},{Idioma.t("Next message"),"pagedown"},
                {Idioma.t("Space"),"space"},{"Backspace","backspace"},{"Tab","tab"},{"Escape","escape"}};
            for(String[] a:rapidas)c.accion(l,a[0],()->{cerrarPanel();enviar("tecla:"+a[1]);});
            c.accion(l,Idioma.t("Keyboard shortcuts"),()->{cerrarPanel();teclado();});
        }else c.accion(l,Idioma.t("Walking help"),()->{cerrarPanel();enviar("ayuda");});
        mostrarPanel(Idioma.t("Keys and messages"),scroll);
    }
    private void teclado(){
        ScrollView scroll=new ScrollView(this);
        LinearLayout l=c.caja(false);
        scroll.addView(l);
        LinearLayout mods=c.caja(true);
        c.poner(l,mods,6);
        CheckBox[] bits=new CheckBox[3];
        String[] nombres={"Shift","Ctrl","Alt"};
        for(int i=0;i<3;i++){bits[i]=new CheckBox(this);bits[i].setText(nombres[i]);c.poner(mods,bits[i],1);}
        String teclas="up down left right enter space backspace escape tab home end pageup pagedown " +
            "a b c d e f g h i j k l m n o p q r s t u v w x y z 1 2 3 4 5 6 7 8 9 0 " +
            "f1 f2 f3 f4 f5 f6 f7 f8 f9 f10 f11 f12 backquote comma period slash minus equals leftbracket rightbracket semicolon quote backslash delete";
        LinearLayout fila=null;
        int num=0;
        for(String t:teclas.split(" ")){
            if(num++%3==0){fila=c.caja(true);c.poner(l,fila,3);}
            c.accion(fila,t.toUpperCase(Locale.ROOT),()->{
                String key="";
                for(int j=0;j<3;j++)if(bits[j].isChecked())key+=nombres[j].toLowerCase(Locale.ROOT)+"+";
                cerrarPanel();enviar("tecla:"+key+t);
            });
        }
        mostrarPanel(Idioma.t("Keyboard shortcuts"),scroll);
    }
    private void volver(){
        gestos.cancelar();
        if(modo.isEmpty())finish();
        else if(inicializando)inicio();
        else enviar("atras");
    }
    @Override public void onBackPressed(){volver();}
    @Override public boolean dispatchKeyEvent(KeyEvent e){
        int cod=e.getKeyCode();
        if(modo.isEmpty() || (panel && ventana!=null && ventana.isShowing()) ||
                cod==KeyEvent.KEYCODE_BACK || (entrada!=null && entrada.hasFocus()))
            return super.dispatchKeyEvent(e);
        if(cod==KeyEvent.KEYCODE_ESCAPE && e.getAction()==KeyEvent.ACTION_DOWN)
            Log.i("PuertoBravo","Escape received in game");
        String t=Teclas.nombre(cod);
        // Control es también un disparador por sí solo en los vehículos.
        if((vista!=null && vista.optBoolean("enVehiculo")) || pulsadas.containsKey(cod)){
            if(cod==KeyEvent.KEYCODE_CTRL_LEFT)t="lctrl";
            if(cod==KeyEvent.KEYCODE_CTRL_RIGHT)t="rctrl";
        }
        if(t==null || e.isMetaPressed())return super.dispatchKeyEvent(e);
        boolean original=modo.equals("original");
        if(!original){
            String dir=Teclas.rumbo(t);
            if(!caminar || dir==null)return super.dispatchKeyEvent(e);
            if(e.getAction()==KeyEvent.ACTION_DOWN)enviar(dir);
            return true;
        }
        if(e.getAction()==KeyEvent.ACTION_UP){
            String k=pulsadas.remove(cod);
            if(k!=null)enviar("soltar:"+k);
        }else if(e.getAction()==KeyEvent.ACTION_DOWN && e.getRepeatCount()==0){
            String k=(e.isCtrlPressed()?"ctrl+":"")+(e.isShiftPressed()?"shift+":"")+(e.isAltPressed()?"alt+":"")+t;
            if(caminar){
                pulsadas.put(cod,k);
                enviar("pulsar:"+k);
            }else enviar("tecla:"+k);
        }
        return true;
    }
    private void soltar(){
        for(String t:pulsadas.values())enviar("soltar:"+t);
        pulsadas.clear();
    }
    @Override protected void onPause(){
        vozAplazada=null;
        mixto.cancelar();
        ui.removeCallbacks(restaurar);
        ayudaVoz.parar();
        tecladoFisico.detener();
        activo=false;gestos.cancelar();ui.removeCallbacks(pulso);soltar();
        if(modo.equals("original"))enviar("pausa");
        sonido.pausar();
        super.onPause();
    }
    @Override protected void onResume(){
        super.onResume();activo=true;sonido.reanudar();
        if (enActualizaciones()) menuActualizaciones();
        tecladoFisico.iniciar(this,ui);
        if(enPortada())sonido.portada(getFilesDir());
        else if(enHistoria() && !inicializando)enviar("reanudar");
        if(panel && navegacionHablada())gestos.foco();
        else if(!panel && (vista==null || !vista.optBoolean("grabada") || subtitulos))hablar(ultimo);
        ui.removeCallbacks(pulso);
        proximoPulso=0;
        if(reloj)ui.postDelayed(pulso,caminar && enHistoria()?Math.round(FOTOGRAMA_MS):75);
    }
    @Override protected void onDestroy(){
        generacion++;
        actualizaciones.cerrar();
        lector.removeTouchExplorationStateChangeListener(ruta);
        gestos.suspender();
        ui.removeCallbacksAndMessages(null);
        if(ventana!=null)cerrarPanel();
        ayudaVoz.parar();
        sonido.cerrar();
        super.onDestroy();
    }
}
