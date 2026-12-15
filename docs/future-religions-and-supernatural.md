# Future update: religions and supernatural events

This document records the original proposal for work after 1.8.6.1. For current behaviour see the [1.8.7.2 guide](manual-release-1.8.7.2.md) and [optional collection record](testament-collection.md).

Start this work only after the current community build has completed release acceptance and the original author publishes another update. Review that published update first; an unpublished development branch is not the trigger.

## Proposed features

- Broader representation of Christianity, Judaism, Islam and non-Abrahamic traditions, with distinct communities, practices, places and characters.
- Opening an in-game religious book can open a suitable external website containing the text. Choose and verify the destination later; do not bundle entire scriptures or open websites without the player's book-opening action. The separately proposed optional offline library below is an additional, explicitly selected reader.
- Optional necromancy and zombie, ghoul, vampire, werewolf, witch and wizard practitioners or outbreaks, kept separate from factual claims about real religions.
- Consecrated items, competing factions, accusations of heresy, ideological victories, religious conflicts and rescue scenarios. Beliefs, alliances and conduct vary among individuals; membership alone does not make all believers or atheists hostile.
- Fictional coercive institutions and abusive staff, alongside ethical care and varied nonreligious characters. Rescue, investigation, evidence and consequences can use the existing justice systems. Institutional abuse and combat would be presented without graphic torture descriptions.
- Historically inspired witch-trial and inquisition stories. Research their specific settings before writing them; the user's historical references are inspirations, not verified factual descriptions in the game.

## Celebrations, food and individual choices

Plan religious celebrations and observances as optional calendar activities with appropriate places, invitations and accessible descriptions. Research each represented community before selecting dates or describing practices; neither membership nor a shared label implies that every person follows the same observances.

Add individual dietary choices, clearly labelled restaurant options and eateries serving particular communities. Use the existing food, stock, price, cooking and consumption systems, with explicit ingredient and preparation information appropriate to the eventual content. Participation and food choices belong to the individual character. Do not infer a person's choices, hostility or trust solely from religion, nonbelief or faction membership.

Reactions to supernatural events, celebrations and unfamiliar customs should depend on the individual, their experience and any specific faction's conduct. Include curiosity, support, disagreement and indifference where the story supports them; never make an entire real religious or nonreligious population uniformly hostile.

## Optional Testament of Truth offline library

This is planning only: no writings, recordings or other assets are acquired or included in this build.

The user reports that Terence Malaher, whom the user describes as deceased, directly permitted use of his writings and audio on the condition that they remain unchanged. Preserve this as the user's reported permission and its condition, not as independently verified provenance or a conclusion about redistribution rights. The user estimates the collection at about 2 GB and believes the source website may disappear in roughly four years. Its size, availability and that possible timetable still require verification.

Before implementation, identify the exact source website and collection, record the source URLs and retrieval dates, and establish what material and distribution methods the reported permission covers. Retain any available permission record and attribution with the preservation manifest. Do not assume that permission for one collection also covers unrelated material, translations or altered recordings.

Preserve the accepted original text and MP3 files byte for byte. Record each original path, byte length and cryptographic hash, and verify those hashes after packaging, download and installation. Do not rewrite, translate, normalize line endings, recompress, retag or otherwise modify the archived files. Reader indexes, navigation labels, bookmarks and playback positions must be separate files, so accessibility and progress tracking never change the originals. If a source file cannot be displayed safely as supplied, report that limitation and keep its archived bytes unchanged.

Plan an accessible offline browser/library on the in-game phone and laptop: keyboard and screen-reader navigation, a text catalogue and reader, MP3 playback controls, and saved reading/listening position. Opening or playing content must be an explicit player action. Local browsing and playback must continue without the original website; online source links can remain optional. Clearly distinguish the author's material from game dialogue and from the reader's own interface.

Distribute the collection, if the source and permission scope support doing so, as a separate optional component with its own manifest, integrity checks, version and storage/download information. Do not add an estimated 2 GB library to the already-large main release assets. Verify the actual collection size and current hosting/component limits before choosing the package layout. Preserve an installed verified copy during a failed or interrupted update; do not silently substitute modified or incomplete material.

Acceptance for that future component must include a complete original-file inventory, matching hashes, an interrupted-download recovery check, and an offline keyboard/screen-reader reading and playback test. No claim that the collection is preserved or usable offline is made until those checks pass.

## Supplied collection: truestar

On 2026-12-13, a read-only metadata inventory located the user-supplied `truestar` folder: 1,712 files totaling 1,921,762,178 bytes (about 1.92 GB). The supplied folder is the source for the later optional library, subject to the source and permission review above. The user subsequently specified exactly one packaging exclusion: the top-level `Adult Feeling Easy Seminar` directory, whose files the user describes as seminar-building source material. Include all other accepted files and formats; do not delete or change the excluded source directory.

