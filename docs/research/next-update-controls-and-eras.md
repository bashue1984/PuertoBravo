# Next-update research: movement controls and cross-era premises

Status: source research and implementation plan only. No runtime implementation, build or new gameplay test was performed for this document.

Researched baseline: community 1.8.6.1, commit `dfc96be1af243c027a5826c672efd805b697b297`, whose tree is the released tested source tree `7f0a05118e496c8ffebf37a84133f699a1385003`. Research date: 13 December 2026. Source links below are pinned to that baseline; recheck changes before implementation.

The current agreed requirements are in [the building/free-roam proposal](../future-building-free-roam.md) and [the physical cross-era proposal](../future-cross-era-buildings.md). This research does not reopen or modify the published release.

## Corrected movement contract

There are four independently saved directional preferences: Walking, Driving, Swimming and Flying. Walking includes running. The actual movement state selects the preference: a grounded aircraft uses Driving, a vehicle actually operating on water uses Swimming, and an airborne vehicle or active personal flight uses Flying. Merely possessing flight capability or arming takeoff does not select Flying.

Turning retains its native steering, acceleration, coasting, braking and reversing. Cardinal controls use world directions: Up north, Down south, Right east, Left west.

For cardinal driving, swimming and flying:

- Input along the current direction accelerates normally.
- A newly pressed perpendicular direction immediately redirects travel while preserving the existing scalar speed. Holding North and then pressing East means eastward travel immediately, without slowing merely to change direction. It does not mean northeast travel or independent north/east velocity components.
- Releasing the active direction alone retains heading and permits normal coasting/deceleration. Pressing East afterward redirects east and accelerates from the speed remaining.
- An opposite input brakes to zero before reversing. It must not instantly flip full-speed travel.
- A genuine fresh press processes the permitted input immediately; held input follows the normal movement rate. Neither creates free top speed, duplicate simulation time or a braking bypass.

The saved proposal's implementation default is that the newest genuine direction press wins. Releasing it does not allow an older still-held direction to reclaim control until that direction is freshly pressed again. This is an explicit implementation default, not a separate user request. Same-frame simultaneous inputs must have a documented deterministic rule. Controller axis changes need an equivalent deterministic adapter. Tuning rates for new swimmer/personal-flight acceleration are also implementation defaults to calibrate and verify; no specific numbers have been requested.

Walking keeps its existing appropriate discrete-step behavior rather than acquiring vehicle inertia. Spirit groundlike travel must be audited explicitly; being a spirit alone is not evidence of airborne state.

## Confirmed source behavior and gaps

