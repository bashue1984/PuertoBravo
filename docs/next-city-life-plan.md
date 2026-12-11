# Next city-life and heritage-content plan

**Planning only: every addition proposed below is unimplemented.** Finish verification and publication of the current release before implementing these batches. The player handles local download and installation; source features, automated checks and publication are not proof of an installed working game.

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
