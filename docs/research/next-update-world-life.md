# Next update research: connected NPC lives and populated interiors

Research date: 13 December 2026. Scope: source audit and proposed implementation stages, not implemented behavior.

## Evidence baseline and boundaries

This audit inspected the released community tree at `dfc96be1af243c027a5826c672efd805b697b297` in `bashue1984/PuertoBravo`, the default-branch merge of the tested 1.8.6.1 source. Source links below are relative to this repository; line anchors describe that baseline and can move after implementation.

No runtime code was changed, no local checkout was created, and no new test or build was run for this audit. Listed tests are existing regression starting points, not evidence of a fresh successful run. Code search returned no useful results, so the audit used exact-revision directory inventories and file reads.

Approved requirements are recorded in [the next-update proposal](../future-building-free-roam.md). The architecture below is a recommendation for fulfilling them, not a claim that the user selected each internal representation.

## Approved outcomes

- Populate indoor free roam with real staff, customers, visitors, pursuers and hostile NPCs, retaining normal business and service menus.
- Ordinary NPCs as well as phone contacts use their own parked or stopped vehicles and connected travel, shopping and service routines.
- Transactions use real money, stock, possessions and consequences. Indoor actors retain their identities and state.
- Keep Backspace available during manual work when its existing permissions allow it. Slow or stopped world time must affect customer patience and timed events while permitted player order inputs remain usable.
- Preserve legitimate access restrictions, detection, police search rules, save/load, era pause and existing player/body ownership.
- Use a bounded first complete grocery-and-street route before claiming broad building coverage.

An empty interior is not an automatic way to erase wanted status. A pursuer that sees the player enter may follow under native access rules; a lost trail must not reveal an interior location by magic.

## Current architecture and the concrete gaps

### 1. Combat rooms are temporary actor projections

