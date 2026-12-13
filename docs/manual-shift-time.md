# Manual shift timing

Implemented source behavior for the unreleased update; native CI and the final App hook are required before release.

The existing counter shift retains its stock, price, change, quality and wage rules. Customer patience now consumes effective world seconds rather than arrow presses. `dependiente.paciencia_segundos` defaults to 30 and is editable from 1 to 600 in the mod editor. The customer's native patience value remains its multiplier: eight units give four minutes at normal speed; four give two. At 25% speed the same patience lasts four times longer; at zero it does not advance. Thief clues use the same elapsed units. Existing customer arrivals and between-customer tasks remain event-driven; this change does not invent a second queue or NPC identity.

The App frame calls `turno_tiempo.actualizar_turno(app, dt)` once after the active screen updates. Only the explicitly owned shop floor, counter, shelf, stockroom and time-control screens run this clock. Other pause menus do not accrue a backlog. The clock uses `Partida._paso_lento` and native `_tiempo`; it never invokes outdoor controls. On an authoritative server it advances local customer patience without modifying the server clock.

Backspace opens the existing `trucos_tiempo.abrir` control, retaining its permission checks. The same shift and order remain below it. Work callbacks are tied to their current game, player, lifecycle body, map, era, screen generation and customer. Repeated or stale callbacks cannot submit another sale or close another shift.

Elapsed native game minutes count toward the shift's existing intended duration. Chosen listening, assistance and police-call time jumps count too. Final settlement advances only the remaining duration and caches its result before side effects can be replayed. A scoped settlement context prevents Clientela from making a second abstract sale at the same premises while those hours pass. Body replacement during the final time jump receives no stale wage award.

## Integration hook

At the top of `juego/app.py`:

```python
from . import turno_tiempo
```

Immediately after `cima.actualizar(dt)` in `App.paso`:

```python
turno_tiempo.actualizar_turno(self, dt)
```

`turno_tiempo.Contexto` also binds `posesion_estado.firma(p)`, so a later return to the same body cannot reactivate an abandoned shift. Integrate the possession helper from candidate `b495748169dc87b1eb2464a8cf4d180e8c72a842` with these files.

## Verification

Focused coverage: `test_turno_tiempo.py`, existing `test_180_locales.py`, `test_186_clientela.py`, `test_trucos_tiempo.py`, native clock/era subsystem tests, architecture and data schemas. The dedicated suite uses real App frames, native time controls, stock and wage handlers. It checks 0%, 5%, 25% and 100%, nested menu return, repeated shelf keys, permission denial, unrelated pauses, expiry, stale body/session callbacks, selected jumps, server authority, one settlement and one stock change.

Run each fault control in its own process after the ordinary checks pass:

```text
python herramientas/comprobar_tiempo_turnos.py --control reloj
python herramientas/comprobar_tiempo_turnos.py --control liquidacion
```

Each intentionally broken selected test must exit with pytest code 1; the helper then exits successfully. A passing broken test or a collection error fails the control.
