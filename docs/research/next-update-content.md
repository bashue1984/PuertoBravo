# Next update: content, backlog and asset research

Research snapshot: 13 December 2026. Source baseline: `dfc96be1af243c027a5826c672efd805b697b297`, the current community 1.8.6.1 tree. This is a source and reference audit, not implementation, a runtime test, an exhaustive historical survey or a new release. No local game files, archive contents or new sound payloads were downloaded or modified for this research.

## Scope ledger

| Status | Scope and evidence |
| --- | --- |
| Recorded as implemented in the current source | Spirit/heir/hospital continuation, historical families, welfare and therapy, mobility aids, leisure and cafeterias, heritage venues, supervised shopping, milk floats and NPC rounds, deposits, furniture repair, service-area work, broadcasts, stress relief, enterprise, manual narration, era pause, food combat, robbery selection and quiet special grenades. See the [current backlog checklist](../backlog-status-1.8.6.1.md), [combined scope](../combined-build-scope.md) and [player guide](../community-1.8.6.1.md). Their release evidence is separate from this source audit. |
| Next community update | Populated interiors, connected ordinary NPC routines and vehicle reclamation, work-screen time controls, separate movement preferences, remote-era labels and physical cross-era property counterparts. See the dedicated research notes and [physical counterpart proposal](../future-cross-era-buildings.md). |
| Conditional later implementation | Religious communities, celebrations, diets, supernatural events and the optional Testament of Truth library. The saved trigger is completion of current-release acceptance plus another published original-author update. Research may proceed before implementation. |
| Unfinished optional assets | New realistic weapon recordings and corrected historical cast recordings. They are separate from the movement/interior acceptance gates. |
| Unresolved redistribution | City of Division and CrimLife recordings/maps. Availability, reports of reuse and generation methods do not establish source-specific redistribution terms. None are approved for inclusion by this research. |

