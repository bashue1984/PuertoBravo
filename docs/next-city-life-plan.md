# City life and heritage: implemented source for community 1.8.6.1

The current source implements the accepted city-life batches alongside published official 1.8.6. Component native gates cover their mechanics; combined release and installation status remain separate. [Current player guide](community-1.8.6.1.md).

- Parks and guided childhood activities retain independent annual completion. There is no shared exercise or prize allowance between different activities.
- Gyms, hotels and the leisure centre gain the appropriate pools and equipment; motels remain without pools. Healthy gym food and cafeterias reuse native finite commerce, payment, inventory and owner accounts.
- Walking sticks and manual/powered wheelchairs use actual movement, effort and saved battery charge. Senior transport and meals use real routes, funding, stock and per-person capacity.
- Health and welfare add fictional chronic/genetic conditions, public/private care, unemployment support and medical/religious/phone therapy.
- The connected Lyons/Wimpy complex, fish-and-chip and sweet shops retain distinct services. From age six, a separate accompanied-shopping adapter permits safe carried-food purchases using actual money and stock without free roam or adult actions.
- Heritage attractions and roadside recreations have real visit/service records. Service-area shifts and facilities use a single owner and sales till.
- NPC milk workers, electric floats, real bottle deposits and portable furniture condition/repair extend the previously released player routes and collector.

The original plan below is retained as a design record. In particular, its claims that playgrounds share exercise rewards, games share prize allowances, shopping is unavailable to children and mobility or delivery work is only proposed are superseded.

## Archived planning and version record

The text below records the earlier scope and its original evidence. Its future-tense statements and superseded rules are historical, not instructions for community 1.8.6.1. The current section above and the new guide take precedence.


**Development status:** Community 1.8.5.2 has been published. The focused park, civic-café, playground and youth-memory work is implemented on the isolated 1.8.5.3 development branch and is undergoing integration checks. The heritage venues, roadside stops, delivery and salvage batches below remain proposals. The player handles local download and installation; source features, automated checks and publication are not proof of an installed working game.

This plan follows the [community development order](development-roadmap.md) and preserves the [historic venues and neighbourhood/roadside proposal](future-historic-venues.md). Scouting used community source `5fb4889901bdfdbad165195efa2d88137f4ed5ec` and proposal `d267f0b8d7758cf4a452d18d18158d1e7a036923`.

## What the current 1.8.5.2 source already provides

The source includes guided childhood, voluntary residence participation from age 65, civic-centre conversation/chess/ludo, quiet park time and a daily free senior meal. Residence care uses actual staff, supplies, payments and elapsed time. These are existing source features, not promises of confirmed installation.

The city already contains Alameda park, two gyms, two sports clubs and Feria de la Noria. Reuse and deepen them rather than creating duplicate care systems or venues.

## Agreed sequence

1. **City life first.** Expand existing park, civic-centre and leisure experiences, with guided playground/youth outings and suitable food/drink choices. Keep children within their existing supervised permissions. Pools, mobility equipment, dial-a-ride and meals-on-wheels need separate mechanics; they are not supplied by residence care.
2. **Lyons/Wimpy and neighbourhood shops.** Start the heritage batch with a labelled Lyons recreation: distinct dining room, tea counter, food hall and Wimpy counter, then fish-and-chip and sweet-shop choices. A linked complex needs explicit navigation between its businesses; renaming one café is insufficient.
3. **Roadside stops.** Reuse the venue handling for Little Chef, provisionally Happy Eater, Welcome Break, Spanish ventas and service areas. Provide food, rest, fuel and services, with foot/vehicle access under current travel permissions and guided childhood visits.
4. **Delivery and salvage.** Add milk-float routes, doorstep orders and bottle returns, followed by rag-and-bone purchasing and reusable/repairable salvage. Paid jobs are for adults; NPC workers can be of any gender. Each transfer needs saved stock, ownership and payment records.

The first implementation batch should be the focused city-life expansion in step 1, after the current release. The heritage proposal remains intact for the following batches.

## Native reuse and boundaries

