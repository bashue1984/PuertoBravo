# Motocicletas con un cuerpo poseído

Este tramo usa la moto y la Persona que ya existen en la calle. F monta o baja
del vehículo libre y abierto cuando está detenido; flechas, Espacio, Control y
E conservan los mandos del coche. No cambia el cuerpo Jugador por un perfil NPC.
El combustible, las averías, la munición, la salud y los delitos pertenecen al
conductor real. Las visitas al núcleo siguen siendo pasivas, sin obligar al
miembro a montar.

## Caída nativa y límites

La clasificación sigue motos.dos_ruedas y motos.puede_caer: incluye las motos
normales, chopper, eléctrica, trail, ciclomotor y quad; el buggy conserva la
exclusión nativa de caída. Las bicicletas siguen fuera de este mando porque su
propulsión por esfuerzo requiere su propio adaptador. No se abre el acceso a
aviones, helicópteros ni ferrocarril.

Se comparten el cálculo de impacto, la proyección sobre terreno transitable,
el daño del casco y el sorteo de lesiones con el jugador normal. Los valores
siguen en data/datos/aliento_motos.json, sección caidas_moto, y su editor
editor/esquema_aliento_motos.py; no hay otra tabla de física ni parámetros
ocultos para los NPC. Las opciones normal, leve, realista y sin caída se
respetan. La lesión real de un NPC usa realismo_npc, no jugador.lesion.
La limitación del daño compartido del núcleo permanece en el camino nativo.

Al caer se cierra primero el recibo del conductor, se desmonta la Persona real,
se detiene la moto y se coloca ese mismo cuerpo en su punto de caída. El resto
del fotograma no vuelve a copiarle la posición del asiento. La moto conserva
tumbada al guardar; F permite levantarla y volver a subir. Un recibo anterior
no puede volver a sentar al cuerpo.

## Casco realmente adquirido

M ofrece Comprar casco para este cuerpo, mostrando el precio nativo. Hace falta
estar a pie a tres metros o menos de un concesionario de motos abierto en el
mapa cargado. Se usan motos.vende_cascos, motos.objeto_casco y el precio de ese
objeto; no se crea otro catálogo ni un segundo stock de tienda. Como la venta
nativa del casco, es una compra de equipo duradero, no existencias diarias.
El pago sale exclusivamente de la cartera finita del NPC. El casco se pone
automáticamente al montar, igual que el del jugador.

La entrada casco_moto (o el id de casco configurado en los datos) de
equipo_especial representa exactamente un casco propio y equipado. No aparece
gratis al montar, no se toma del espíritu y no se duplica al repetir la compra.
El equipo se guarda en la misma Persona. Al liberar un cuerpo ordinario o morir
este, inventario_npc consume ese casco y lo entrega una sola vez a los objetos
del espíritu, junto con las demás pertenencias reales. No se cambia el régimen
de propiedad del núcleo.

## Verificación preparada

pruebas/test_posesion_motos.py cubre los mandos de siete modelos, impactos
nativos contra otro vehículo y una fachada real, los cuatro niveles, la compra
desde el menú, límites de distancia/horario/dinero/control, casco del espíritu
separado, lesiones NPC, muerte, recibos, guardado fresco y remontar la moto
caída. También conserva una caída real del jugador normal y rechaza bicicleta,
aviación y toma de control de un miembro del núcleo. No son pruebas físicas
realizadas por una persona.

Controles negativos en procesos separados:

```text
python herramientas/comprobar_regresion_posesion_motos.py
```

Fuerzan la omisión de caída, un casco inexistente y la pérdida del estado
tumbada para que sus pruebas nativas deban fallar. El editor y los datos de la
caída son los existentes; este tramo no añade campos de configuración.
