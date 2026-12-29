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
    private final ArrayList<String> historial=new ArrayList<>();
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
    private AlertDialog ventana;
    private Gestos gestos;
    private boolean directo, falloVoz;
    private TextView guia;
    private long protegerHasta;
    private final AccessibilityManager.TouchExplorationStateChangeListener ruta = valor -> cambiarRuta();

    boolean enPortada(){return modo.isEmpty();}
    boolean usaGestos(){return !directo && !explora();}
    boolean puedeCaminar(){return !enPortada() && !inicializando && caminar && !panel;}
    // Solo el toque directo y el lector de pantalla requieren la cruceta y las dos barras.
    void presentarControles(){
        if(enPortada())return;
        int visibilidad=usaGestos()?View.GONE:View.VISIBLE;
        barra.setVisibility(visibilidad);
        pie.setVisibility(visibilidad);
        cruceta.setVisibility(visibilidad);
        pistaGestos.setVisibility(usaGestos()?View.VISIBLE:View.GONE);
    }
    void indicador(int indice,int cantidad,boolean movimiento){
        if(enPortada() || !usaGestos() || pistaGestos==null)return;
        if(movimiento){
            pistaGestos.setText("Movement  ·  Swipe to move. Double tap for controls.");
            return;
        }
        String numero=cantidad>0?(indice+1)+" of "+cantidad+"  ·  ":"";
        pistaGestos.setText(numero+"Swipe left or right. Double tap to choose. Swipe up for actions, down for back."+
            (caminar?" Hold still for movement.":""));
    }
    private String ayudaGestos(){
        return "Swipe right or left through controls. Double tap anywhere to choose. Tap once to repeat. Drag slowly over a choice to hear it. Lift, then double tap to choose. " +
            "Swipe up for quick actions and down to go back. On the street, hold still for movement. " +
            "On the home screen, hold still for direct touch.";
    }
    private String indicaciones(){
        if(explora())return "Use your screen reader to select controls.";
        if(directo)return "Direct touch. Hold anywhere on this home screen for spoken gestures.";
        return "Play Puerto Bravo selected. Swipe right or left. Double tap anywhere to choose. " +
            "Swipe up for quick actions. Drag slowly to explore. Hold still for direct touch.";
    }
    private void sinVoz(){
        falloVoz=true;
        if(!explora()){
            sonido.efecto("error",.6f,0,1);
            if(guia!=null)guia.setText(avisoVoz());
            Toast.makeText(this,avisoVoz(),Toast.LENGTH_LONG).show();
        }
    }
    private String avisoVoz(){
        return "Speech unavailable. Install an offline English voice in Android text-to-speech settings and restart the app, or use a screen reader.";
    }
    private void actualizarGuia(){
        if(guia!=null)guia.setText(falloVoz && !explora()?avisoVoz():indicaciones());
    }
    void cambiarToque(){
        if(explora() || !enPortada())return;
        directo=!directo;
        getPreferences(MODE_PRIVATE).edit().putBoolean("directo5",directo).apply();
        cambiarRuta();
    }
    private void cambiarRuta(){
        ui.removeCallbacks(restaurar);
        sonido.callar();
        gestos.suspender();
        if(entrada!=null){
            entrada.setShowSoftInputOnFocus(!usaGestos());
            if(usaGestos())ocultarTeclado();
        }
        if(enPortada()){
            actualizarGuia();
            ultimo="Puerto Bravo. Android preview five. "+indicaciones();
        }
        gestos.pantalla(raiz,enPortada()?null:acciones,null);
        if(ventana!=null && ventana.isShowing())gestos.abrir(ventana.getWindow().getDecorView());
        if(activo)hablar(enPortada()?ultimo:usaGestos()?"Spoken gestures. "+gestos.etiqueta():ultimo);
    }
    void leerControl(String texto){
        protegerHasta=SystemClock.uptimeMillis()+2200;
        hablar(texto);
    }
    void repetirMensaje(){leerControl(ultimo);}
    void instrucciones(){leerControl(ayudaGestos());}
    void seleccionar(String clave){enviar("foco:"+clave.substring(5));}
    boolean paso(String tecla, boolean mantener){
        if(!puedeCaminar())return false;
        if(modo.equals("original")){
            enviar((mantener?"pulsar:":"tecla:")+tecla);
            return false;
        }
        enviar(Teclas.rumbo(tecla));
        return mantener;
    }
    void finPaso(String tecla){
        if(modo.equals("original"))enviar("soltar:"+tecla);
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
        cambiarToque();
    };
    @Override public boolean dispatchTouchEvent(MotionEvent e){
        if(gestos!=null && usaGestos())return gestos.procesar(e);
        if(directo && enPortada() && !explora()){
            if(e.getActionMasked()==MotionEvent.ACTION_DOWN){
                toqueX=e.getX();toqueY=e.getY();
                ui.removeCallbacks(restaurar);
                ui.postDelayed(restaurar,620);
            }else if(e.getActionMasked()!=MotionEvent.ACTION_MOVE ||
                Math.hypot(e.getX()-toqueX,e.getY()-toqueY)>c.dp(15))ui.removeCallbacks(restaurar);
        }
        return super.dispatchTouchEvent(e);
    }
    // Las ventanas de diálogo reciben sus propios eventos antes de la actividad.
    private final class Cuadro extends AlertDialog {
        Cuadro(String nombre){
            super(PuertoBravo.this);
            setTitle(nombre);
            setButton(BUTTON_NEGATIVE,"Close",(android.content.DialogInterface.OnClickListener)null);
        }
        @Override public boolean dispatchTouchEvent(MotionEvent e){
            if(usaGestos())return gestos.procesar(e);
            return super.dispatchTouchEvent(e);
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
        accionRapida(lista,"Repeat message",this::repetirMensaje);
        if(!enPortada())accionRapida(lista,"Keys",this::atajos);
        if(vista!=null && vista.has("seleccion")){
            accionRapida(lista,"Adjust left",()->enviar("tecla:left"));
            accionRapida(lista,"Adjust right",()->enviar("tecla:right"));
        }
        if(puedeCaminar())accionRapida(lista,"Movement",gestos::alternarMovimiento);
        if(!enPortada()){
            accionRapida(lista,"Status",()->enviar("estado"));
            if(modo.equals("original") && caminar){
                accionRapida(lista,"Interact",this::aceptar);
                accionRapida(lista,"Phone",()->enviar("tecla:m"));
                accionRapida(lista,"Inventory",()->enviar("tecla:i"));
                accionRapida(lista,"Talk (J)",()->enviar("tecla:j"));
                accionRapida(lista,"Read location",()->enviar("tecla:c"));
                accionRapida(lista,"Quick save",()->enviar("tecla:f5"));
            }
            accionRapida(lista,"Game help",()->enviar("ayuda"));
            accionRapida(lista,"Home",this::inicio);
        }
        accionRapida(lista,"Gesture help",this::instrucciones);
        if(enPortada())accionRapida(lista,"Direct touch",this::cambiarToque);
        ScrollView scroll=new ScrollView(this);
        scroll.addView(lista);
        mostrarPanel("Quick actions",scroll);
    }
    private void mostrarPanel(String nombre, ScrollView scroll){
        Cuadro d=new Cuadro(nombre);
        d.setView(scroll);
        abrirVentana(d);
        if(usaGestos())leerControl(nombre+". "+gestos.etiqueta()+" Swipe down to close.");
    }
    private void cerrarPanel(){
        AlertDialog d=ventana;
        if(d==null)return;
        ventana=null;
        panel=false;
        gestos.cerrar(d.getWindow().getDecorView());
        d.dismiss();
    }

    @Override protected void onCreate(Bundle guardado) {
        super.onCreate(guardado);
        lector=(AccessibilityManager)getSystemService(ACCESSIBILITY_SERVICE);
        c=new Controles(this);
        // Una selección de toque directo en las vistas previas antiguas no debe silenciar los gestos al actualizar.
        directo=getPreferences(MODE_PRIVATE).getBoolean("directo5",false);
        gestos=new Gestos(this,c);
        sonido=new Sonido(this,this::sinVoz);
        raiz=c.caja(false);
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
        gestos.suspender();
        soltar();
        if(modo.equals("original")) enviar("pausa");
        generacion++;
        sonido.detenerJuego();
        acciones=null; caminar=false;
        barra=pie=cruceta=null;
        pistaGestos=null;
        modo=""; reloj=false; pantalla=""; panel=false; inicializando=false;
        pendiente=false; enCurso=0; firma=""; vista=null; entrada=null;
        ui.removeCallbacks(pulso);
        raiz.removeAllViews();
        nuevaPagina();
        TextView marca=c.texto("LEY DEL ASFALTO     /     ANDROID PREVIEW 6",13,MENTA,true);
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
        c.poner(zona,c.boton("Play Puerto Bravo",SOL,()->abrir("original")),20);
        c.poner(zona,c.texto("Start or load the original offline story. Experimental.",16,SUAVE,false),7);
        c.poner(zona,c.boton("Guided city walk",MENTA,()->abrir("paseo")),18);
        c.poner(zona,c.texto("Follow street directions, deliver parcels and explore eight maps. Saves automatically.",16,SUAVE,false),7);
        c.accion(zona,"Help and credits",this::acerca);
        c.poner(zona,c.texto("Community edition  /  Offline  ·  English",14,SUAVE,false),15);
        gestos.pantalla(raiz,null,null);
        ultimo="Puerto Bravo. Android preview five. "+indicaciones();
        if(activo) hablar(ultimo);
    }
    private void acerca(){
        String t=ayudaGestos()+" In movement mode swipe north, south, east or west. Double tap to get the controls back. For names choose a letter with Next character or Next group, return to Add and double tap. Choose Submit when done.\n\n"+
            "Play Puerto Bravo opens the original offline menus. Select an option by touch or use the arrows and Select. Use Back to go up one level. Save in the game before closing it. Home returns to the launcher.\n\n"+
            "Talk or vehicle jobs sends J. Choose Vehicle windows to speak to someone in another vehicle. Find Toilets under Inventory when bathroom needs are on. During prison waits choose Toilets directly, or press I. To reach a marked destination with the teleport cheat, choose Teleport to target. In prison, choose Select target, then Talk to target or nearest person.\n\n"+
            "For a postponed mission choose Phone, then Available missions. Select the postponed offer to get directions, or to accept at the door. Inside a shop use Indoor landmarks, Interact and movement mode.\n\n"+
            "Guided city walk has an independent save. Choose Courier jobs for your first delivery. Follow the route one step at a time, or use the compass. East sounds on your right, west on your left.\n\n"+
            "With TalkBack, swipe between controls and double-tap to activate. The game speaks through Android if touch exploration is off. Repeat reads the latest message. Keys includes shortcuts and recent messages. A hardware keyboard also works.\n\n"+
            "Open Game audio in the story to select a sound pack, story voices, street ambience, music and radio. This offline build has no multiplayer, desktop updater or voice generator.\n\n"+
            "Puerto Bravo by Héctor J. Benítez Corredera and contributors. https://github.com/hxebolax/PuertoBravo\n\n"+
            "Adapted for Android by the Puerto Bravo community with OpenAI Codex. Original maps, sounds and game code used under Creative Commons Attribution-NonCommercial 4.0 International. https://creativecommons.org/licenses/by-nc/4.0/";
        mostrar("Help and credits",t);
    }
    private void mostrar(String titulo,String texto) {
        Cuadro d=new Cuadro(titulo);
        d.setMessage(texto);
        abrirVentana(d);
        if(!explora()) hablar(titulo+". "+texto+(usaGestos()?" Swipe down to close.":""));
    }
    private void abrirVentana(AlertDialog d) {
        gestos.suspender();
        soltar();
        panel=true;
        ventana=d;
        d.setOnDismissListener(x->{
            if(ventana==d){
                panel=false;ventana=null;
                gestos.cerrar(d.getWindow().getDecorView());
                if(usaGestos() && activo)gestos.foco();
            }
        });
        d.show();
        gestos.abrir(d.getWindow().getDecorView());
    }
    private void abrir(String tipo){
        gestos.suspender();
        guia=null;
        generacion++; modo=tipo; inicializando=true;
        raiz.removeAllViews();
        historial.clear();
        barra=c.caja(true);
        barra.setPadding(c.dp(12),c.dp(6),c.dp(12),c.dp(4));
        c.accion(barra,"Home",this::inicio);
        c.accion(barra,"Repeat",()->hablar(ultimo));
        c.accion(barra,"Keys",this::atajos);
        c.poner(raiz,barra,0);
        nuevaPagina();
        titulo=c.texto(tipo.equals("original")?"Puerto Bravo":"Guided city walk",24,MENTA,true);
        c.titulo(titulo);
        c.poner(zona,titulo,4);
        mensaje=c.texto("Opening the city…",18,TEXTO,false);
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
        c.accion(pie,"Back",this::volver);
        c.accion(pie,"Status",()->enviar("estado"));
        c.accion(pie,"Help",()->enviar("ayuda"));
        c.poner(raiz,pie,0);
        gestos.pantalla(raiz,acciones,null);
        ultimo=mensaje.getText().toString();
        hablar(ultimo);
        enviar("inicio");
    }
    private boolean explora(){return lector.isEnabled() && lector.isTouchExplorationEnabled();}
    private void hablar(String texto) {
        if(!activo || texto==null || texto.trim().isEmpty())return;
        boolean usarLector=explora();
        String siguiente=usarLector?"touch exploration":"Android TTS";
        if(!locutor.equals(siguiente)){
            locutor=siguiente;
            Log.i("PuertoBravo","Speech route: "+locutor);
        }
        if(usarLector) raiz.announceForAccessibility(texto);
        else sonido.decir(texto,true);
    }
    private final Runnable pulso=new Runnable(){
        @Override public void run(){
            if(!activo || modo.isEmpty() || !reloj)return;
            if(!panel && !pendiente && enCurso==0)enviar("tick");
            ui.postDelayed(this,75);
        }
    };
    private void enviar(String clave){
        if(modo.isEmpty() || (inicializando && !clave.equals("inicio") && !clave.equals("pausa")))return;
        final boolean tick=clave.equals("tick");
        if(tick)pendiente=true;
        if(enCurso>10 && !clave.startsWith("soltar:") && !clave.equals("pausa"))return;
        enCurso++;
        final int n=generacion;
        final String tipo=modo;
        Context ctx=getApplicationContext();
        MOTOR.execute(()->{
            try {
                if(!Python.isStarted())Python.start(new AndroidPlatform(ctx));
                String s=Python.getInstance().getModule("puente").callAttr("accion",tipo,clave,
                    ctx.getFilesDir().getAbsolutePath()).toString();
                JSONObject dato=s.isEmpty()?null:new JSONObject(s);
                ui.post(()->{
                    if(n!=generacion || isDestroyed())return;
                    enCurso--;
                    if(tick)pendiente=false;
                    if(clave.equals("inicio"))inicializando=false;
                    if(dato!=null && !clave.equals("pausa"))actualizar(dato,clave);
                });
            } catch(Exception e){
                Log.e("PuertoBravo","Offline mode failed: "+tipo,e);
                ui.post(()->{
                    if(n!=generacion || isDestroyed())return;
                    enCurso--; inicializando=false; pendiente=false; reloj=false;
                    ui.removeCallbacks(pulso);
                    ultimo="This action could not run in the Android preview. Try Back or Home.";
                    mensaje.setText(ultimo);
                    hablar(ultimo);
                });
            }
        });
    }
    private void actualizar(JSONObject v,String clave) {
        if(v.optBoolean("salir")){inicio();return;}
        if(v.has("reloj") && v.optBoolean("reloj")!=reloj){
            reloj=v.optBoolean("reloj");
            ui.removeCallbacks(pulso);
            if(reloj && activo)ui.postDelayed(pulso,75);
        }
        if(activo && !panel){
            sonido.entorno(v);
            if(v.has("efecto"))sonido.efecto(v.optString("efecto"),.86f,(float)v.optDouble("balance",0),1);
            JSONArray sonidos=v.optJSONArray("sonidos");
            if(sonidos!=null)for(int j=0;j<sonidos.length();j++){
                JSONArray a=sonidos.optJSONArray(j);
                if(a!=null)sonido.efecto("pb/"+a.optString(0),(float)a.optDouble(1,1),
                    (float)a.optDouble(2,0),(float)a.optDouble(3,1));
            }
        }
        String t=v.optString("titulo",pantalla), texto=v.optString("texto","");
        if(usaGestos()){
            texto=texto.replace("Use the up and down arrow keys to move and press Enter to choose.",
                    "Swipe right or left, then double tap to choose.")
                .replace("Up and down to go through the details. Enter to type the name; left and right to change the rest.",
                    "Swipe between details. Double tap for a name. Swipe up to adjust other settings.")
                .replace("Type and press Enter. Escape cancels.","Choose letters, then Submit. Swipe down to cancel.");
        }
        boolean nueva=!pantalla.equals(t);
        if(nueva){pantalla=t;titulo.setText(t);}
        if(!texto.isEmpty()){
            ultimo=texto;
            if(!texto.contentEquals(mensaje.getText()))mensaje.setText(texto);
            if(historial.isEmpty() || !historial.get(historial.size()-1).equals(texto)) {
                if(historial.size()==30)historial.remove(0);
                historial.add(texto);
            }
        }
        boolean anunciar=!panel && !v.optBoolean("grabada") && !texto.isEmpty() && (!clave.equals("tick") || nueva ||
            !usaGestos() || SystemClock.uptimeMillis()>=protegerHasta);
        if(!v.has("opciones")){
            if(anunciar)hablar(texto);
            return;
        }
        JSONArray lista=v.optJSONArray("opciones");
        if(lista==null)return;
        caminar=v.optBoolean("calle",v.optBoolean("caminar"));
        boolean escribir=v.optBoolean("escribir");
        String id=lista.toString()+caminar+escribir+(escribir?t+"#"+v.optInt("campo"):"");
        boolean cambioTipo=vista==null || caminar!=vista.optBoolean("calle",vista.optBoolean("caminar"));
        vista=v;
        if(cambioTipo)dibujarPad();
        if(entrada!=null && escribir && clave.equals("tecla:tab") && id.equals(firma)){
            entrada.setText(v.optString("valor"));
            entrada.setSelection(entrada.length());
        }
        boolean reconstruir=!id.equals(firma);
        if(reconstruir){
            firma=id;
            if(entrada!=null && !escribir){
                ocultarTeclado();
            }
            entrada=null;
            acciones.removeAllViews();
            if(escribir){
                entrada=new EditText(this);
                entrada.setHint(t.isEmpty()?"Enter text":t);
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
        boolean tecla=clave.startsWith("tecla:") || clave.startsWith("pagina:") ||
            clave.equals("norte") || clave.equals("sur") || clave.equals("este") || clave.equals("oeste");
        boolean leerFoco=reconstruir || nueva || (tecla && v.has("seleccion"));
        if(leerFoco){
            Button elegida=null;
            if(v.has("seleccion"))elegida=(Button)acciones.findViewWithTag(v.optString("seleccion"));
            gestos.pantalla(raiz,acciones,elegida);
        }
        if(nueva && !escribir && !usaGestos())pagina.post(()->pagina.scrollTo(0,0));
        if(!panel && !v.optBoolean("grabada") && usaGestos() && leerFoco && !gestos.moviendo()){
            String encabezado=(nueva && !texto.startsWith(t)?t+". ":"")+(anunciar?texto+" ":"");
            String pista=escribir?" Choose a character, then Add. Find Submit to finish.":"";
            if(caminar && (cambioTipo || nueva))pista=" Hold still for movement. Swipe up for quick actions.";
            Button actual=gestos.actual();
            boolean yaLeido=anunciar && v.has("seleccion") && actual!=null &&
                texto.contains(actual.getText()) && texto.matches("(?s).* [0-9]+ of [0-9]+[.]?$");
            leerControl(encabezado+(yaLeido?"":gestos.etiqueta())+pista);
        }else if(anunciar)hablar(texto);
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
        direccion(f,original?"Up":"North","norte","up");
        direccion(f,original?"Down":"South","sur","down");
        f=c.caja(true);
        c.poner(cruceta,f,3);
        direccion(f,original?"Left":"West","oeste","left");
        if(original)c.poner(f,c.boton("Select",SOL,this::aceptar),6);
        direccion(f,original?"Right":"East","este","right");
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
        c.accion(l,"Recent messages",()->{
            cerrarPanel();
            mostrar("Recent messages",historial.isEmpty()?"No messages yet.":android.text.TextUtils.join("\n\n",historial));
        });
        if(modo.equals("original")){
            String[][] rapidas={{"Phone","m"},{"Inventory","i"},{"Interact","enter"},{"Use vehicle","f"},
                {"Talk or vehicle jobs","j"},{"Vehicle windows","shift+p"},{"Select target","q"},
                {"Read location","c"},{"Previous message","pageup"},{"Next message","pagedown"},
                {"Space","space"},{"Backspace","backspace"},{"Tab","tab"},{"Escape","escape"}};
            for(String[] a:rapidas)c.accion(l,a[0],()->{cerrarPanel();enviar("tecla:"+a[1]);});
            c.accion(l,"Keyboard shortcuts",()->{cerrarPanel();teclado();});
        }else c.accion(l,"Walking help",()->{cerrarPanel();enviar("ayuda");});
        mostrarPanel("Keys and messages",scroll);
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
        mostrarPanel("Keyboard shortcuts",scroll);
    }
    private void volver(){
        gestos.suspender();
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
        ui.removeCallbacks(restaurar);
        activo=false;gestos.suspender();ui.removeCallbacks(pulso);soltar();
        if(modo.equals("original"))enviar("pausa");
        sonido.pausar();
        super.onPause();
    }
    @Override protected void onResume(){
        super.onResume();activo=true;sonido.reanudar();
        if(panel && usaGestos())gestos.foco();
        else if(!panel)hablar(ultimo);
        ui.removeCallbacks(pulso);
        if(reloj)ui.postDelayed(pulso,75);
    }
    @Override protected void onDestroy(){
        generacion++;
        lector.removeTouchExplorationStateChangeListener(ruta);
        gestos.suspender();
        ui.removeCallbacksAndMessages(null);
        if(ventana!=null)cerrarPanel();
        sonido.cerrar();
        super.onDestroy();
    }
}