| Area | Existing files and hooks | Boundary |
|---|---|---|
| Leisure | `data/datos/ciudad.json`, `data/datos/ocio.json`; `juego/ocio.py::juegos_en/opciones/menu_partida` | Retain native rules, elapsed time and rewards. Pool swimming needs its own physical behavior. |
| Childhood | `data/datos/infancia.json`; `infancia_actividades.py::Reglas`, `menus_infancia.py` | Use guided activities and suspended-outing rules; do not unlock adult navigation, jobs or interactions. |
| Older people | `cuidados_mayores.py`, `menus_cuidados_mayores.py`, `data/datos/cuidados_mayores.json` | Reuse payment/benefit receipts and actual care staff/supplies. |
| Meals and groceries | `vida.json::cartas/productos/pasillos/tipos_tienda`; `menus_lugar.py::opciones_carta`, `compra.py::comprar_productos` | Meals affect actual needs; groceries use native carried lots, quantities, storage and expiry. |
| Jobs and ownership | `vida.json::mostradores/locales_propios`; `dependiente.py`, `locales.py`, `negocios_vida.py`, `honrado.py` | Reuse staffing, wages, prices and ownership of the recreated premises. |
| Roads and services | `menus_lugares.py::salida/_salida_a_pie/hotel`; `menus_lugar.py::_surtidor`; `sistemas.py::Local` | Inter-town roads currently advance time and change maps. A genuine intermediate stop needs a connected map/exit node. |
| Delivery | `trabajos.py` vehicle lending/GPS/J service; `domicilio.py`; native milk product | Existing pizza/ice-cream jobs do not account for milk cargo or returned bottles. |
| Salvage | `mochila.py::opciones_empenos`, `limpieza.py::limpieza_vaciar_bolsa`, `constructor.py` cargo/materials | Keep stolen-item status. Buyback, condition and household salvage need explicit records; vehicle scrapping is separate. |

Paths without a directory above are under `juego/`, except `vida.json`, which is under `data/datos/`.

Native grocery availability is seeded by date, not a decreasing item count. Owned counter stock is counted by section; ordinary NPC food purchases deliberately do not debit it. Before promising finite stock, use one saved transaction path for new player/NPC purchases, owner income, deliveries and returns. Do not create duplicate cash rewards by relabelling existing delivery jobs.

Data belongs in JSON with editor schemas. Existing relevant schemas are `editor/esquema.py` and `editor/esquema_locales.py`; new sections also require `juego/mundo.py` loading and translation/documentation coverage.

## Acceptance cases

- Keyboard access, spoken prices/effects, F1 help and no duplicate menu entries.
- Money, goods and stock change exactly once; insufficient money/capacity changes nothing.
- Closed/covered menus, departure, death or protagonist replacement invalidate old actions.
- NPC purchases use NPC money and needs, without changing the player's body.
- Save/load preserves partial activities/routes without duplicate rewards.
- Midnight, Groundhog Day and stopped time cannot multiply daily benefits or deliveries.
- Road journeys preserve vehicle identity, cargo and return connectivity; local foot access remains available.
- Children retain guided permissions; jobs and adult interactions remain unavailable.
- Existing bundled sounds suffice, music-off play remains complete, and local music is preserved.

Extend relevant native tests: `test_menus_locales.py`, `test_180_locales.py`, `test_necesidades_npc.py`, `test_transporte.py`, childhood integration and senior-care tests, plus architecture, schema round-trip and translation checks. No new gameplay tests were executed for this planning document.

Exact historical menus, prices and layouts remain research tasks if presented as authentic. Labelled recreations may use stated game prices initially. Keep historical-price research separate from modern vehicle-conversion values. “Happy Eater” remains a provisional interpretation, not a confirmed correction.

## First city-life batch: Alameda and the civic centre

**Unimplemented design; publication first.** This narrower batch follows the sequence above. The read-only design checked source `cc1d0bb8fe8fd69169ad3c953a46fcc5713bee02`; recheck hooks against the implementation base after release.

| Place and activity | Access and proposed behaviour |
|---|---|
| Alameda pond (`parque`): quiet park time | Adults 18+; free, 30 world minutes, existing +5 mood once per date. Preserve activity ID `parque_mayores`. |
| Civic centre (`centro_civico`): conversation | Adults 18+; free, 60 minutes, existing +8 mood once per date. Preserve `tertulia_mayores`. |
| Civic centre: refreshments | Attach the existing `cafeteria` card and a guarded food submenu. Reuse native purchases and NPC meals. |
| Guided Alameda outing | Keep existing `parque`: ages 1–17, 120 minutes, resistance +2. Name the park explicitly. |
| Guided playground at Alameda | Ages 3–11; free family outing, 60 minutes, resistance +2 through the existing `ejercicio` daily group. |
| Guided youth memory club at the civic centre | Ages 12–17; free supervised session, 60 minutes, marksmanship +2 and two tickets through `premio_juegos`. Reuse the existing colour-sequence challenge. |

