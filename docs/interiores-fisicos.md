# Physical grocery and bakery interiors

Supported floor plans are Paco's Groceries in Puerto Bravo and Sorrentino's Bakery (`nc_panaderia`) at its actual New Calder premises in 1929. Both original shop menus remain available. A separate **Free roam inside the building** entry requires the actual nearby door and preserves its existing access rules. Other buildings keep their existing combat rooms until they receive an audited floor plan.

Use the arrows to walk with the selected walking controls. Shelves and the counter are solid obstacles. **L** lists named landmarks with distance and bearing; it does not teleport you. **Enter** beside a shelf adds a product to an unpaid order, and Enter at the counter opens payment. **Escape** lists the landmarks, including the exit. Enter beside the actual door returns to the street. Where nearby loot takes Enter priority, L → Use the nearby point still uses the shelf, counter or door.

The counter calls the existing generic `Compra.comprar_productos` path. These two original shops have native daily product availability; neither is registered with the finite stock ledger used by the separate community commerce services. The bakery retains its original catalogue, prices, currency and availability rules. No second stock or till balance is created. Prices, carrying capacity, payment, lot quantities and expiry dates remain native. Stale, repeated, remote, closed-shop or changed-body callbacks cannot purchase a pending order. The basket is unpaid and is discarded on leaving.

Staff and customers are the real canonical people already present. A persistent cashier is created only when the shop has no assigned native employee. The cashier has native needs, health and a real pocket; save/load preserves that person's body and belongings, and death does not generate a replacement. An actual assigned employee takes priority without cloning or deleting the prior person. A core member's cashier identity follows the same explicit spiritual lifecycle receipt as other core members.

Existing need-driven customers approach the actual street door and enter as the same canonical person. While this physical room is active, newly arriving customers queue and walk to the counter before the existing native purchase is committed once. The counter checks their current body, actual room position, available cashier, current offer, opening hours and real pocket. Customers who had already paid before the room opened retain their original receipt and are never charged again. They leave through the physical exit before resuming the original native return route. Saving or closing the room cancels unpaid requests without charging, consuming food or discarding their return route. Already active approaches to this shop are updated in a bounded set while its interior is open. No decorative customer population is generated.

Room positions are keyed by the current native body ID. The staff role owns only `comunidad.interiores.personal[mapa + "::" + lugar]`; it does not create a second person in the ordinary needs save table. The existing temporary projection keeps street coordinates, outdoor projectiles and vehicles separate from room coordinates.

Possession uses the canonical host through the room's actor-control port. A host can observe, move, fight and use supported native loot interactions; this counter does not spend the source spirit's money on the host's behalf. Observer spirits inspect landmarks without buying. Entering an empty room never clears wanted status.

## Data and scope

`data/datos/interiores_fisicos.json` defines Paco's base plan. The separate bundled `data/mods/new_calder_interiores.json` requires the native `new_calder` mod and supplies Sorrentino's plan; without that dependency the native loader skips the extension. Base-only data never reference an absent New Calder map. Both data files and the editor define the bounds, solid furniture rectangles, route grid, door, shelves, counter, staff point, customer positions and maximum simultaneous outside approaches. Invalid or disconnected plans do not enable a partially working free-roam menu.

Paco has a 24-metre square layout; Sorrentino has a distinct 20-metre square layout with bread shelves, provisions, its own counter and its own persistent shop assistant. Both use a one-metre cardinal route grid and a two-metre interaction radius. NPC speed, injury modifiers and time scaling remain native. Routes go around solid furniture; walking does not gain vehicle inertia.

The full parked-vehicle ownership journey, citywide employee schedules, pursuing police crossing doors, and more building plans remain later stages. They are not represented by cosmetic duplicates or fabricated receipts.

## Verification

`pruebas/test_interior_panaderia.py` checks the real 1929 shop, native daily availability and payment, solid furniture, customer checkout, opening hours, and separate clerk identities through travel and save/load. `pruebas/test_caja_clientes.py` checks physical customer checkout, zero world time, cashier/hostility/closure/funds interruptions and unpaid save/close cancellation. `pruebas/test_interiores_fisicos.py` drives the real shop menus, movement and checkout and checks collisions, stale callbacks, native customer entry/exit, persistent identity and core-body replacement. Related suites are `test_combate_interiores`, `test_posesion_interiores`, `test_necesidades_npc`, `test_comercio_local`, `test_nucleo_espiritu` and the data/editor schema gate. The negative controls are in `herramientas/comprobar_regresion_interiores_fisicos.py`.

A saved source candidate and automated test definitions are not a claim of completed live audio play. The integration workflow records the actual native test results.
