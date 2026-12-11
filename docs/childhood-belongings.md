# Childhood belongings and guardian custody

Items acquired during childhood remain in the native player inventories. Real weapons, substances, adult items and the additional objects in `infancia_pertenencias` are announced as **Locked until age 18**. School games use their existing supervised activity system and do not equip these real weapons.

Press I from the family menu, or choose Your belongings. The two sections distinguish ordinary belongings from items held by the guardian. An explicit handover moves the displayed quantity to guardian custody. New acquisitions of the same item are not silently confiscated.

Custody is saved in `Jugador.infancia.datos["custodia"]` as references consisting of inventory category, item identifier, storage location, quantity and guardian identifier. Weapons, ammunition, upgrades, counters, backpack entries, food lots and house storage remain in their original native structures. Custody never inserts an item into an NPC's death loot.

When the actual player age reaches 18, all custody references and age locks clear, including during the story transition before prison release. Existing scene restrictions continue to apply: the guided view remains during the story transition, with unlocked labels, until the native adult scene begins. If the holding guardian dies first, the held items return to the ordinary belongings section but retain any applicable age lock. Repeated checks never award replacement objects.

Native saves and estates therefore retain the same property. The normal heir/New Game Plus rules still determine what that next life inherits; custody does not create a separate estate or discard items before that decision.

## Integration contract

Register `infancia_pertenencias` in the world data sections and call `editor.esquema_pertenencias_infancia.aplicar` from the editor schema registration.

The existing childhood subsystem should call `infancia_pertenencias.actualizar(self.p)` after updating ages and after `infancia_familia.actualizar(self)`. It releases guardian references from canonical family deaths and clears custody as soon as age 18 is reached. No new state class, duplicate ownership store or Partida mixin is needed.

The childhood menu's I shortcut and belongings entry should call `inventario.abrir(self.s.p)` after the existing `vigente(self.s, self)` check. Its existing parent input handler remains in place for other keys. The normal weapon menu should return early when `menus_pertenencias_infancia.desviar(p)` returns true.

The supplied native modules now use the shared guards before mutations; the weapon hooks remain for the root combat integration:
- Weapon acquisition keeps the weapon and ammunition, but only auto-equips it if `permitido(self, "armas", ident)`.
- Weapon selection may select fists during childhood. Block any other string, numerical or cycling selection before changing the selection. Reload checks `bloquear(self, "armas", self.j.arma)` before touching ammunition. Existing holster restoration delegates to weapon selection.
- Substance consumption checks `bloquear(self, "sustancias", ident)` even when `de_inventario=False`.
- Food consumption, transfer and cooking first enforce the guided scene restriction. Food consumption also checks `bloquear_lote(self, lotes, lote)` before consumption. This distinguishes carried food from the same product in a house.
- Jetpack takeoff checks `bloquear(p, "objetos", "jetpack")`; unassisted flight also remains outside the guided childhood scene. Hyperdrive availability requires `permitido(p, "objetos", OBJETO)`.
- A protective-equipment toggle must check `bloquear(p, "objetos", ident)`. Explicit custody also removes the equipped mask/earplug flag.
- The extracted native medical-item helper checks `bloquear(self, "objetos", "botiquin")` before spending the item.

`inventario.py`, `mochila.py` and `menus_cocina.py` in this change route guided-scene inventory entries to the guided view. Backpack drop, storage, sale and stale native callbacks reject childhood mutations before changing native inventory. The view itself supports inspection and explicit guardian handover, not ordinary native use or sale. Scuba bonuses check whether the owned gear is available, and parachute entry points check custody before consuming a parachute or leaving a vehicle.

`retener(p, categoria, ident, cantidad=None, lugar="")` is the explicit custody API for later guardian events. Omit quantity to retain the currently unheld quantity. It returns the newly held amount. It never confiscates fists or nonexistent items. Do not use the police confiscation method for guardian custody.

## Validation

`pruebas/test_infancia_pertenencias.py` checks quantity splits, subsequent acquisitions, weapon upgrades and ammunition, native save round trips, storage separation, food metadata, guardian death, release at 18, unknown future weapons and repeated cleanup without creating property.

`pruebas/test_infancia_pertenencias_integracion.py` checks the narrated I/menu path, explicit handover, stale callbacks, native acquisition/selection/reload, both substance-consumption modes, actual game saves and the childhood-to-adult boundary. It requires the integration hooks above.

These tests are authored for the repository's cloud validation. No local build, installation or release is performed by this change.