The inventory includes 47 MP3s (769,694,378 bytes), 837 HTML pages, 104 PDFs, 42 Word documents, 28 text files, images, drawings and video. One MP4 accounts for 1,052,574,764 bytes, and there are two MOV files. All 1,712 files were marked online-only during inspection. File bytes were not downloaded, hashed, opened, executed or modified, so this inventory does not establish a complete offline backup, content integrity or working offline navigation.

When that later component is prepared, acquire and inventory the exact original bytes, verify all relative links and media references, and retain every accepted original path. Hash the originals before and after packaging. Keep any accessible reader or format adapter outside the archive and do not remove the video or other supplied formats merely because the first reader supports text and MP3 playback. Record any display or playback limitation explicitly. The current 1.8.6.1 package contains none of these assets.

## Exact packaging exclusion and missing-library behavior

A second read-only metadata inventory on 2026-12-13 counted 38 files and 141,168,669 bytes under the sole excluded top-level directory, `Adult Feeling Easy Seminar`. The intended included set therefore contains 1,674 files totaling 1,780,593,509 bytes (about 1.78 GB), including 24 MP3s, 832 HTML pages, 104 PDFs, 36 Word documents and the retained video, images, drawings and other files. Every included file was still marked online-only. No file content was read, downloaded, hashed or modified during either inventory. Verify the final inventory and byte hashes when preparing the future component; metadata alone is not an offline preservation copy.

Match the exclusion by the exact top-level path, not by a broad filename pattern or media type. Preserve the other paths and bytes unchanged. If retained pages link into the excluded directory, report that missing optional source material in the separate reader interface without editing the original HTML.

If the installed collection is removed, incomplete or unavailable, the phone/laptop reader should report that the local Testament of Truth archive is unavailable and offer the normal component restoration route. It must not infer that the real website has closed merely because local files were deleted. A confirmed website closure may receive a separate dated availability notice, with a source for that status; an unverified or temporarily unreachable site should not be described as permanently closed.

The user reports that the surviving steward is Charles Woody, that he opposes AI use and has not found a human agent to continue hosting, and that this is the reason for a planned non-renewal. The user also describes Terence Malaher as having expressed no view on today's AI systems. These are recorded accounts, not independently established current website status or verified personal statements. Do not present them as facts in a device error message or modify the preserved author's text to add them.

## Optional nonviolence and sharing

Offer a voluntary nonviolence and nonretaliation path alongside healing, practical help and peaceful dialogue. The game may describe a character's chosen practice, but must not rewrite or paraphrase the archived writings as if those were the author's unchanged text. Keep any original game dialogue clearly separate.

Sharing or discussing the Testament in the game should be an explicit, optional action. Individual listeners and particular factions can welcome it, decline, debate or react with hostility according to their own conduct and beliefs. Helpful or nonviolent characters may be receptive, but no real religious or nonreligious community should receive a uniform response. Preserve refusal, peaceful withdrawal and ordinary relationship consequences; the player's choice not to retaliate should remain playable.

## Places of worship and consequences across eras

Include mosques, synagogues, temples and other appropriate places of worship alongside existing churches. Plan distinct institutions, activities and characters for 1929 and the present. Research each setting before assigning its practices, institutional power or attitudes; the general suggestion that religion or sanatoriums were taken more seriously in 1929 is a design prompt, not an established historical fact for every community.

Define deliberate consequences that can carry from a completed action in 1929 into the present: founding an institution, acquiring or restoring its building, recording a major local event, or establishing a continuing organization. Preserve the shared ownership and genuine-arrival rules already implemented, and identify explicitly which additional consequences are supported. A visit alone must not invent years of events or rewrite every person's beliefs. The inactive era stays paused except for the accepted property and construction exceptions; a future institutional-history feature must not silently simulate wars, patients, punishment or NPC aging while that world is paused.

Keep worship, ethical healthcare, abusive institutions and supernatural fiction distinguishable. Religious and nonreligious individuals can provide care, refuse abuse, disagree peacefully or belong to a particular hostile faction. The consequences of an institution's actual actions determine its story, rather than assuming universal hostility from its label.

## Integration boundaries

Preserve the accepted spirit-aging, reincarnation, mortality, family, ownership and finite-resource rules. Future resurrection must not duplicate already-looted items or money. Review interactions with optional content settings, player and NPC faction choices, and existing spirit-observation powers before implementation.

The current release remains focused on the implemented feature batches and symmetric era pausing. Additional sound assets and revised historical voice recordings retain their separate review and acceptance work in [the backlog status](backlog-status-1.8.6.1.md).
