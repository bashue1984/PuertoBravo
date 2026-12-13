# Posesión: núcleo corporal en desarrollo

Este núcleo controla la Persona real. El objeto Jugador conserva el alma, sus
bienes, su dinero y sus recuerdos; no se usa como cuerpo prestado. Al liberar el
cuerpo o morir este, sus pertenencias reales pasan al espíritu una sola vez.

## Acceso y mandos

Desde la forma espiritual, activa Poderes del espíritu, selecciona una persona
adulta y abre Espíritu y reencarnación, Poseer a la persona seleccionada.
El núcleo admite peatones civiles, enemigos, miembros de bandas y policías sin
otro controlador. Rechaza papeles de misión, red, pasajeros, interiores y viajes.

Durante el control: flechas para caminar, Mayúsculas para correr con aliento
limitado, Q para seleccionar, Espacio para atacar y Enter para recoger dinero,
munición del arma actual o un arma cuando no se lleva otra. M, I y Escape abren
el menú del cuerpo. F1 explica sus mandos. El menú permite liberar el cuerpo,
alternar puños y arma, solicitar atención médica o entregarse voluntariamente.

Los trucos personales quedan suspendidos sin borrar sus elecciones. Los relojes,
el calendario, las guerras y la simulación ambiental mantienen sus interruptores
globales. El cuerpo avanza con el tiempo del mundo y se detiene cuando este está
a cero; no hereda la inmunidad temporal del jugador. El cuerpo
conserva su salud, enfermedades, lesiones, edad, necesidades, dinero, arma y
munición. El alma no presta habilidades ni equipo. Los puños y las armas de
fuego usan daño, alcance y cadencia ordinarios; otros tipos de arma se anuncian
como pendientes de adaptación.

La munición finita vive en el bolsillo canónico del NPC. Al observar por primera
vez su equipo se materializa la misma cantidad que el robo nativo podía retirar,
sin rellenarla después. IA, disparos, robo y botín consumen esa misma cantidad.

## Vida, muerte y continuidad

La muerte se liquida por la ruta nativa del NPC. Antes del botín se consumen y
transfieren al espíritu su dinero, objetos, arma, munición restante, protecciones
y ración en custodia. La misma transferencia ocurre al liberarlo vivo, sin acto
de robo ni munición gratuita. El bolsillo queda vacío; poseerlo otra vez no lo
rellena. Un bien nuevo adquirido después puede transferirse una vez también.
Los datos desconocidos de mods permanecen en el cuerpo.
El regreso al espíritu ocurre después de esa liquidación; no cura el cadáver,
no crea un doble, no concede reencarnación ni abre hospital o herencia del alma.
La liberación voluntaria conserva las consecuencias del cuerpo. La protección
compartida del núcleo leal es una excepción explícita y usa las elecciones
autorizadas del alma, no los trucos personales del cuerpo poseído.

Los callbacks llevan una generación del controlador además de la identidad del
alma. Salir y volver a entrar no reactiva compras, ataques ni menús anteriores.
Desactivar los poderes libera el cuerpo y conserva los demás ajustes.

## Límites de este checkpoint

La integración de Partida debe conectar entrada, movimiento, posición, vigilancia
y restauración. El guardado del estado contiene referencias al cuerpo y su
serializador nativo; no guarda otra Persona dentro del alma. La reconstrucción
solo puede vincular un cuerpo único con los mismos identificadores.

La aceptación de guardado/carga, interiores, vehículos, viajes entre mapas y
épocas sigue pendiente. Los vehículos no se conducen mediante un Jugador
clonado y los viajes liberan primero el cuerpo. Los controladores especiales
siguen rechazados hasta que tengan un traspaso explícito.

No se declara terminada la función por compilar este núcleo. Son necesarias
pruebas nativas de los contextos anteriores, daños, detenciones, equipo finito,
callbacks caducados y controles negativos de invulnerabilidad y doble botín.

## Datos

La sección posesion de data/datos/posesion.json y su formulario del editor
ajustan velocidad de carrera, gasto y recuperación del aliento, giro y alcance
de selección. Las reglas de fisiología y justicia del mundo no se desactivan.
