# Ordinary possessed drivers

F boards a nearby unlocked, unoccupied ground car. The actual host becomes its driver and passenger; the spirit keeps its own identity, position and account. Arrows use the vehicle movement preference, Space brakes, Control uses the host's finite weapon/ammunition, E toggles the engine and F exits at rest. M contains the same engine and exit actions.

Shared native pedal, free-driving and collision code applies the car's actual condition, upgrades, fuel, brakes and inertia. Driver damage and offences belong to the NPC; the source player's driving skill and personal cheats are not borrowed. Native engine wear reduces top speed, a full breakdown prevents acceleration, and chaff leaves manual steering available while it disrupts guidance. Manual ignition uses the same fuel, damage-chance and stationary-shutdown checks as native cars; automatic entry retains the native startup path. A keyless parked car requires its normal hotwire delay; that delay uses world time, survives saving, and is cancelled on exit. Stopped world time stops the driver's physical controls. Native fire, explosions and other traffic remain active on their normal world clock. The manually controlled car has only one controller.

The real vehicle row owns the one native NPC snapshot while aboard; the ordinary NPC save path excludes passengers. Vehicle/body/needs identities and a unique trip receipt bind restoration. An existing canonical actor is reused without restoring stale possessions over it. Restoration also requires the exact saved source/body/map/trip reference; another current occupant or a different live binding cannot be displaced. Rejected journey rows cannot fall back to the anonymous traffic or legacy resource loaders. Closed trip receipts and known dead/duplicate bodies refuse stale reboarding. On exit or release, the same NPC returns outdoors and is saved through the normal NPC path. The car remains parked with its own fuel, condition and completed-trip receipts.

The driver can also use motorcycles, bicycles, [boats](possession-water.md)
and [aircraft](posesion-vuelo-local.md). Rail travel uses a passenger ticket.
Locked and occupied vehicles and vehicles assigned to another service stay
unavailable. The spirit keeps its own money and possessions.

## Driving with a controller

Board a free vehicle with Y on Xbox or Triangle on PlayStation. The host now
uses your vehicle bindings. In compass mode, move the left stick towards a
direction. Pushing the opposite way brakes before reversing. In turn mode,
steer with the left stick, accelerate with RT or R2 and brake with LT or L2.
B or Circle applies the handbrake. Press Y or Triangle to leave at rest or
request a landing. In an aircraft, push the right stick right to take off or
climb and left to descend. At a pier use A or Cross to sail or dock.
After getting out in the water, B or Circle lets the swimmer dive or surface.

Tap View or Create to open the host menu. Hold it and press Menu or Options
to hear your current driving controls, including any reassigned buttons.
Hold View or Create and press B or Circle for vehicle status. On a keyboard
use C for position, K for heading, W for status and M for the host menu.
Centre the sticks and release held controls after switching bodies or seats.

## Paying for a stop

With fuel consumption enabled, locate the nearest station from the host
menu. Stop within 16 metres of an open pump and reopen that menu. Select
the amount and price to fill the tank or charge a compatible electric
vehicle. A smaller purchase of ten litres or ten kWh is available when
there is room for more. The driver must have the cash. The game checks
the station, price, driver and vehicle again before taking payment.
Aircraft still refuel at an airfield.

Target selection excludes the actual host vehicle. The regression suite has native input, finite resources, damage/justice authorship, one-controller, fresh-save/load, receipt/death replay and release/explosion tests plus deliberate fault controls. The integration report distinguishes source review from completed CI evidence.
