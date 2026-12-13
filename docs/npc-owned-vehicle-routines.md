# Native owners, parked cars and grocery trips

This bounded foundation adds one authored regular customer for Paco's grocery in the local realistic-life world. The pedestrian and the car are created together through the native population pass, only when the player comes near the shop. No existing anonymous car is retrospectively assigned an invented owner. Authors can edit or disable the route in `rutinas_vehiculos.json`; at most four valid definitions are active.

The owner walks to the actual parked car, boards as its real driver, follows the existing road lanes, traffic lights, acceleration and braking, parks in a free native space, walks into the actual shop, pays through the existing needs/checkout transaction, finishes the meal, returns to the same car and drives home. Cash, hunger, fuel, damage and pockets remain finite. An unaffordable or unavailable meal does not produce a payment or benefit. The next trip waits for a real need and the authored minimum interval; it does not refill cash or food on a schedule.

The default starting cash is 60 euros and starting hunger is 70. The home space is at least 130 metres from the shop; the presence radius is 220 metres. The minimum wait after returning is 60 world minutes. These are authored initial NPC conditions, not repeat rewards.

## Time and physical interiors

The ordinary `tiempo` event advances the itinerary with world time. A stopped clock freezes it; quarter speed supplies a quarter of the same physical step. While the player is inside a physical shop, a narrow post-context hook advances only these registered exterior cars after the real exterior world has been restored. The same native lane driver is used. It does not call global traffic cleanup, run source-player commands or collide with the source player's doorway position. Existing interior approach, queue and checkout logic handles the arriving owner.

## One custody record

`EstadoComunidad.rutinas_vehiculos` is shared world state. Each pair has a random ownership receipt, initial/current body IDs, the native needs ID and the native vehicle realism ID. The record contains one native person snapshot and one native vehicle snapshot; generic NN/RV map serializers omit precisely those records while this subsystem owns them. No second wallet, weapon inventory, health pool or vehicle fuel table is introduced.

On load, the adapter first adopts an already present exact body/needs pair or exact vehicle ID. Ambiguous IDs, wrong receipts, mismatched bodies and dead bodies are refused. An unexpectedly missing cached actor is marked absent, not recreated. A destroyed car remains a tombstone. Parking reservations never delete a different car already in the space.

A locally possessed pedestrian keeps this same snapshot and stops autonomous movement and purchasing. Once the existing possession system actually owns the driver or a remote controlled view, its existing RV/NN save owns the physical actor. The routine retains an exact external ownership reference, without copying that payload. Returning to ordinary civilian custody adopts the same actor and car. A former gang member who retains the native ally role stays under the ally controller and NN serializer; retirement does not silently turn that person into a grocery civilian. The routine retains only the verified vehicle title reference until a genuine native role change makes the owner a civilian again. Other maps remain paused; no virtual journey, income or checkout is simulated there.

The core lifecycle adapter accepts this specific owned table only through the initial-body/needs/vehicle receipt. Authorized reincarnation updates the current body binding, including an external custody reference after checking the exact latest core transition receipt, needs ID and real actor or native saved row. That update never copies the external controller's body payload. Historical IDs are used for estate ownership, never for current powers. The original car remains the same belonging.

## Theft and damage

An ordinary owner's car remains stealable. Taking an occupied routine car disembarks its actual owner rather than inventing another driver. A stolen, occupied, disabled or fuel-empty car interrupts the route; the owner can continue the existing need journey on foot. No replacement car is spawned. Disabling or removing an editable definition stops its owned driving controller and returns the same person to ordinary need handling without replacing either body or car. Native stun, sleep, KO, restraint and hostage guards pause routine actions too; a stopped incapacitated driver keeps their seat and the native physics brakes any existing motion.

A core member's parked car is protected against player theft, lockpicking, robbery, conversion, deliberate explosions, player/core damage and entry by an ordinarily possessed thief. This is exact ownership protection, separate from the existing occupant-based vehicle protection. Enemy or environmental damage to an unoccupied car remains native. Only explicit known authors count as friendly damage; `responsable=False` is not treated as proof that the player caused it. This batch introduces no vehicle gift transaction.

## Scope and verification

This first route uses ordinary four-wheel road vehicles and the existing grocery catalogue. It does not assign owners to every traffic car, add intercity NPC travel or simulate unloaded maps. Existing network authority is unchanged: the route is local-only.

The authored native suite is `pruebas/test_rutinas_vehiculos.py`: complete physical loop, active shop interior, zero/quarter speed, finite resources, single save/load custody, malformed identities, ordinary and controlled theft, core protection, actual death, disabled saved routes, incapacitated walking/driving, external core reincarnation and remote possession return/release. Negative controls deliberately remove the exterior step, receipt validation, ownership guard and external core transition adapter. These checks require the shared hooks in `docs/research/npc-vehicle-routine-hooks.patch` and the reviewed VA ownership preflight. Execution is reported by the integrated CI gate, not by source review.

Focused existing suites: `test_necesidades_npc`, `test_interiores_fisicos`, `test_caja_clientes`, `test_posesion_controles`, `test_posesion_vehiculos`, `test_posesion_agua`, `test_nucleo_espiritu`, `test_reloj_subsistemas`, `test_reloj_epocas`, `test_trucos_tiempo`.
