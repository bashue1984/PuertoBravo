# Possession: boats and separate world views

This checkpoint connects the existing possession controller to native boats and linked docks. It does not replace the source player with an NPC-shaped player profile.

## Controls and limits

- F boards an unlocked, unoccupied, stopped car or native boat beside the controlled adult. The boat stays the same vehicle, with its actual driver, equipment, fuel, condition and cargo.
- Enter launches or docks a stopped boat beside an actual paired dock. The body menu also offers launching or swimming through that dock.
- On water, arrows use the separate water movement preference. The NPC uses world time, including a stopped world. It does not inherit the source spirit's personal movement, weapon, resource or protection cheats.
- F exits a stopped boat into the water. X dives or surfaces. Enter at a linked dock takes the swimming body ashore.
- Swimming and diving use the body's saved air and breath. Empty air forces surfacing with damage; exhaustion causes repeated physical drowning damage. These events injure or kill the actual NPC, never call the source player's hospital/respawn routine, and never borrow the player's scuba gear.

The numeric swimming, diving, air and drowning settings are in the existing `posesion` section of `data/datos/posesion.json` and its editor form.

## One source profile, one current body

`jugador.mapa` and the source position remain anchored while the NPC's active world view moves. `posesion_datos.vista` records the source anchor and a transition receipt; the existing possession references identify the current host, current map and actual vehicle journey.

Loading validates that exactly one native needs or vehicle row owns that body and needs ID. A boarded body occurs only in the actual RV vehicle row. Invalid source, body, vehicle or journey references keep the game on the source map without recreating that host. The view is chosen before native needs/vehicle restoration. The source position is not clamped to coordinates in a different map, and source companions are not spawned into that map.

Releasing possession, disabling powers or settling the actual host's death intentionally puts the spirit in the host's current map and position. Identity and personal resources remain the source player's; the previously agreed ordinary-NPC belongings transfer still settles once. Core members retain their separate autonomous supervision and property rules.

## World ownership

Native needs, family, employment, risks, rail resources and vehicle records retain the world left behind. Departing vehicles are silenced and deactivated without marking them dead. Exact vehicle IDs restore parked and ambient vehicles, including their finite payloads. Player-owned vehicles stay in the existing owned-vehicle store rather than getting a second RV owner.

Ground loot without another native persistent owner has one map record in `posesion_mundos`. Cassettes and thrown weapons retain their existing owners. Loading or returning to a map restores each recorded object once; picking it up does not cause a subsequent frame to recreate it.

The new events are `antes_cambiar_vista_actor` and `vista_actor_cargada`, with keyword payload `actor`, `origen`, `destino`, `recibo`. The travel subsystem routes these only to world-owned staff, production, delivery and pending-gift adapters. Native player map-change callbacks for missions, rewards, eras and discovered areas are not invoked. Cross-era travel is outside this checkpoint.

## Explicit remaining controller boundaries

Departure refuses before changing ownership if another live service owns an unsupported vehicle or passenger, a callback owns cargo, or the source has an active companion/controller that has no off-map adapter. This includes active player dogs, player doubles, pursuit roadblocks and active jobs, fishing or wars. The existing objects remain present and unchanged. This checkpoint does not yet drive aircraft, motorcycles, trains, special service vehicles or core members.

## Validation

`pruebas/test_posesion_agua.py` exercises native boarding/Enter travel, finite fuel and air, actual host death and release, real save/reload, preserved source companions and parked cars, invalid/replayed saved references, retained ground loot and refusal of unsupported controllers. Its deliberate negative control disables source-map preservation and must fail the native source-anchor assertion. Source review and test execution are separate; CI results are reported by the integration owner.