| Area | Released behavior | Work required |
| --- | --- | --- |
| Settings | [config.py lines 31-33](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/config.py#L31) defines only `movimiento` and `movimiento_vehiculo`; allowed values are at lines 599-601. [menus_opciones.py line 452](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/menus_opciones.py#L452) and line 478 expose those two. | Four preferences with migration, save validation and translated help. Preserve the existing walking and vehicle choices. |
| Vehicle cardinal input | [conduccion_cardinal.aplicar lines 32-50](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/conduccion_cardinal.py#L32) combines held arrows into a normalized heading, sets `v.vel = abs(v.vel)`, and maps any direction to Up/accelerator. North plus East becomes northeast. Opposite input does not brake first. | Ordered direction intent, immediate perpendicular redirection preserving scalar speed, and opposite braking. Replace conflicting diagonal expectations deliberately. |
| Vehicle physics | [Conduccion.conducir line 1071](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/conduccion.py#L1071) owns fuel, acceleration, braking, reverse, coast, tuning and speed limits. Acceleration/braking are at lines 1111-1117, coast at 1126-1127. `_conducir_libre` at line 1255 owns displacement and terrain/collision behavior. | Reuse the native mechanics and their ownership checks. Do not duplicate them or call the complete frame twice for a fresh tap. |
| Swimming | [agua_libre.nadar line 441](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/agua_libre.py#L441) always uses normalized cardinal arrow vectors and immediately moves at a fixed speed. It ignores both preferences. | Swimming preference and turn semantics. Scalar acceleration, coast and brake are new mechanics for swimmers, requiring bounded data-defined rates. |
| Personal flight | [movilidad_personal._mover line 284](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/movilidad_personal.py#L284) uses the walking preference and fixed speed. `tecla` at line 436 gives a manual movement increment under `pasos_manuales_libres`; `paso` at line 360 consumes that credit afterward. | Flying preference, scalar acceleration/coast and corrected direction arbitration. Retain equipment, fuel, incapacity, landing and stale-body protections. |
| Walking | [Partida.paso_manual line 1719](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/partida.py#L1719) subdivides immediate steps for collision checks and records movement credit. It excludes swimming and vehicles. `caminar` at line 1774 already supports cardinal and turn styles. | Preserve walking behavior and extend common input accounting to other modes without accidentally applying walking displacement to vehicles. |
| Spirit movement | [EspirituAcciones.tecla line 80](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/espiritu_acciones.py#L80) and `_mover` at line 126 use the walking setting and fixed-speed normalized movement. Manual handling checks `repeat`, not the stronger fresh-edge field. | Audit alongside new shared input policy. Preserve observer-only permissions, travel semantics and body handoffs. |

## Reuse the existing input and time infrastructure

[App.evento_tecla lines 346-378](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/app.py#L346) already assigns `nueva_pulsacion` after key remapping, based on both repeat metadata and the held-key set. This is the authoritative keyboard edge. OS repeat must not become a fresh manual movement.

`App.abrir/cerrar` at lines 245-267 clear held keys around menu changes; `App.bucle` at lines 480-487 releases remapped keys and clears them on focus loss. New ordering, active-direction and movement-credit state must clear with the same contexts. Never allow a stored press to resume on a different body or vehicle.

[Controller handling in mando.py lines 782-872](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/mando.py#L782) often writes held keys directly to `app.teclas`, bypassing `evento_tecla`. A keyboard-only last-key implementation therefore cannot satisfy controller parity. Add a consistent ordered-intent adapter for controller direction changes and releases; preserve analog/dead-zone behavior and native menu repeats.

[Partida.actualizar lines 2003-2055](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/partida.py#L2003) already separates player time from world time. Lines 2079-2095 pass player time to personal flight, vehicles, swimming and walking. Reuse it. At stopped world time the player's permitted controls and equipment costs retain existing semantics; NPC time must not be advanced by manual player input.

## Select modes using actual state

[Vuelo.volando line 247](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/vuelo.py#L247) means the model has flight capability, including while parked. It cannot alone select Flying.

`Vuelo.en_el_aire` at line 270 uses altitude greater than two metres. The new selector needs a deliberate rule for the low-altitude takeoff and landing interval, instead of silently treating that threshold as a universal definition.

[Vuelo.vuelo_controles line 322](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/vuelo.py#L322) already lets arrows drive grounded aircraft and uses D for takeoff. It also retains legacy saved runway phases. Preserve both.

[agua_libre.en_agua lines 91-97](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/agua_libre.py#L91) considers map type, actual surface, altitude, takeoff phase and native/adapted water capability. Reuse the real state rather than classifying every boat as currently Swimming.

Audit grounded aircraft, vehicles made flyable by cheats, water takeoff, diving, swimmers, jetpacks, freefall and controlled landing. Direction preferences do not override native landing/freefall control restrictions.

## Movement implementation sequence

1. Add a small shared policy module for actual mode, selected preference, genuine direction edges and requested heading/throttle/brake intent. Keep physical displacement, collisions and survival costs in their native systems.
2. Migrate settings and expose four independently saved options. Preserve existing walking and driving preferences. Choose and document backward-compatible defaults for missing swimming/flying keys, instead of treating absence as a reset of every setting.
3. Implement ground-vehicle cardinal arbitration first. Preserve scalar speed for perpendicular changes and use native braking/reverse constraints for opposite changes.
4. Extend to water/air vehicles and verify actual-mode transitions, autopilot/chauffeur ownership and grounded-aircraft controls.
5. Add explicit swimmer and personal-flight acceleration/coast state, bounded by their current maximum speeds and appropriate equipment modifiers. Add schema/editor data for tunable rates. Calibrate feel with real handlers; do not present fixed-speed source behavior as existing inertia.
6. Extend fresh-press movement accounting. One genuine edge may perform one permitted immediate update, with credit preventing its repetition in the next held frame. Do not duplicate fuel expenditure, survival ticks, sound cadence, distance or skill awards.
7. Integrate keyboard remapping, controllers, spirit travel and focus/body/vehicle/menu transitions. Update F1, manual and English translations.

This sequence is independent of the larger interior population work.

## Movement acceptance and existing tests

Use real event and native movement handlers. Source assertions or isolated direction-helper results alone do not prove gameplay behavior.

- Extend [test_conduccion_cardinal.py](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/pruebas/test_conduccion_cardinal.py): it already covers ground/water/air, fuel, collision, autopilot, chauffeur, settings and F1. Its `test_diagonal_no_duplica_velocidad_y_espacio_frena` at line 67 explicitly expects 45 degrees for North+East. Replace that expectation because the specification changed; retain the speed-limit and braking protections.
- Extend [test_pasos_manuales.py](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/pruebas/test_pasos_manuales.py) for genuine edges, repeat, remapping, collision and interrupted context.
- Extend [test_movilidad_personal.py](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/pruebas/test_movilidad_personal.py), `test_agua_libre.py`, `test_movilidad_transiciones.py` and `test_vuelo_libre.py` for the real flight/water paths.

Required cases:

| Case | Evidence required |
| --- | --- |
| Cardinal direction | Every cardinal direction works for each applicable mode. |
| Perpendicular switch | Each perpendicular pair at rest, partial speed and full speed: heading immediately changes to the latest direction, existing scalar speed is preserved, no diagonal speed gain. |
| Release/coast | Release the active direction; heading remains and speed decays appropriately. An older held direction does not reclaim control without a fresh press. |
| Opposite/reverse | Brake to zero before reversal; no full-speed instantaneous flip or rapid-tap bypass. |
| Repeats and timing | Genuine taps act immediately, OS repeats do not; held rates remain stable across frame rates. No duplicated movement or costs. |
| Ownership | Chauffeur, autopilot takeover/resume, stale player/body/vehicle, remapping and controller intents obey the same ownership rules. |
| Permissions | Engine off, empty fuel, incapacity, collision, terrain, observer spirit restrictions and allowed landing/freefall controls remain effective. |
| Transitions | Ground/water/air changes select the correct preference without rewriting another preference or leaking held input. |
| World time | Normal, slow and stopped world preserve player movement and costs while world/NPC time retains its own progression. |
| Persistence/help | Four independent options save/load correctly, old configs migrate, F1 and English manual match the implemented behavior. |

Prove tests can detect broken direction ordering, skipped braking and duplicated manual credit with controlled temporary faults, then restore the implementation. Start architecture checks before focused gameplay tests when code work begins.

## Remote-era labels are separate from physical counterparts

The current [physical counterpart proposal](../future-cross-era-buildings.md) correctly states that shared ownership and remote menus already exist, while buildings remain on their original era maps.

[patrimonio_epocas.menu_mapas line 317](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/patrimonio_epocas.py#L317) and `menu_edificios` at line 329 currently show native names without explicit era labels. Add **Present day** while browsing present-only remote property from 1929, and **1929 / Past era** in the opposite direction. Detail titles/help should say remote management when the place is not physically accessible.

[epocas.epoca_mapa line 86](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/epocas.py#L86), `de_lugar` at line 101 and `nombre` at line 141 already derive the era from map metadata. Use that source, not names, calendar guesses or the current body's identity.

This is a bounded early batch. It does not change titles, payouts, travel permission, position or service access.

## Existing cross-era foundations

- [patrimonio_epocas.py](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/patrimonio_epocas.py): `cartera:45`, `ficha:73`, `sincronizar:94`, `aplicar:112` share title/upgrades keyed by an existing place ID. `comprar:172` charges once and retains the former owner. `preparar:243` captures genuine-trip income; `completado:263` validates arrival and consumes its receipt before paying.
- The remote menu at line 338 validates player, body, world and menu ownership before actions and keeps management open after a completed action.
- [reloj_epocas.py](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/reloj_epocas.py) owns era clocks and elapsed-time policy. [propiedades_pausa.py](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/propiedades_pausa.py) owns explicit property exceptions.
- [Historica.preparar_mapa line 41](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/historica.py#L41) emits validated departure. `cambiar_epoca:70` activates the era body and commits arrival.
- [propietarios_contratados.contratar line 23](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/propietarios_contratados.py#L23) preserves the actual former-owner identity and employment. `abonar:69` uses salary receipts. Counterpart creation must not buy or contract the business again.

## Physical counterparts: architecture before generation

Useful dynamic-place precedents exist:

- [constructor.colocar lines 864-923](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/constructor.py#L864) reconciles stable place IDs, caches positions, updates `m.lugares`, `m.lugares_todos` and `p.lugares`, and invalidates place sounds.
- [mudanza._situar lines 331-353](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/mudanza.py#L331) searches nearby façades/free points.
- `Mundo._separar:1316`, `_hueco:1181`, and `Lugar._situar:1142` in [mundo.py](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/mundo.py) address entrance placement.
- [Partida.reconstruir_lugares line 482](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/partida.py#L482) refreshes global place lookup and sound/radar caches.

Those are reusable patterns, not a completed physical-building system. The placement helper has heuristic fallbacks and does not prove every street, courtyard, entrance and travel route remains clear. Constructor is already 2,040 lines at this baseline; do not grow it beyond its established architecture allowance. Add a focused subsystem and shared helper only where appropriate.

Implement a stable enterprise/property identity distinct from each era's physical premises ID. Existing ledgers assume one place ID: naïvely adding another owned ID would risk duplicate revenue, wages, titles or stock. Record one origin/counterpart relationship per lineage/acquisition and reconcile it on the first valid journey after acquisition. There is no extra second-visit requirement.

Before generation, define how upgrades, restoration, sale, destruction, stock, staffing and body changes affect paired premises. Reuse the genuine-arrival receipt and property clock policy; do not introduce another historical-payout calculation. Staff and former owners retain canonical identities and era ownership rather than becoming two simultaneously ticking copies.

Use data-defined location reservations and service/layout adapters for a bounded first set. A counterpart needs a physically reachable entrance, usable interior, actual service and customer/staff behavior. If placement fails, preserve the acquisition and a clear pending state; do not overwrite another place or pretend a menu entry is a physical building.

## Physical counterpart sequence and acceptance

1. Specify enterprise/premises IDs, accounting ownership and paired-state lifecycle.
2. Reconcile saved state and genuine-arrival events idempotently.
3. Provide safe reserved placement and cache/navigation integration.
4. Integrate with the canonical NPC/interior work from the main plan.
5. Deliver one historical-to-present and one present-to-historical business, each with real entry and services.
6. Expand business types only after those complete routes pass.

Era labels can precede this work. Full physical counterparts depend on canonical interiors and location/ownership infrastructure; they should not block movement controls.

Keep [test_patrimonio_epocas.py](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/pruebas/test_patrimonio_epocas.py) invariants: genuine repeated-trip payouts, saved sales, empty properties, finite transactions, stale-menu rejection, former-owner identity and wages. Add acquisition in both eras, first valid journey, physical navigation/entry/services, repeated trips and loads without extra copies, restoration/upgrades/sale/destruction, blocked placement, old-save migration, body changes and no duplicate inventory, money, staff or inactive-era ticking.

## Resume checklist

- Re-read the current branch's movement proposal and compare its source base with the pinned baseline before editing.
- Implement remote-era labels as a small isolated batch.
- Implement the shared mode/input policy and ground-vehicle contract before water/personal-flight tuning.
- Preserve native permissions and player-time/world-time separation throughout.
- Finalize paired property accounting with the NPC/interior research before generating physical counterpart places.
- Run focused native tests with fault controls for each implementation batch; reserve the full release matrix for an integrated candidate.
- Do not describe these researched features as installed or released until their implementation and appropriate validation are complete.