Playground and park deliberately share the exercise allowance; youth club, arcade and other prize games deliberately share their current prize allowance. Wrong answers remain practice without consuming it. These are guided childhood sessions, not new unrestricted map access. Preserve suspended outings, guardian succession, pending advances and the adulthood transition. An optional existing-venue reference in childhood data lets the civic session honour native opening rules and reject a visit that cannot finish before closing; do not silently add waiting time.

The café card already contains coffee (€2), tea (€2), energy drink (€3), coffee with milk and toast (€4), croissant (€2), mixed sandwich (€4) and orange juice (€3). Keep its existing hunger, thirst, health, caffeine and market-price effects. Native player meals add no separate elapsed-time charge; NPC meals retain their native timing and wallet. The Alameda kiosk keeps its ice cream, ice lolly, ham sandwich and soft drink. Guided children retain family-care meals; this batch does not add child spending or adult café navigation.

### Eligibility, time and saved state

- Add public-activity eligibility separately from senior-care eligibility. Public park/conversation participation starts at 18 after the adult transition; residence and the free senior meal remain 65+. An optional activity `edad_min` defaults to 65 for existing data. Menu labels and F1 help must describe public access accurately.
- Reuse `j.cuidados_mayores.datos["actividades"]`, with the same stable IDs through old and new menu aliases. Park and conversation keep distinct receipts. Do not create a second daily journal or collide unrelated activity keys.
- Public rewards require completed native elapsed time and retain the existing latest-start/end-date receipt. Frozen time grants nothing; Groundhog Day or date rollback cannot reset benefits. Interrupted time is not refunded, but incomplete actions earn no completion benefit. Preserve childhood's existing explicit time-advancement contract.
- Validate the current player, body ID, place, local session, living/capable state and absence of a vehicle. Closed or covered callbacks do nothing. Recheck after elapsed time before effects or speech. New food callbacks also validate their own submenu and owner.
- Save/load retains receipts. Protagonist replacement cannot inherit another body's pending action. NPC food uses NPC money and needs; do not invent finite stock or new owner income. Existing sounds suffice, including with music disabled.

Existing chess/ludo access stays unchanged in this small batch; broadening native board-game sessions needs a separate callback/settlement review. Pools, mobility services and every heritage/delivery proposal remain later work.

### Two-agent ownership and verification

**Agent A: public activity runtime and menus.** Own `juego/cuidados_mayores.py`, `juego/menus_cuidados_mayores.py`, `juego/menus_lugar.py`, `data/datos/cuidados_mayores.json`, `editor/esquema_cuidados_mayores.py`, the English `cuidados_mayores.json` fragment, and senior/menu tests. Keep residence eligibility unchanged while adding the public path and guarding civic food callbacks.

**Agent B: guided outings and venue data.** Own `data/datos/ciudad.json`, `data/datos/infancia.json`, `juego/infancia.py`, `juego/menus_infancia.py`, `editor/esquema_infancia.py`, childhood English fragments and tests. Add the café binding, guided activities, venue checks and explicit youth-memory challenge dispatch. Leave `menus_lugar.py` to A. Coordinate final English-primary manuals, editor guides and language-parity updates after integration; no new state class, loader section or subsystem is needed.

Acceptance must exercise real menus and native time/purchases:

- Ages 17/18/64/65 separate public activities, childhood transition, residence and free senior meals; playground/youth-club boundaries also cover 2/3/11/12/17/18.
- Existing saved receipts, old aliases, independent activities, midnight, Groundhog Day and rollback never duplicate benefits.
- Frozen time, interrupted actions, departure, natural death and protagonist replacement grant no completion reward. Separate added mood from ordinary elapsed-time mood changes.
- Café payments/effects occur once; insufficient funds and stale callbacks change nothing. A real NPC travels to the café and changes only its own wallet/needs.
- Childhood opening hours, suspended outings, wrong-answer practice, shared limits, save/load, guardian death and interruption at adulthood preserve existing protections.
- Academy courses and fountain access survive refresh without duplicate entries. Keyboard/F1 coverage, editor round-trip and native strict English extraction/fusion pass.

Extend `pruebas/test_cuidados_mayores.py`, `test_menus_locales.py`, `test_necesidades_npc.py`, `test_infancia_estado.py` and `test_infancia_actividades.py`, plus focused integration tests where needed. This design records the intended acceptance cases. Consult the final validation evidence before treating a case as verified; local installation remains unverified.