[combate_interiores.py](../../juego/combate_interiores.py#L209) has a useful local combat adapter, but it is not a full populated building simulation:

- `Recinto` creates a 100-unit wrapper whose walkable square is only coordinates 38 through 62. `ruta()` returns a direct endpoint clamped into that square. There are no shelves, tables, room connections or obstacle-aware paths.
- `Escena.actualizar_actores()` selects existing people whose `necesidades_lugar` and `necesidades_mapa` match the building. Opening the scene refreshes that list; the inspected update path is not a continuing street-to-room transfer system.
- `activar()` swaps the active world/person/vehicle lists and temporarily projects coordinates. `restaurar()` restores the street context after the operation.
- `a_dict()` saves objects, explosions and fires. It deliberately does not save another copy of each person or persist independent interior actor positions.
- `actualizar()` updates combat, world time and supported local systems. Exterior actors receive physiology, justice and damage updates, but ordinary street traffic and population are deliberately not run with interior coordinates.
- `con_menu()` supplies the existing “Combatir dentro del edificio” entry. Renaming this alone cannot create the requested life simulation.

The existing isolation protects outdoor projectiles, actor identity and vehicle pose. Reuse those protections while replacing or adapting the spatial/context boundary deliberately.

### 2. Physical interior maps and menu room lists already exist

[navegacion_interiores.py](../../juego/navegacion_interiores.py#L83) supplies physical doors between maps of one canonical building:

- `destino()` checks reciprocal door links, building identity, locality, playable-map access and valid transition duration.
- `presente()` checks the actual current map, place, body, vehicle, distance and access context.
- `PasoInterior` tracks menu generation.
- `menu()` revalidates captured state before and after time advancement and permits the return exit after closing hours.

[sistemas.Interior](../../juego/sistemas.py#L527) and `Local` instead use a room-list interface with `pausa_mundo = True`. They support useful existing home/business actions but not physical navigation around furniture.

Recommendation: retain the distinction between physical map doors, the combat scene adapter and menu room lists until a common location/access contract is implemented. Reuse reciprocal doors and existing service menus; do not replace them with unvalidated direct-line teleportation.

### 3. NPC need-driven visits are real, but mostly abstract indoors

[necesidades_npc.py](../../juego/necesidades_npc.py#L283) already has useful behavior:

- `_planear()` selects an affordable open service and a walking route.
- `persona()` follows the route using native collision and bounded movement steps.
- `_entrar()` revalidates opening, availability, price and money, pays, then sets the interior presence markers.
- `_terminar()` applies consumption/care effects and arranges a return route.
- `_libre()` yields to mission, combat, custody, companion and other controllers.
- `avanzar()` bounds catch-up work; `avanzar_fisiologia()` intentionally handles exterior bodies without moving or duplicating them during an interior scene.
- `guardar_persona()`, `guardar()` and `restaurar()` preserve supported actors and deduplicate needs identities.

The current service route does not include general boarding, driving, parking and reclaiming a vehicle. Actors currently inside vehicles cannot begin the ordinary needs route. Building presence is a marker rather than a doorway-to-counter path.

Recommendation: extend the purpose/routine abstraction around these native needs and interruption rules rather than creating a second independent hunger, wallet or shopping loop.

### 4. Ordinary parked cars and pedestrians are not a persistent owner fleet

[Partida._poblar()](../../juego/partida.py#L2638) creates ordinary parked cars from parking slots, traffic with `ocupado = True`, and background pedestrians. These inspected creation paths do not assign a durable canonical NPC owner/driver pair.

Unprotected parked vehicles can be removed beyond 170 metres, traffic beyond 240, and pedestrians beyond 110. Mission/tagged/player-owned and otherwise protected objects have exceptions. A routine that merely remembers a Python reference would break when population cleanup runs.

[Conduccion.actualizar_vehiculos()](../../juego/conduccion.py#L1628) explicitly skips vehicles with `ia = "aparcado"` or `None`. Other native AI paths cover traffic, police, enemies, chauffeur, ambulance, boats and fire service.

[Persona and Vehiculo constructors](../../juego/entidades.py#L328) assign runtime counter IDs. These should not silently become persistent ownership identifiers.

Existing reusable identity pieces:

- `necesidades_id` and the needs persistence adapter;
- canonical lifecycle body IDs and [ciclo_vida.canonico()](../../juego/ciclo_vida.py#L126);
- social contact IDs and managed subsystem records;
- player vehicle persistence in [misvehiculos.py](../../juego/misvehiculos.py#L370);
- specialized persistent worker/vehicle pairs in [reparto_npc.py](../../juego/reparto_npc.py#L61).

The milk delivery implementation is a useful bounded example: real routes, stock and wage reservations, worker/vehicle state, interrupted deliveries, restoration and physical damage. It is not a ready-made general owner-reclaims-car system.

Recommendation: introduce a subsystem state record for supported ordinary owner/vehicle pairs and their routines. Separate durable IDs from active entity references. Detailed entities may be unloaded, but canonical ownership, location, health, cargo and routine phase must remain reconcilable. An unowned parking-slot sample must not be arbitrarily assigned to the nearest pedestrian.

### 5. Commerce currently has several different accounting paths

[ComercioLocal.comprar_npc()](../../juego/comercio_local.py#L425) already provides finite stock, a real NPC wallet, shared till and transaction receipt deduplication. `_anotar()` prepares the ledger update before it is made visible.

Important constraints:

- Current context checks expect a current-world canonical place, a customer in the `camino` phase, and proximity to the exterior location. An interior transaction needs an equally strict presence certificate; simply dropping those checks would permit stale or remote purchases.
- Need-driven consumption records a paid offer and later applies its effects. General takeaway purchases need actual retained item lots, including spoilage and later use, rather than only a purchase message.
- Generic grocery availability is daily availability, not the same finite ledger.
- [dependiente.Turno](../../juego/dependiente.py#L163) uses section-level stock for owned premises and an abstract stock value of 99 for non-owned stores.
- [Clientela._hora()](../../juego/clientela.py#L242) independently models hourly customers and stock consumption. It currently skips certain manually attended local contexts; a new spatial scene must preserve or replace this coordination explicitly.

Recommendation: define a transaction adapter for the first grocery. It must map native item/section stock, till, NPC money and receipts without manufacturing parallel inventories. Physical sales and abstract background demand need an ownership boundary so the same purchase is not counted twice.

### 6. Manual grocery patience is counted in actions, not wall time

This changes the implementation diagnosis.

[Turno.paso()](../../juego/dependiente.py#L278) increases `cliente["pasos"]` once per section change, warns at a threshold and makes the customer leave when the patience budget is exceeded.

[PantallaTurno](../../juego/dependiente.py#L720):

- has `pausa_mundo = True`;
- calls `turno.paso()` after an arrow changes the selected room/section;
- has no explicit Backspace handler;
- inherits room-list behavior from `sistemas.Interior`.

[terminar()](../../juego/dependiente.py#L983) advances several game hours at the end of the shift and then awards results.

Thus adding Backspace alone will not freeze patience. Multiplying an assumed wall-clock timer is also insufficient because that timer does not currently exist.

Recommended migration: give the active manual shift an explicit effective-world-time budget and use it for patience, arrivals and timed events. Choose calibration from the existing normal-speed action budget so ordinary play is not accidentally made much harsher. Keep manual order controls on player input. Track already-served shift time and settle only any intentional remaining time once, avoiding a second full `pasar_horas()` charge.

[trucos_tiempo.abrir()](../../juego/trucos_tiempo.py#L24) already validates the current player and permissions and exposes the existing Backspace control menu. Reuse it rather than creating another time cheat. Preserve the same shift/order object and reject callbacks after body, game or menu ownership changes.

## Suggested architecture decisions

These are research recommendations pending implementation review.

| Concern | Recommended contract |
| --- | --- |
| Canonical identity | Durable actor/body and vehicle IDs; active entities are projections of one authoritative record. |
| Control ownership | Exactly one controller owns an actor's movement/purpose at a time. Mission, custody, combat and player possession can interrupt a routine. |
| Location | One authoritative location: street, vehicle seat, building/floor/room or abstract offscreen state. Transfer is explicit and does not clone the actor. |
| Routine | Persist an interruptible sequence: walk to vehicle, board, drive, park, walk to doorway, enter, queue/service, leave, reclaim. |
| Persistence | Save canonical state and enough routine progress to resume. Do not serialize the same person independently as street, passenger and room occupant. |
| Shopping | One real stock/till transaction with a stable receipt. Item possession and consumption follow the committed result once. |
| Simulation budget | Detailed navigation for a bounded active set; reconcile supported abstract travel/demand before rematerializing actors. |
| Time | One effective world elapsed clock for NPC routines and shift timers; player input retains existing independent behavior. |
| Access | Shared native door/service permissions, with explicit lawful-pursuit behavior and no universal locked-door bypass. |
| Presentation | Data-defined landmarks, keyboard/controller navigation, F1, translations and spatial sounds for actual actors. |

Keep new mechanics in a subsystem and its serializable `Estado`, per [AGENTS.md](../../AGENTS.md). Do not add another `Partida` base class or grow grandfathered oversized files. Extract narrow adapters if an existing large module needs a hook. Keep reusable content/layout definitions in native data with editor schemas.

## Staged first complete route

### Stage A: contracts and one grocery

Select one existing grocery and adjacent street. Inventory its real stock, till, employee, work shift, door and parking data. Define the smallest validated interior layout: entrance, counter, shelves, clear walkable space and exit.

Deliverable: the player can enter, navigate, select real objects/people, use the ordinary grocery menu and leave with unchanged body/vehicle ownership. No broad population claim yet.

### Stage B: one canonical customer and vehicle

Create or adopt one supported ordinary noncontact owner/vehicle pair through the canonical record policy. Demonstrate the complete route:

1. Walk to the owner's actual parked vehicle.
2. Board and drive under native road/vehicle rules.
3. Park at a valid location and leave the vehicle.
4. Enter the grocery through its real doorway.
5. Complete one affordable real purchase; retain or consume the acquired item correctly.
6. Exit, reclaim the same vehicle and continue the routine.

Save/load and interruption cases are part of this stage, not a later polish task.

### Stage C: employee and manual shift

Bind actual customer identity to the order rather than creating a second decorative customer. Integrate Backspace and effective world timing. Reconcile abstract client demand, finite stock and completion rewards.

### Stage D: pursuit and compatible venue expansion

Allow a real officer or hostile NPC to follow the same doorway when native detection and access permit it. After the full grocery route passes, expand the adapter to compatible shops and food venues. Larger, multi-floor or unusual premises remain explicit later milestones.

## Acceptance and failure controls

| Area | Required native evidence |
| --- | --- |
| Identity and transfer | Same canonical NPC/body and vehicle across street, seat and interior. No second actor on re-entry or load. |
| Real navigation | Route avoids shelves/tables/closed doors, reaches counter and exit, and cannot trap actors in obstacles. |
| Ownership interruption | Stolen, occupied, destroyed or inaccessible vehicles cause a real wait/fallback/aborted errand. No replacement car, revived owner or silent repair. |
| Transaction | Player and NPC racing for the last unit yield exactly one sale. Money, stock, till and acquired item change once. |
| Consumption | Paid food is used after the native duration; interruption/load cannot charge again or grant duplicate effects. |
| Population budget | Leaving detailed range cannot delete a supported routine's canonical state or recreate its possessions. |
| Abstract demand | Physical shopping does not also count as an abstract Clientela sale. |
| Doorway pursuit | Visible pursuit can continue indoors; a lost trail does not grant location knowledge. Empty rooms do not clear wanted automatically. |
| Shift controls | Backspace returns to the same order and player context. Permission denial still works. |
| Shift time | At 100%, 5% and 0%, timers scale correctly; at zero, manual order inputs remain usable. No expiry backlog on closing a menu. |
| Completion | Finishing/replaying/stale callbacks do not repeat wages, stock changes, shift hours or receipts. |
| Era/body changes | Inactive-era routines stay paused. Body changes and reincarnation preserve appropriate world state without retaining stale input ownership. |
| Audio/accessibility | Real people and landmarks are discoverable through keyboard, speech and spatial cues; ambient sound does not fabricate a witness. |

Run architecture checks first when implementation starts, then focused tests through actual entry, movement, purchase, work, pursuit and save handlers. Intentionally break transfer deduplication, time scaling and transaction replay protection once and verify the tests fail; restore the implementation afterward.

Useful existing regression files:

- [test_combate_interiores.py](../../pruebas/test_combate_interiores.py)
- [test_navegacion_interiores.py](../../pruebas/test_navegacion_interiores.py)
- [test_necesidades_npc.py](../../pruebas/test_necesidades_npc.py)
- [test_comercio_local.py](../../pruebas/test_comercio_local.py)
- [test_reparto_leche.py](../../pruebas/test_reparto_leche.py)
- [test_186_clientela.py](../../pruebas/test_186_clientela.py)
- [test_188_interiores_y_secuestro.py](../../pruebas/test_188_interiores_y_secuestro.py)

## Open implementation questions and resume point

The next session should choose the concrete grocery and resolve these internal design questions before coding the broad routine system:

- How are legacy ordinary parking slots assigned durable owner records without retroactively stealing player or mission ownership?
- Which canonical actor registry owns an ordinary noncontact that becomes persistent through a routine?
- How does the first grocery map section-level stock to actual item lots without two competing stock totals?
- How is normal-speed patience calibrated when migrating from section-change counts to elapsed world time?
- Which shift time is served continuously, and which optional remainder is intentionally advanced at completion?
- How does physical simulation hand back to bounded abstract demand without counting a sale or arrival twice?
- Which existing map/editor schema can represent the first layout with the smallest coherent extension?

Do not repeat this source audit from scratch. Re-read only the affected functions after comparing the implementation baseline with the exact revision above. Begin with Stage A contracts and a focused design diff; runtime implementation and its validation remain outstanding.
