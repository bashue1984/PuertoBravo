package org.puertobravo.mobile;

import android.content.Context;
import android.graphics.*;
import android.view.View;

/** Cabecera decorativa dibujada a la escala del dispositivo. */
final class Costa extends View {
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    Costa(Context c) {
        super(c);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
    }
    private void forma(Canvas c, int color, float... xy) {
        Path path = new Path();
        path.moveTo(xy[0], xy[1]);
        for (int i = 2; i < xy.length; i+=2) path.lineTo(xy[i], xy[i+1]);
        path.close();
        p.setColor(color);
        c.drawPath(path, p);
    }
    @Override protected void onDraw(Canvas c) {
        super.onDraw(c);
        float s = getHeight()/142f, ancho = getWidth()/s;
        c.scale(s,s);
        Path clip = new Path();
        clip.addRoundRect(0,0,ancho,142,15,15,Path.Direction.CW);
        c.clipPath(clip);
        p.setShader(new LinearGradient(0,0,0,105, new int[]{0xff33758a,0xffeba57d,0xffffcf81}, null, Shader.TileMode.CLAMP));
        c.drawRect(0,0,ancho,142,p);
        p.setShader(null);
        float sol=ancho*.69f;
        p.setColor(0xffffe4a3);
        c.drawCircle(sol,78,35,p);
        forma(c,0xff915e65, 0,75,ancho*.18f,57,ancho*.32f,84,ancho*.5f,68,ancho*.66f,100,ancho,68,ancho,120,0,120);
        p.setColor(0xff333e54);
        for (int i=0; i<ancho*.48f;i+=9) {
            float y=99 - (i*29%24) - i%5;
            c.drawRect(i,y,i+12,108,p);
            if(i%3==0)c.drawRect(i+4,y-4,i+7,y,p);
        }
        p.setColor(0xff195166);
        c.drawRect(0,100,ancho,142,p);
        p.setColor(0xffffc578);
        for(int j=0;j<10;j++) {
            float x = sol + (j*37%17)-10;
            c.drawRect(x-26+j*2,102+3*j,x+28-j*2,103.5f+3*j,p);
        }
        int tinta=0xff0b2636;
        c.save();
        c.translate(ancho*.22f,0);
        forma(c,0x38fff5c2, 5,38,150,19,150,61);
        forma(c,tinta, -16,99,-8,45,8,45,16,99);
        p.setColor(tinta);
        c.drawRect(-10,31,10,47,p);
        c.drawRect(-14,44,14,48,p);
        c.drawRect(-1,18,1,28,p);
        forma(c,tinta, -14,32,0,21,14,32);
        p.setColor(0xffffdb95);
        c.drawRect(-6,34,6,42,p);
        forma(c,0xfff6e6c7, -8,53,8,53,9,62,-9,62);
        forma(c,0xfff6e6c7, -10,72,10,72,11,81,-11,81);
        c.restore();
        forma(c,tinta, 0,87,ancho*.20f,91,ancho*.3f,103,ancho*.42f,118,0,131);
        forma(c,tinta, ancho*.74f,142,ancho*.86f,116,ancho,99, ancho,142);
        for(int i=0;i<3;i++){
            float x=ancho*.45f+16*i, y=43-8*i+i*i*2;
            forma(c,tinta,x-8,y-3,x,y,x+8,y-4,x,y+2);
        }
    }
}
