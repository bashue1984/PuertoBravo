package org.puertobravo.mobile;

import android.app.Activity;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.StateListDrawable;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Componentes nativos con texto ampliable y foco visible. */
final class Controles {
    static final int FONDO=0xff091e2b, TARJETA=0xff102f40, BOTON=0xff194356, TEXTO=0xfff7f5eb,
        SUAVE=0xffb9d5df, MENTA=0xff8ae4cd, SOL=0xffffce78;
    final Activity actividad;
    Controles(Activity actividad) { this.actividad = actividad; }
    int dp(int x) {return Math.round(x*actividad.getResources().getDisplayMetrics().density);}
    LinearLayout caja(boolean horizontal) {
        LinearLayout l=new LinearLayout(actividad);
        l.setOrientation(horizontal ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
        l.setGravity(Gravity.CENTER_VERTICAL);
        if(horizontal) l.setBaselineAligned(false);
        return l;
    }
    void poner(LinearLayout l, View v, int separacion) {
        boolean fila = l.getOrientation()==LinearLayout.HORIZONTAL;
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(fila?0:-1,-2,fila?1:0);
        if(fila) params.setMarginStart(l.getChildCount()==0 ? 0 : dp(separacion));
        else params.topMargin=dp(separacion);
        l.addView(v,params);
    }
    GradientDrawable fondo(int color, int borde) {
        GradientDrawable f = new GradientDrawable();
        f.setCornerRadius(dp(13));
        f.setColor(color);
        if(borde!=0) f.setStroke(dp(2),borde);
        return f;
    }
    TextView texto(String s,int tam,int color,boolean fuerte) {
        TextView t=new TextView(actividad);
        t.setText(s);
        t.setTextSize(tam);
        t.setTextColor(color);
        t.setTypeface(Typeface.create("sans-serif",fuerte ? Typeface.BOLD : Typeface.NORMAL));
        t.setLineSpacing(0,1.08f);
        return t;
    }
    TextView pista() {
        TextView t=texto("",15,SUAVE,false);
        t.setGravity(Gravity.CENTER);
        t.setPadding(dp(8),dp(8),dp(8),dp(8));
        t.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        return t;
    }
    Button boton(String s, int color, Runnable accion) {
        Button b = new Button(actividad);
        b.setId(View.generateViewId());
        b.setAllCaps(false);
        b.setText(s);
        b.setTextSize(17);
        b.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        b.setTextColor(color==SOL||color==MENTA ? FONDO:TEXTO);
        b.setMinWidth(0);
        b.setMinimumWidth(0);
        b.setMinHeight(dp(54));
        b.setMinimumHeight(dp(54));
        b.setPadding(dp(8),dp(11),dp(8),dp(11));
        b.setSingleLine(false);
        StateListDrawable states=new StateListDrawable();
        states.addState(new int[]{android.R.attr.state_pressed},fondo(color==BOTON?0xff285767:0xffe4f5df, TEXTO));
        states.addState(new int[]{android.R.attr.state_selected},fondo(color==BOTON?0xff23566b:color,color==BOTON?SOL:TEXTO));
        states.addState(new int[]{android.R.attr.state_focused},fondo(color,color==BOTON?SOL:TEXTO));
        states.addState(new int[0],fondo(color,0));
        b.setBackgroundTintList(null);
        b.setBackground(states);
        b.setOnClickListener(v -> accion.run());
        return b;
    }
    Button accion(LinearLayout l,String s, Runnable accion) {
        Button b = boton(s,BOTON,accion);
        poner(l,b,7);
        return b;
    }
    void titulo(TextView t) {
        if(android.os.Build.VERSION.SDK_INT>=28) t.setAccessibilityHeading(true);
    }
}
