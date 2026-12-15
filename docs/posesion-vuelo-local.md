# Flying with an NPC body

An ordinary possessed adult can board an actual free, unlocked, stationary native aircraft on the ground. The same canonical person becomes its sole physical pilot and passenger. This does not grant the source player's keys, vehicle conversions, damage protection, fuel cheat or inventory. Core members remain autonomous and use their existing passive hosting rules.

D begins the existing powered takeoff; arrows alone continue ground driving. D and A change altitude during flight. Ground and air use their respective movement preferences. F requests the configured safe descent, ballistic free fall or purchased hyperdrive. Runway, surface, engine, breakdown and native fuel checks still apply. Enter cannot launch an air journey. W reports this body's health, actual altitude and kerosene. Motorcycle and bicycle behavior is retained.

The M menu lets a body on foot beside an open native heliport or airport buy one portable hyperdrive at the existing price of 250,000 euros. It uses that body's finite cash and equipment. A stationary grounded aircraft can refuel there through the same menu, using the native kerosene price and the body's money. A stale menu cannot purchase for another body or after leaving. The source player's hyperdrive never enables the body's landing. Owned equipment transfers once through the existing ordinary-body release/death inventory settlement.

## Physical continuation and custody

Release or death in flight does not place an aircraft on the ground or stop its velocity. Its actual pilot, vehicle, altitude, phase, resources and identity remain under one neutral controller in the existing world vehicle pass. Native descent, engine loss, fuel use, gravity and impact remain responsible for the outcome. Powered native flight holds altitude while horizontal speed coasts; there is no newly invented airspeed stall. With native fuel consumption disabled, powered neutral flight can remain aloft indefinitely.

The source spirit returns to its original body/map anchor after piloting an aircraft. A boat trip to another locality followed by local flight does not turn into an aircraft journey: the source view returns while the real aircraft and pilot remain saved in the other locality. Remote simulation follows the existing unloaded-map rules and resumes on reentry; this implementation does not secretly advance a second map.

A return preflight checks every local vehicle, tagged actor and object using the same custody requirements as native body travel. If a new local service holds unsupported opaque state, release waits before clearing any body, inventory or world list. An announcement explains the wait once. A dead pilot accepts no commands, but its existing aircraft physics continues neutrally. Retrying after that service clears is idempotent. Same-map release does not need a view transition.

The continuation ledger belongs to the world, not to a chosen protagonist. Its immutable body, needs, vehicle and nonce proof is checked on load. Closed/replayed receipts, duplicate rows, another body, nonfinite altitude and conflicting occupancy cannot recreate a pilot or reopen a controller. One canonical vehicle row owns the pilot snapshot. Real landing closes the continuation once; death loot and belongings settlement are not repeated.

NPC landing does not settle the source player's commercial flight, hijack, radar, school challenge or reward. Physical impact uses the actual NPC author rather than attributing it to the spirit. Native player calls without an actor keep their existing behavior.

## Implementation boundaries and acceptance

For a direct trip, stop on the ground at an open airfield with the engine running. Press M and choose **Fly to another town with this body**. Pick a landing field in the current era. The menu announces the journey time and fuel needed. Aircraft requiring a runway can only use airports. Direct trips advance the clock by the distance at cruising speed with a minimum of three game minutes. The aircraft uses its own fuel under the normal flight fuel setting.

The same pilot and aircraft arrive together on the ground. Leaving the pilot returns the spirit to its original anchor. Direct trips skip the interactive cruise screen. Commercial contracts, rental and driving the train remain outside the body's controls. Train tickets are available on foot through M. Native checks for these trips and the grocery menu are in `pruebas/test_posesion_trayectos.py`.

Native acceptance is in pruebas/test_posesion_vuelo.py (48 parameterized cases), together with existing player flight, hyperdrive, water travel, body controls, motorcycling and cycling suites. Deliberate fault controls run with:

```
python herramientas/comprobar_regresion_posesion_vuelo.py
```

The controls remove real takeoff, continuation, finite kerosene, body-owned hyperdrive or remote custody preflight. Each must produce a native assertion failure in a fresh process. Source and tests were prepared remotely; they are not a claim of native or live-game acceptance before CI completes.
