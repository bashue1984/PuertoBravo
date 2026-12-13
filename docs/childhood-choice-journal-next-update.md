# Childhood choice journal — next update

> **Archived prerequisite record.** The journal mechanics below remain useful, but its opening statement that the historical chapter is not included describes the earlier batch. Historical family life, house construction and summaries from this journal are implemented in the [current player guide](community-1.8.6.1.md). See the [current backlog status](backlog-status-1.8.6.1.md) for remaining work and release acceptance.

This next-update prerequisite records real childhood choices for a later historical family chapter. The historical chapter, historical relationships and house construction are not included here.

Each completed school, home-study, homework, park, play, friendship or other non-care activity records its stable activity ID, type, outcome, calendar day and biological age against the character's saved body ID. Names and voices are not identity keys. Successful completion, an unsuccessful answer treated as practice, and repeated practice are recorded separately.

Identical choices for the same person, starting calendar day and outcome share one entry with a count and total activity minutes. The first and latest starting ages/times and latest completion age/time are retained. This is a daily summary source, not a verbatim ordered replay of every repeated action. Automatic daily updates and routine feeding/rest do not create entries.

Only an activity that actually finishes in the same living character's childhood is recorded. Interrupted activities, stale callbacks, death or a change of player/body do not create a completed event. The journal does not award skills, prizes or attendance, advance time, repeat actions when loading, or affect the original result.

Existing saves remain compatible. Their old counters are not turned into invented daily events; recording begins with the next real completed choice. Saved entries remain attached to their original body ID. A new game or successor does not acquire the previous character's childhood as their own.

Technical storage is inside the existing `infancia_datos` state as `diario_elecciones`, version1, with person IDs and day buckets. The read-only helper returns copies. Unknown journal versions are preserved unchanged. Future summaries must describe unrecorded older periods as unknown rather than reconstructing purported choices.

## Read-only record of achievement

Open **Record of achievement: your childhood** from the childhood phone (M) or the adult phone. In the playable prison, it is also available from the Escape menu. The record remains saved when childhood ends and after prison. It is separate from the game's achievements.

**Schooling and results** lists real lessons at school or at home, homework, absences and warnings. **Account of your childhood** also includes parks, games and friendships. Arrow keys browse entries, Enter reads them again and F1 gives their details; reading does not advance time or repeat rewards.

Current native school lessons record completion and attendance but do not issue numeric grades. These entries explicitly say **No grade was recorded**. Where an activity actually asks a question, the record preserves correct and incorrect answers, including correct repeated practice without a second reward. Older saves' native totals remain visible, but missing individual grades and daily choices are not invented.

Existing native money behavior is preserved: pocket money, redeemed prize vouchers and bank funds carry into adulthood and through prison. Normal spending still applies; this record does not grant or remove money.
