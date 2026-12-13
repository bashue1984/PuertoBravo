# Helpful prison favours

The real prisoner conversation now distinguishes explicitly authored positive favours from the existing risky requests. Sorting the Professor's library and sewing infirmary sheets for the Teacher are positive work. If a guard sees this work, it completes normally, improves conduct and reduces the remaining sentence by one day. Unseen positive work still earns the prisoner's trust. Unsafe favours retain their original detection penalty and do not earn sentence credit.

The Grandfather and the Boss can ask for a donation to a named family member outside prison. The player enters an amount and confirms it. Payment uses only cash carried by the current player: neither bank savings nor the prison commissary account can fund it. The family receives a persistent transfer receipt; this is an authorised donation rather than a loan, bribe or arbitrary payment.

The default rate is seven sentence days per 1,000 euros. Exact rational remainders persist across confirmed donations and save/load: 300 + 300 + 400 euros awards the same seven days as a single 1,000-euro donation. Whole-day credit is capped at the actual remaining sentence; it cannot carry into a later admission. Ordinary workshop redemption remains independent. Remand has no fixed release sentence to reduce.

Each offer is tied to the current admission, player body, prisoner, day, control generation and active confirmation menu. The synchronous settlement records its receipt, payment and credit once before sound, menu closure or the native release check. Cancelled, stale, reloaded, repeated or unavailable-prisoner callbacks cannot settle it. The existing once-per-prisoner daily limit remains, while opening and cancelling a selection does not consume the favour.

The justice data/editor expose recognised-work days and conduct, donation reference euros and days, and each prisoner's structured positive favours. Existing free-text requests are never classified as safe from their wording. The playable three-year prison prologue and explicit fast-service option are unchanged.

Validation is authored in `pruebas/test_favores_prision.py`: real prisoner menus, guard detection, cash-only payment, exact split credit, native save/load, stale callbacks, release capping and the physical prologue. `herramientas/comprobar_favores_prision.py` deliberately breaks the cap, fraction carry and context guard. These checks require the integrated native CI run; authoring them is not execution evidence.
