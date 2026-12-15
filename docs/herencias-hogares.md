# Family homes and voluntary bequests

Ownership is separate from residence. The mother and father jointly own `casa_padres`; the caregiver owns `casa_tutora_familia`. The editable `infancia_familia.propiedades_iniciales` list declares actual homes, once per relative. A hospital, care home, rented address or temporary residence never establishes a title.

The world-owned `herencias_hogares` ledger records each owner's family/social identity and canonical body. A confirmed ordinary death resolves that owner's share once. The player receives the complete native title after every owner has died or explicitly given their share. A surviving co-owner keeps their rights and residence; there are no fractional rent calculations or new payouts.

This covers family records with real property and married spouses whose native `mudanza.vivienda_de(persona)["propia"]` flag establishes ownership. Merely offering a home does not. Separation while still married retains entitlement; a divorced former spouse without another family relationship does not. Registered parents of family members remain family. The exact spouse record is available even if death precedes the subsystem's first update.

Native on-map and off-map deaths both notify the ledger. Disappearance, a stale body, a pending transition and a mere dead label cannot award a title. The receipt is recorded before announcement, so reload, adulthood, repeated notification or selling an inherited home cannot award it again. Existing furniture, storage, garage and tenancy records remain intact. A deceased spouse's dynamic home keeps its exact door and normal owned-home menu even after the current relationship has been cleared.

Core members retain their property through physical death, spirit form and subsequent bodies. An adult member may voluntarily offer their own share through the existing gift menu. Acceptance binds the exact body, generation, title, ownership share and offer receipt. Declining, saving, changing bodies or leaving cancels it. Other co-owners lose nothing. A family-home visit exposes the same consent menu only for the canonical resident at that actual home while the player is present on foot; it does not expose arbitrary hidden actors.

Cross-era purchases, stale menus and restored historical portfolios cannot bypass these retained titles. The **Inherit family homes** option starts enabled. Disabling it pauses automatic settlement without deleting ownership; re-enabling it checks pending confirmed deaths. Voluntary gifts remain separate.

## Validation

`pruebas/test_herencias_hogares.py` covers native death, household visits, consent, sale, fresh load, editor references and temporal ownership. `python herramientas/comprobar_regresion_herencias_hogares.py` runs three isolated deliberate faults for title transfer, core retention and purchase bypass. Native acceptance is pending the combined Windows gate; no local installation or physical-play evidence is claimed.
