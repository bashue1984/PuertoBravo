# Ordinary NPC vehicles and a complete grocery routine

Source audit: 13 December 2026, community checkpoint `e2218b150f92cdd27baf0e8fe5cf01eaaf3aafc1`. This is a read-only implementation proposal. Ordinary vehicle ownership and this routine are not implemented by this document.

This refines Stage B of [the connected-world research](next-update-world-life.md) after physical grocery interiors, canonical staff, customer checkout, manual-shift clocks and possessed vehicles have been added. The first acceptance target is a complete street/car/shop/return journey for ordinary people, rather than a new animation or a claim that all anonymous traffic has an owner.

## Current native boundaries

- [Partida._poblar](../../juego/partida.py) creates parking-slot cars and anonymous traffic without assigning a persistent person. It can remove ordinary parked cars beyond 170 metres and ordinary pedestrians beyond 110 metres. Runtime entity counters, nearby names and a passenger flag are not title evidence.
- [necesidades_npc](../../juego/necesidades_npc.py) already selects a genuinely needed, open and affordable service in `_planear`. The actor retains its actual finite pocket, chosen offer and purchase receipt. `_entrar` revalidates the transaction; `_terminar` consumes the paid offer and arranges its exit/return. Do not add another hunger, wallet or shopping simulation.
- [CajaClientes](../../juego/caja_clientes.py) defers an actual arriving customer into the active physical shop, sends it to the counter, and calls that same native `_entrar` once when the real cashier is available. Closing or saving an unpaid checkout preserves return travel without inventing a purchase.
- [Conduccion.actualizar_vehiculos](../../juego/conduccion.py) skips parked vehicles. Its moving AI branches share acceleration, braking, obstacles, traffic lights, `_mover_via` and actual travelled-distance accounting. A new routine steering callback should join this path rather than move a car along the pedestrian route by teleportation.
- [realismo_vehiculos](../../juego/realismo_vehiculos.py) already preserves finite fuel, damage and breakdown state. Ordinary parked cars are currently omitted from its map snapshots unless another explicit controller requires them; a claimed routine car needs an owned include/restore seam.
- [vehiculo_actor](../../juego/vehiculo_actor.py) is a possession adapter. Its `conductor_npc` record is validated against the source player soul, active host and trip receipt. Its entry also implements theft/hotwiring. Do not widen that contract into ordinary ownership or treat its controller marker as a title.
- [necesidades_npc.actores](../../juego/necesidades_npc.py) includes actual vehicle passengers. Staff, core members, labour actors and possession already have exact canonical-body boundaries. One person must remain one actor and one authoritative saved body throughout a routine.

## Smallest coherent implementation

Start with a small editable cap of explicitly established ordinary owner/car pairs and the native grocery `tienda_paco`, on one supported road map. Establish a pair when its ordinary person and parked car are genuinely created together, or from an explicit authored pair. Existing anonymous cars must not acquire an arbitrary nearby pedestrian as their supposed owner. Exclude player-owned, mission, service, tagged, network and otherwise controlled vehicles.

Keep a durable relation containing the owner body ID, enrolled `necesidades_id`, the vehicle's durable `_rv_id` and a binding receipt. Keep ownership separate from the current driver, passenger, map position and movement controller. The relation is not a second wallet, vehicle-condition inventory or body record.

The interruptible phases are:

1. Select the native need/service and walk to the exact owned car.
2. Board that free, available car as its actual driver; ownership permits using its keys without the possession theft/hotwire path.
3. Drive along native lanes and intersections toward a verified parking location near the shop.
4. Stop and park, release only that seat, then walk through the existing door/checkout/consumption route.
5. Leave the shop, walk back to the same car and reclaim it if it is still available.
6. Return by native driving and park, retaining the real actor, belongings and vehicle condition.

The needs planner supplies the purpose and offer. A narrow handoff after planning chooses car travel instead of the long walking leg. The completed native return leg supplies the reclaim boundary. A person being driven must yield its pedestrian movement while keeping native physiology and justice; movement ownership must never be inferred only from proximity.

## Persistence and interruption contracts

On foot, the actual person belongs to native NPC persistence. Aboard, a separate ordinary-driver adapter owns the same person's vehicle-seat snapshot. A saved routine may refer to both identities, but must not serialize another active body/pocket alongside those authoritative rows. Restore validates body, needs ID, vehicle ID, receipt, map and phase, and rejects dead, conflicting or historical identities. Never recreate a corpse or replace a missing car with the same model.

Retain the bounded living pair from ordinary distance culling while its map is loaded. Map unload then saves its exact phase and finite resources once. The inactive era stays paused. Native stopped/slowed world time controls ordinary travel and care; local NPC simulation must not become client authority in online games.

Mission control, custody, combat, illness, direct possession and active physical checkout take precedence. A core member remains its canonical person and keeps only its already supported protections. The routine must not grant player cheats to ordinary owners.

If the car is stolen, occupied by someone else, destroyed, inaccessible or out of usable fuel, the owner waits or continues by a valid walking route. It does not teleport a car back, force out the player, create a replacement, erase crime evidence, repair damage, refill a wallet or clear wanted status. Parking-slot reservation and ownership are separate; a reservation must be released once and cannot overwrite another real vehicle.

## Native acceptance before broader coverage

- Drive a complete actual owner-to-car, road, parking, shop-counter, payment, consumption, exit and reclaim cycle.
- Save/load on foot, aboard, parked, at the unpaid counter, after payment and during the return. Verify one body, one car, exact finite pockets/condition, and no second payment.
- Compete for the last stocked item; check closed doors, absent cashier and changed price without a fabricated sale.
- Check stopped time, quarter-speed progress and inactive-era pause without duplicate scheduling.
- Steal, occupy, damage and destroy the exact car; kill or arrest an unprotected owner; preserve the resulting interruption and possessions without replacement or resurrection.
- Reject same-name people, reused runtime IDs, mismatched body/needs IDs and copied ownership receipts.
- Exercise native distance culling and map reload rather than only asserting a saved phase flag.
- Preserve existing traffic, possession, core estate, checkout, manual-shift, real-vehicle and era-pause suites.

After that bounded route passes, extend authored destinations and pair coverage through the same ownership and transaction adapters. Broader coverage remains separate from proof of this first complete itinerary.
