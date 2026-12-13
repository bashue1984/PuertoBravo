# Movement controls by medium

This checkpoint adds four independently saved preferences under Options → Movement and driving: movement on foot, vehicle movement, swimming and water travel movement, and flying movement. F1 explains each choice.

The actual state selects the preference. A grounded aircraft uses vehicle movement until it leaves the ground; D requests takeoff. A vehicle operating on water uses swimming, and an airborne vehicle or active personal flight uses flying. Spirit travel without a vehicle or jetpack remains walking, including over water. Owning flight equipment alone changes no controls.

In compass mode, Up is north, Down south, Left west and Right east. While driving, swimming or flying, the latest genuine arrow press wins. Holding North and pressing East redirects east immediately without losing scalar speed. There is no diagonal velocity component. Release the active arrow to coast on the same heading; an older still-held arrow does not take over. Release and press it again to select it. Opposite input brakes before reversing.

Turning mode keeps native relative steering and vehicle physics. Walking/running keep their existing discrete steps, diagonal walking and absence of vehicle inertia. Vehicle speed limits, tuning, fuel, engine checks, collisions, takeoff/landing restrictions, chauffeur ownership and GPS autopilot remain native.

The manual movement cheat processes a 0.05-second permitted movement pulse on a genuine key press for driving, swimming and personal flight. Held input pays back this advance before continuing at the normal rate; keyboard auto-repeat adds no pulse. The world clock is not advanced. Walking retains its existing step-length pulse.

The controller's left stick selects one cardinal direction for compass driving, swimming and flying. The dominant axis wins; an exact axis tie selects vertical. A changed sector is a new press; a held sector is not. In this mode the forward-stick nitro gesture is replaced by northward movement; nitro remains available through its assigned action. Existing turning-mode stick behavior remains. Simultaneous synthetic held-key inputs without an event order use Up, Down, Left, Right priority, with the last present key winning; real keyboard/button events retain their actual arrival order.

## Migration and tuning

Existing walking and vehicle preferences are retained. Swimming defaults to compass, matching its previous absolute-direction controls. A newly migrated flying preference inherits the previous walking preference, preserving personal flight's former selection; airborne vehicles now use that shared flying preference, which can be changed independently. A new configuration defaults to compass walking/swimming/flying and turning vehicles.

Swimmers and personal flyers previously used fixed speed. Their new compass acceleration, braking and coasting are data defaults in `data/datos/movimiento.json`, editable as Movement rates in the mod editor. Surface swimming retains its 1.7 m/s cap; underwater swimming, propulsors, personal-flight needs modifiers and freefall lateral caps keep their native limits.

| Medium | Acceleration | Opposite-input braking | Coasting deceleration |
| --- | ---: | ---: | ---: |
| Swimming | 1.7 m/s² | 3.4 m/s² | 0.85 m/s² |
| Personal flight | 6 m/s² | 12 m/s² | 3 m/s² |

These defaults reach the normal surface-swimming cap in one second and the unmodified 12 m/s personal-flight cap in two seconds. The integrator accounts for time spent reaching zero or the cap within a frame. Rates are bounded to 0.001–1000 m/s² and manual pulses to 0.001–0.1 seconds. They are implementation defaults for calibration, not pre-existing physics. Vehicle rates remain its native model/tuning values.

Transient input and pulse credit belong to the controlled body, vehicle, map and input generation. Continuous input survives an actual-medium change and uses that medium's preference. Personal scalar velocity additionally follows the current medium and preference. Menu/focus changes clear held intent, including a controller stick or button left held across the menu. These fields do not become character stats or transfer to a replacement body.

## Verification

Native regression coverage is in `pruebas/test_movimiento_medios.py`, with the updated vehicle, manual-step and personal-flight suites. The fault-control helper deliberately breaks input ordering, braking, pulse accounting and medium selection in isolated test processes. Runtime validation is pending the integration Actions run; this document does not claim a built or installed release.
