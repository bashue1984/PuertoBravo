# Core members and special grenades

This source checkpoint extends actual NPC grenade launches. It is not a published build or runtime acceptance.

Core defenders with enabled robbery take the aggressor's remaining finite possessions after the real grenade charge is consumed and before its effects. Enabled projectile return redirects that one launch with the defender as its NPC author. It does not pay the player or create another grenade. Ordinary allies retain their existing attribution.

Core throwers share enabled map-wide range. Their area-height setting is captured separately from player authorship and survives cloud serialization. Other NPC clouds do not inherit player range. Shared special-equipment immunity protects a vehicle only while an actual core occupant is aboard. Chaff from the player or another core member cannot disable that core-occupied vehicle. Enabled permanent chaff is shared by core throwers.

Validation selects the existing special-equipment suite plus native core launch, finite ammunition, return order, disabled permissions, distant target, saved cloud, height, smoke and vehicle cases. Fault controls remove return handling, captured height handling and friendly-vehicle protection. These cases must pass before release.
