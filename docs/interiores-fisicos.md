# Shopping in physical interiors

Open the shop menu at the door and choose **Free roam inside the building**. The original basket menu remains available. These twelve premises have walkable layouts. The place IDs below identify them even if the spoken name varies with the language.

| Map | Shops |
| --- | --- |
| Puerto Bravo | Paco's Groceries (`tienda_paco`), 24-Hour Supermarket (`tienda_centro`), Central Market (`mercado_pb`) |
| San Lucero | Campus Supermarket (`sl_super`), San Lucero Market (`sl_mercado`) |
| Monteferro | Miners’ Co-op (`mf_economato`) |
| Cala Brava | La Red Groceries (`cb_tienda`) |
| Fuentefría | Mountain Shop (`ff_tienda`) |
| Villaseca | Anselma’s Groceries (`vs_tienda`) |
| Puerto de las Campanas | The apprentices' bakery (`pdc_horno`) |
| New Calder, 1929 | Sorrentino's Bakery (`nc_panaderia`), grocery department at Pemberton Department Store (`nc_almacenes`) |

At the two markets, listen for the fresh produce stall and the bread and dairy stall. The other new shops have separate displays for fresh food, bread and pantry goods, and drinks or prepared meals. Pemberton opens the grocery department only. The original town, era, door, opening hours and access rules still apply.

Use the arrows to walk with the selected walking controls. Shelves and the counter are solid obstacles. **L** lists named landmarks with distance and bearing. **Enter** beside a shelf adds a product to an unpaid order, and Enter at the counter opens payment. **Escape** lists the landmarks, including the exit. Enter beside the actual door returns to the street. Where nearby loot takes Enter priority, L → Use the nearby point still uses the shelf, counter or door.

The counter calls the existing generic `Compra.comprar_productos` path. The shops use native daily availability. The separate finite stock ledger for community commerce services does not cover these grocery counters. The bakery retains its original catalogue, prices, currency and availability rules. No second stock or till balance is created. Prices, carrying capacity, payment, lot quantities and expiry dates remain native. Stale, repeated, remote, closed-shop or changed-body callbacks cannot purchase a pending order. The basket is unpaid and is discarded on leaving.

Staff and customers are the real canonical people already present. A persistent cashier is created only when the shop has no assigned native employee. The cashier has native needs, health and a real pocket. Save/load preserves that person's body and belongings, and death does not generate a replacement. An actual assigned employee takes priority without cloning or deleting the prior person. A core member's cashier identity follows the same explicit spiritual lifecycle receipt as other core members.

Existing need-driven customers approach the actual street door and enter as the same canonical person. While this physical room is active, newly arriving customers queue and walk to the counter before the existing native purchase is committed once. The counter checks their current body, actual room position, available cashier, current offer, opening hours and real pocket. Customers who had already paid before the room opened retain their original receipt and are never charged again. They leave through the physical exit before resuming the original native return route. Saving or closing the room cancels unpaid requests without charging, consuming food or discarding their return route. Already active approaches to this shop are updated in a bounded set while its interior is open. No decorative customer population is generated.

Room positions are keyed by the current native body ID. The staff role owns only `comunidad.interiores.personal[mapa + "::" + lugar]`. It does not create a second person in the ordinary needs save table. The existing temporary projection keeps street coordinates, outdoor projectiles and vehicles separate from room coordinates.

A possessed host uses their own pocket and carries paid groceries in the host's inventory. The source spirit's wallet remains separate. Observer spirits inspect landmarks without buying. Entering an empty room never clears wanted status.

## Data and scope

`data/datos/interiores_fisicos.json` and `data/datos/rutinas_vehiculos.json` contain nine base locations and their customers. The Campanas extension supplies its bakery. The separate bundled `data/mods/new_calder_interiores.json` requires the native `new_calder` mod. Removing that dependency also disables both historical shops' plans and customer routes. Cross-era property counterparts still require their own explicit definitions.

Each plan defines bounds, solid furniture, door, shelves, checkout, staff positions, queue positions and a limit for concurrent street approaches. The one-metre grid provides cardinal routes around the furniture. Interaction works within two metres. The door orientation and the position of each aisle vary across the neighbourhoods. Invalid or disconnected plans do not open a partial room.

## Watching a customer

In an offline game with realistic life enabled, approach a shop during opening hours and wait in free roam. Each supported shop has a regular customer who can arrive in their own car. They start near home, drive to an available space near the shop, walk in, queue, pay with their own money and return to the same car. A closed shop, lack of parking, an interruption or insufficient funds can delay or prevent the trip. Keep the world clock moving to see the journey. A cashier and customers already on foot can use the same room.

Up to four owner routines can be defined per map. This keeps a mod on a different map from taking another town's slots. Owner IDs must still be unique across all maps and eras. Only the current map spawns customers. The game never assigns an unrelated parked vehicle to a customer. These are shopping trips, with no change to employee schedules in other buildings.

## Verification

`pruebas/test_compras_barrios.py` exercises the nine added premises through the native keyboard and checkout paths, tests each owner’s drive, payment and return, and checks English labels and cross-map identity. `pruebas/test_clientes_panaderias.py` covers the two bakery routes. `pruebas/test_interior_panaderia.py` checks the real 1929 shop, native daily availability and payment, solid furniture, customer checkout, opening hours, and separate clerk identities through travel and save/load. `pruebas/test_caja_clientes.py` checks physical customer checkout, zero world time, cashier/hostility/closure/funds interruptions and unpaid save/close cancellation. `pruebas/test_interiores_fisicos.py` drives the real shop menus, movement and checkout and checks collisions, stale callbacks, native customer entry/exit, persistent identity and core-body replacement. Related suites are `test_combate_interiores`, `test_posesion_interiores`, `test_necesidades_npc`, `test_comercio_local`, `test_nucleo_espiritu` and the data/editor schema gate. The negative controls are in `herramientas/comprobar_regresion_interiores_fisicos.py`.

A saved source candidate and automated test definitions are not a claim of completed live audio play. The integration workflow records the actual native test results.
