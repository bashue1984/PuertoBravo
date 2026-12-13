# Ordinary possessed drivers

F boards a nearby unlocked, unoccupied ground car. The actual host becomes its driver and passenger; the spirit keeps its own identity, position and account. Arrows use the vehicle movement preference, Space brakes, Control uses the host's finite weapon/ammunition, E toggles the engine and F exits at rest. M contains the same engine and exit actions.

Shared native pedal, free-driving and collision code applies the car's actual condition, upgrades, fuel, brakes and inertia. Driver damage and offences belong to the NPC; the source player's driving skill and personal cheats are not borrowed. Stopped world time stops the driver's physical controls. Native fire, explosions and other traffic remain active on their normal world clock. The manually controlled car has only one controller.

The real vehicle row owns the one native NPC snapshot while aboard; the ordinary NPC save path excludes passengers. Vehicle/body/needs identities and a unique trip receipt bind restoration. An existing canonical actor is reused without restoring stale possessions over it. Closed trip receipts and known dead/duplicate bodies refuse stale reboarding. On exit or release, the same NPC returns outdoors and is saved through the normal NPC path. The car remains parked with its own fuel, condition and completed-trip receipts.

The first vehicle adapter supports ordinary ground cars without another controller. Locked/occupied cars, special job/network vehicles, aircraft, boats, rail vehicles and motorcycles remain pending. It does not grant source vehicle ownership, mission credit, upgrades, infinite fuel or autonomous travel. The upcoming ordinary NPC journey subsystem will use the same canonical driver/vehicle state through a separate verified routine controller.

Integration requires the small `control_actor.seleccionar` exclusion for `q.veh`; the core-combat agent includes it in its current blob. This source checkpoint has native input, finite resources, damage/justice authorship, one-controller, fresh-save/load, receipt/death replay and release/explosion tests plus deliberate fault controls. No execution is claimed until root CI completes.