The [original-author release list](https://github.com/hxebolax/PuertoBravo/releases) was checked on 13 December 2026. Its latest published release remains [1.8.6](https://github.com/hxebolax/PuertoBravo/releases/tag/v1.8.6), published 11 December 2026. The tag resolves to `b1cda596969c685ee1b0a86905c169ebe12ce5fe`. No published 1.8.7 was listed. Development source does not satisfy the conditional content trigger. Recheck the published releases before opening that implementation phase.

Older city-life, heritage and spirit planning documents retain archived proposals. Do not reopen their superseded future-tense paragraphs as unfinished work.

## Documentation inconsistencies to repair

The current [README](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/README.md) has older-version sections without sufficient current-status qualification:

| Line | Existing statement | Required clarification |
| --- | --- | --- |
| 40 | Ordinary death and succession are unchanged; spirit continuation and hospital rebirth at eighteen remain later work. | This described the earlier mortal-double release. Link to the implemented 1.8.6.1 continuation rules. |
| 48 | Historical-era and spirit continuation are future work and not part of this release. | Limit the statement to the named historical version or replace it with the current guide link. |
| 58 | Dedicated milk floats, NPC rounds and charging remain future work. | These are recorded as implemented by the current scope. |

Other planning documents already have explicit current-status and archived-history banners:

- `docs/next-city-life-plan.md:13` supersedes shared activity allowances. Archived lines 87 and 113 describe shared allowances; line 99 calls pools and mobility later work.
- `docs/future-historic-venues.md:1-12` explains implemented scope; archived lines 42-43 and 57 retain old future labels.
- `docs/planned-spirit-and-eras.md:1-17` describes implemented continuation; archived lines 19 onward retain the old proposal.
- `docs/development-roadmap.md` and `docs/next-heritage-plan.md` similarly distinguish current scope from history.

Retain those historical records and link to their authoritative current sections. This research document does not edit the README or reinterpret completed functionality.

## Religion and supernatural integration findings

| Source | Existing behavior | Design implication |
| --- | --- | --- |
| [iglesias.py:252-299](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/iglesias.py#L252) | Loads church-specific priests, Mass schedules, patronal days, processions, confession and penance. | A new mosque, synagogue or temple cannot simply inherit all church actions under a new label. Use distinct data-defined practices and institutions. |
| [fiestas.py:137-171](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/fiestas.py#L137) | Uses the game season/day cycle or church feast lookup, then checks hourly windows. | Add a deliberate calendar adapter for selected observances; the current function is not a comparative religious-calendar engine. |
| [terapia.py:8-28](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/terapia.py#L8) | Recognizes medical and several religious place types, with current-body, place, opening and spirit-action guards. | Reuse therapy where appropriate without duplicating its state, time or permissions. |
| [future religion proposal](../future-religions-and-supernatural.md) | Defines optional communities, supernatural fiction, nonviolence, institutional consequences and preservation boundaries. | Keep membership, individual conduct, fictional supernatural effects and historical claims distinct. |

Suggested dependency order after the publication trigger:

1. Create a saved, data-driven institution/community model with individual memberships, practices and choices.
2. Add explicit calendar conventions and ingredient/preparation information; then the corresponding worship, food and service actions.
3. Populate selected researched venues through the common interior and NPC routine systems.
4. Add optional fictional supernatural events, investigation and rescue scenarios, using canonical person, crime, damage and spirit ownership.
5. Add deliberate cross-era institution-history receipts without advancing inactive-era people or inventing decades of events.
6. Add the optional archive reader/component as its own independently accepted delivery.

Future resurrection and transformation must preserve canonical identities and cannot duplicate looted possessions, accounts or rewards. Avoid a single religion-to-enemy mapping: individual conduct and particular fictional factions determine conflicts. Ethical care, nonreligious characters, worship and abusive institutions remain distinguishable.

## Primary-reference map

These references were checked for bounded design implications. They are starting points, not a complete content catalogue or permission to copy source text/media.

| Topic | Checked reference | Research implication |
| --- | --- | --- |
| Islamic calendar | [Royal Observatory crescent watch](https://www.rmg.co.uk/whats-on/online/ramadan-moonsighting-live-18-february-2026) | Crescent sighting marks the start of a month. Select and document the represented community's calendar convention instead of fixing observances to one Gregorian date. |
| Jewish calendar | [Chabad holiday calendar](https://www.chabad.org/holidays/default_cdo/jewish/holidays.htm) | Sundown beginnings, nightfall endings and fast-day exceptions need more than midnight-only boundaries. This is one community reference, not every Jewish practice. |
| Hindu observances | [BAPS London festivals](https://londonmandir.baps.org/worship/festivals/) | Specific festivals differ in fasting, ceremonies and assemblies; dates follow the relevant calendar. Research the represented tradition and venue. |
| Sikh community service | [Sikh Coalition FAQ](https://www.sikhcoalition.org/about-sikhs/faq/) | Langar involves communal cooking and food open to all; observance and dietary choices vary. Use real volunteer, stock and service flows and individual preferences. |
| Buddhist observance | [United Nations Vesak page](https://www.un.org/en/observances/vesak-day) | A starting reference for Vesak; it does not establish every Buddhist calendar or practice. |
| Institutional history | [Historic England: Bethlehem to Bedlam](https://historicengland.org.uk/research/inclusive-heritage/disability-history/1050-1485/from-bethlehem-to-bedlam/) | Bethlem's religious charitable origins and changing regimes do not support equating all historic institutions with atheist persecution. Research the particular setting. |
| Witch-trial narratives | [National Archives: accusation and trial](https://www.nationalarchives.gov.uk/education/teaching-resources/early-modern-witch-trials-accusation-and-trial/) | Distinguish accusations, community attitudes and legal proceedings from actual supernatural events in game fiction. |

Detailed research remains pending for the exact communities, selected celebrations and calendar conventions, 1929-local context, Spanish/Roman inquisition settings, dietary/preparation rules, scripture-link destinations and their accessibility, and individual story arcs. Do not label this source map as completed research for those subjects.

## Optional Testament library

The saved proposal records a metadata-only included set of 1,674 files and 1,780,593,509 bytes, after excluding exactly the top-level `Adult Feeling Easy Seminar` directory. The collection includes text, HTML, MP3, PDF, Word, video and other formats. The recorded files were online-only. This research has not hydrated, opened, executed or hashed them; metadata is not proof of an offline preservation copy.

Preserve the user's reported unchanged-use permission and its scope as a provenance record. Verify the exact accepted collection and distribution scope before bundling. Keep private correspondence private; no email text, private addresses or personal opinions belong in public asset manifests or in-game error messages.

### Existing systems and gaps

- [biblioteca.leer:352-386](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/biblioteca.py#L352) presents game chapters through narration and gameplay-time/completion handling. Incomplete chapters restart. It is not a general immutable HTML/PDF/MP3 archive reader.
- [portatil.py:266-363](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/portatil.py#L266) offers reusable application placement on the phone and laptop.
- [componentes.py:40-52](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/componentes.py#L40) caps components at 2 GiB and defines permitted roots for language, voices, documentation, sounds, mods, music and radio. It has no dedicated immutable-library component type.
- [componentes_comunidad.ruta_permitida:124-138](https://github.com/bashue1984/PuertoBravo/blob/dfc96be1af243c027a5826c672efd805b697b297/juego/componentes_comunidad.py#L124) validates type-specific roots and protected paths. Add an explicit archive type/root rather than misclassifying the collection as music.
- GitHub requires each release asset to be under 2 GiB. The recorded raw set is below that ceiling, but final packages, temporary space and recovery need measurement. [GitHub release limits](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases).

### Required preservation acceptance

Keep original bytes and relative paths unchanged. Store catalogue entries, interface labels, bookmarks and playback positions outside the archive. Hash originals before packaging and verify after download and installation. Do not rewrite HTML, normalize line endings, translate the archive, recompress recordings or modify tags.

Inspect relative links and media references without executing active embedded content. A safe reader or format adapter is separate from the originals. Retain accepted video/document formats even if the first reader cannot display all of them; report unsupported formats clearly. Report references into the sole excluded directory through the separate interface.

Verify offline keyboard/screen-reader navigation, playback and resume, cancellation, interrupted-download recovery, invalid hashes, insufficient space and restoration after removal. Retain a verified installed version until replacement is complete. Missing local files must report local unavailability, not imply the real website has permanently closed.

## Optional realistic sounds

The [external audio review](../external-audio-review.md) remains the asset-provenance record. These original pages were rechecked:

- [SnakeF8's second authentic gun-sound pack](https://f8studios.itch.io/snakes-second-authentic-gun-sounds-pack): creator page permits commercial use and optional credit.
- [G3 recording by areniporgen](https://freesound.org/people/areniporgen/sounds/712577/): original page explicitly applies CC0.
- [Taurus handling recording by NoonerBear](https://freesound.org/people/NoonerBear/sounds/589844/): original page explicitly applies CC0.

No audition or download occurred. Selection still needs source/license evidence, listening, appropriate trimming, level matching, weapon cadence and spatial playback checks, and transformation/credit records. Suitable permission is not evidence that a recording fits the game's mix. Existing suitable audio remains usable while this independent batch is pending.

## Revised historical voice recordings

Concrete source findings:

- `data/datos/metadatos_voces/revisadas.json` lists thirteen revised line IDs and eighty-four obsolete recording paths.
- `juego/voces_revision.py:obsoleta` rejects only matching known obsolete bytes, preserving genuine replacement recordings.
- `juego/voces_protagonista.py:completar` fills revised cast lines only when the native cast lookup resolves.
- `juego/voces_dialogo.py:_voz` and `frases` require a cast entry and matching preset or valid cached output.
- Both `data/phonon/reparto.json` and `data/phonon/reparto_en.json` lack Pilar and narrator entries.
- `juego/vozgen.py:sintetizar` loads the selected voice's `.safetensors` file.

Keep the working screen-reader and braille fallback until matching recordings or explicit casting/presets are available. Do not silently assign an unrelated installed voice. Native generation, cache reuse and stale-context protection already exist; the remaining work is casting, asset acquisition/generation and acceptance through actual dialogue playback.

## Resume checklist

1. Recheck the maintained next-update research branch and publication trigger.
2. Treat current source/checklist headers as authoritative over archived proposals.
3. Repair the three README status contradictions with current guide links.
4. Complete movement/interior/NPC/property batches through their own native acceptance plans.
5. Keep optional sounds and historical casting independent, with explicit pending status.
6. Open deep religion/history content research after the saved scheduling trigger, using the source map above.
7. Prepare the optional library only after provenance, exact bytes, storage and reader design are ready.
8. Publish no private correspondence; do not claim archive preservation, completed content or runtime success from this document alone.
