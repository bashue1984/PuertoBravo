# Core NPC spirit integration

The new module is `juego.nucleo_espiritu` (`NS` below). It never creates a
Persona or swaps the player's account. Existing core protection guards take
priority. Keep their shared-immortality handling before age progression.

## ciclo_vida.py

Import `nucleo_espiritu as NS` beside the other lifecycle modules.

In `canonico`, after validating the dict and ID and before checking family:

```python
    propio = NS.canonico(p, c)
    if propio is not None:
        return propio
```

Every early body return from `cuerpo` must use the existing `canonico` function:
- dict input: return `canonico(p, q.get("cuerpo", q))`;
- labour branch: assign `datos["ciclo_vida"] = q.ciclo_vida = canonico(p, anterior)`, return it;
- social branch: assign `r["cuerpo"] = q.ciclo_vida = canonico(p, r["cuerpo"])`, return it.
Only current body IDs resolve this way. Historical IDs remain historical.

In `_registros`, bind each family/social record's `r["cuerpo"]` to its
canonical `c`. Before processing each saved map row:

```python
            if not NS.instantanea(p, r):
                continue
```

At the end of `_registros`, after normal actors and saved rows:

```python
    yield from NS.registros(p, vistos)
```

In `_edad_dia`, after advancing domain markers and checking dead bodies,
return for `NE.espiritual(p, c)`. Keep core shared-immortality handling.
Insert a branch between the player's spirit-age branch and ordinary lifespan:

```python
    elif NS.vejez(p, c):
        if NE.espiritual(p, c):
            return
    elif c["edad_dias"] >= _num(c.get("limite_dias"), 90 * ANIO):
        _terminal(c, "vejez")
```

This lets a core member reach the spirit threshold instead of the random
ordinary lifespan. Ordinary illness below that threshold still follows native
rules.

In `_agonia`, before any sound, damage, death or drop:

```python
    if not jugador and a.get("causa") == "vejez" and NS.vejez(p, c):
        return
```

In both `siguiente_plazo` and `paso`, skip a body with
`NE.espiritual(p, c)`, in addition to existing dead/immortality guards.
The instant-age target in `paso` becomes:

```python
            normal = (espiritu.edad_espiritu() * ANIO if jugador and espiritu.envejecimiento(p)
                      else _num(c.get("limite_dias"), 90 * ANIO))
            limite = max(NS.limite(p, c, normal), c["edad_rapida_inicial"])
```

After assigning instant age, before ordinary `_terminal`:

```python
            if despues >= 55 and not jugador and NS.vejez(p, c):
                continue
```

## necesidades_npc.py

Import `nucleo_espiritu as NS`. In `restaurar`, first inside the saved-row
loop, before death/health/body checks:

```python
        if not NS.instantanea(p, r):
            continue
```

No generic historical-ID lookup is added. A historical row requires the exact
latest transition receipt and the same native necesidades_id. Older, missing
or forged receipts do not create or revive actors.

## nucleo.py menu

Import `nucleo_espiritu`. In the selected-current-member block of `opciones`,
append `nucleo_espiritu.opciones(p, q, vigente)` alongside voluntary gifts.
These callbacks capture player/world/controller/current-body/phase context and
consume a genuine phase transition once. Core NPCs keep their actor, autonomy,
belongings, loyalty and blessings.

## Native physiology and AI

NE.espiritual already supplies the intrinsic invincibility/needs/status
protections. NPC movement and combat must keep running through their own
native controllers. Age/disease modifiers must consult that native spirit
state (never substitute the source player's profile). Reincarnation heals
against N.salud_referencia, clears physical incapacitation, and preserves
beneficial attributes and all owned items on the same actor.
