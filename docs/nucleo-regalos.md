# Regalos voluntarios del núcleo

El menú de un miembro presente ofrece regalos separados de los robos y de la posesión.
Un regalo del jugador se elige entre sus pertenencias reales y requiere confirmación.
Al pedir un regalo, el miembro elige un objeto de su bolsillo o una unidad sobrante de
munición. El jugador puede aceptar o rechazar. No se entrega nada al abrir un menú,
solicitar la oferta ni cerrar con Escape.

Los objetos conservan toda su procedencia y metadatos; no se convierten en objetos
encontrados ni dejan de estar marcados como robados. La munición se mueve de depósitos
finitos, incluso si algún truco permite disparar sin gastarla. El miembro conserva su
arma equipada y al menos una unidad al ofrecer munición. Para recibir munición, ambos
deben poseer el arma correspondiente. Una máscara o unos tapones solo se reciben si el
miembro no lleva ya esa protección. Un arma solo se regala a un miembro desarmado: no
se reemplazan pertenencias ajenas. Se conserva exactamente su munición restante y los
metadatos adicionales en el mismo bolsillo del único arma del NPC. Los límites de edad
existentes también se aplican a los traslados.

Cada oferta está ligada a las identidades de los dos cuerpos, sus objetos originales y
el controlador actual. Un cambio de cuerpo, posesión, mapa, objeto o presencia invalida
la oferta. Guardar cancela cualquier oferta pendiente sin consumir nada. Una confirmación
cerrada no puede repetirse. El recibo queda bajo la ficha estable del miembro, separado
de la identidad corporal, de manera que reincarnar no convierte una oferta vieja en una
autorización nueva.

Estas entregas no llaman al robo ni atribuyen un delito. El núcleo no puede ser despojado
al abandonarlo, poseerlo o morir. La protección compartida de sus miembros se conserva;
los NPC ajenos al núcleo siguen las reglas mortales ordinarias.

Pruebas nativas: `pruebas/test_nucleo_regalos.py`.
Controles negativos: `python herramientas/comprobar_regresion_regalos.py`.
