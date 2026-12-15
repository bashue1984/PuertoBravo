# Controladores de vehículos que faltan en la posesión

Auditoría de solo lectura sobre 0516edc824897d5b880830463f7406a6fe09bd7c.
La moto se revisó además en la propuesta 669abfa3bee3ea70703bbb56ad3df83db3163e2c.
Este documento no habilita bicicletas, aeronaves ni ferrocarril. El siguiente
tramo autorizado, después de pasar la puerta de pruebas de motos, es la
bicicleta fiel a su comportamiento actual. No se añade gasto de aliento.

## Bicicleta: mismo vehículo, sin motor

El modelo nativo bici, en data/datos/vehiculos.json, tiene velocidad máxima 9,
aceleración 4, freno 10, salud 30, motor_bici y trabajo paqueteria.
Es un Vehiculo real, por lo que admite el mismo recibo de cuerpo y vehículo
de vehiculo_actor, el guardado RV y la exclusión del segundo controlador IA.

Conduccion.conducir usa los pedales y la física común. No hay un controlador
nativo de esfuerzo al pedalear que haya que trasladar: aliento.actualizar_aliento
solo consume al correr a pie; excluye j.veh tanto de correr como de andar y
recupera aliento mientras se está en cualquier vehículo. Combustible.gasta
excluye motor_bici. Conduccion._subir reconoce la ausencia de motor y no
necesita llave. Conduccion.alternar_motor responde No tiene motor.

El adaptador mínimo debe:

- Admitir exclusivamente las bicicletas nativas reconocidas, conservando las
  exclusiones de aeronaves, ferrocarril, red, misiones, remolque y propiedad
  protegida. No basta con quitar todos los filtros de sin_motor.
- Usar la misma Persona, el mismo Vehiculo y los recibos ya existentes;
  montar/desmontar no presta ni reemplaza Jugador.
- Conservar mandos cardinales o de giro, velocidad y frenado nativos, desgaste,
  terreno, colisiones y el puerto de caída de motos. Sin gasolina, puente,
  arranque ni apagado de motor. La E debe explicar la ausencia de motor.
- Conservar el casco real pagado por el cuerpo y su transferencia ordinaria
  de una sola vez. No crear otro casco al montar una bicicleta.
- Dejar el aliento del cuerpo como está: no inventar un consumo por pedalear
  ni modificar el aliento, habilidades o estadísticas del espíritu.
- Mantener paqueteria fuera de este tramo. Ese nombre en el modelo no concede
  acceso a misiones, pagos, sanciones ni progreso laboral del Jugador.

### Aceptación nativa de la bicicleta

1. F junto a la bici real libre y abierta monta a la misma Persona, retira
   esa Persona de la lista peatonal y la conserva una sola vez como ocupante.
   Lejos, cerrada, ocupada, ajena protegida o con otro controlador: rechazo
   antes de cambiar recibos, inventario o posición.
2. Flechas nuevas y mantenidas conducen con la configuración real:
   última dirección cardinal, cambio perpendicular sin pérdida artificial,
   opuesta frena antes de invertir; el modo de giro conserva su física.
   Una flecha retenida al montar o caer no pasa al nuevo contexto.
3. Con litros a cero y marcas previas de motor apagado no se impide pedalear.
   No hay gasto de combustible, espera de puente ni sonido de arranque.
   E no crea ni alterna un motor. El reloj mundial detenido detiene al cuerpo.
4. Choque nativo contra una pared y otro vehículo: caída del mismo cuerpo,
   salud y lesión propias, sin devolverlo al asiento después de desmontar.
   El casco adquirido reduce el daño; el casco del espíritu no interviene.
5. Guardado y carga frescos montado, desmontado y tras una caída: exactamente
   un cuerpo, una bici, el mismo recibo, casco y cartera. Un recibo cerrado no
   vuelve a montar al cuerpo. La bicicleta caída se puede levantar con F.
6. Muerte y liberación: mismos bienes reales transferidos una sola vez;
   ningún daño, experiencia de conducción, estadística o gasolina del alma
   se toma prestado. El núcleo conserva su propiedad y voluntad.
7. J o cualquier acceso laboral no activa paqueteria del Jugador mientras
   controla este cuerpo. No se mezclan trabajos ni recompensas.
8. Controles negativos deben detectar pérdida del ocupante, segundo paso IA,
   exigencia de gasolina, casco prestado y reutilización de un recibo cerrado.
   Mantener las pruebas nativas existentes de coches, barcos y motos.

## Aeronaves: vuelo local antes de travesías

Vuelo.vuelo_controles posee fases de tierra, despegue, vuelo, aterrizaje y
fallo de motor; el despegue pertenece a D. Vuelo.vuelo_prep inicializa altura
y queroseno. vuelo_libre.despegar, soltar y paso exigen v is p.j.veh y parte
del guardado escribe j.x/j.y. Vuelo.vuelo_herida y aterrizajes aplican daño
al Jugador. Esos caminos no pueden usarse cambiando temporalmente p.j.

Un primer tramo coherente sería solo la aeronave real en el mapa actual:
entrada en tierra, D, altura física, combustible propio, aterrizaje seguro
y caída sobre su conductor real, guardado de fase/altura y salida del mismo
cuerpo. Debe seguir usando la física y los valores del modelo, no un segundo
vuelo simulado. Las preferencias de movimiento corresponden al medio real.

El cruce de mapas necesita otro puerto. Vuelo.vuelo_borde abre Crucero
(vuelo_pantalla.py), una pantalla con pausa del mundo, ruta y altura propias.
Sus incidentes, multas, horas, llegada y recompensas tienen efectos sobre
el Jugador. Vuelo.vuelo_llegar también cambia el mapa y la posición fuente.
Hay que separar vista de mundo, ancla del espíritu, identidad de aeronave,
recibo de viaje y efectos sobre el ocupante. El puerto de barco demuestra
el patrón de custodia, pero no sustituye estas reglas de vuelo.

Aceptación posterior: aeronave/cuerpo únicos; D y aterrizaje real; cero
queroseno y caída; daño y equipo del ocupante; reloj mundial; altura/objetivos;
guardado en cada fase; bordes sin arrastrar el alma; viaje cancelado, repetido
o cargado sin pagos, tiempo ni recompensas dobles. No habilitar el crucero
mientras ese puerto no esté listo.

## Ferrocarril: custodia del servicio, no coche libre

ferrocarril.robar_cercano busca p.tranvias y p.tren: son registros de tráfico
ferroviario, no los Vehiculo de la calle. La Cabina nativa conserva servicio,
ruta, posición escalar sobre la vía, velocidad, mando, puertas, señales,
horarios y pasajeros. El tranvía marca a_bordo en su mismo registro; el tren
se retira de p.tren al abrir el servicio. No hay equivalencia automática con
un modelo ferroviario usado por el truco de circulación libre.

Cabina._fisica es física sobre ruta. _terminar y _cobrar modifican horas,
mapa, posición, dinero y progreso del Jugador. El siguiente adaptador deberá
atar un cuerpo real al servicio y registro ferroviario originales mediante
un recibo propio, separando pasajeros y pagos. No debe crear un Vehiculo
duplicado para fingir que ya controla el tren.

Aceptación posterior: mismo registro y servicio antes/durante/después;
ruta, señales, puertas y frenado nativos; abandono/deceso/carga sin pérdida
de pasajeros ni materialización doble; salarios y delitos del actor correcto;
sin movimiento libre ni trabajos o fondos del espíritu prestados.
