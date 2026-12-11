# Import 60: workaround for adding missing functions to the project

Severity: high. Read 00-README.md first for the matching loop and who runs what.

State: written 2026-12-12. The agent writes the finding and the exact procedure; the user performs the data edits.
The app has no supported GBA path for this — see brief 64.

## The workaround

The importer misses real functions: a literal-pointer and call-target scan over the ROM found gaps containing code
with no function entry at all. Because there is no GBA function finder or bulk-add path in the app, these are added by
editing the project's data directly, with the app closed, backed up and validated. Done correctly this is the cleanest
work in the project — 282 functions were added this way in batches, each with a symbol, target bytes, a disassembly
and a layout entry, with no attempt or note history. One matched at score 0 within 13 attempts.

## Procedure

1. **Close the app first.** It holds DB write locks for minutes; an in-place insert once waited over five minutes.
2. **Find the start** from pointer/`bl` evidence, then derive the extent with the GBA splitter's `function_at`, which
   reads the prologue, first return and owned literal pool. In a comparison it rejected a candidate a custom heuristic
   accepted; custom heuristics without it passed only a handful of raw candidates.
3. **Check ownership:** all own literal references inside the extent, no literal owned by an existing function inside
   it, no overlap, and an end at a prologue or an existing function's start. A mid-body jump target is not a function.
4. **Back up** the project data file and DB to `backups/` on real disk, fresh for each batch (not a small tmpfs).
5. **Insert** in one transaction: the row, symbol, target and disassembly, plus the manifest layout entry. Re-derive
   `rom_offset` from the ROM, not from a note — some notes carry typo'd addresses.
6. **Prepend** the new names to `priority` in both the DB config and the manifest (the app's own `set_priority`
   prepends too — newest first) so agents work fresh functions first.
7. **Validate** with the app's manifest validator, then restart. Check for stale priority names afterwards: when the
   app renames and matches a function, the old name can be left behind and break claim dispatch until removed.

Batches used the forced-stop window of a frozen app whenever one occurred: stop → verify → insert → validate →
detached restart, so no extra downtime was needed. Each batch was backed up and validated on its own.

## Independent cross-check used to find candidates

A public static recomp of the same ROM publishes runtime-discovered function seeds and a guest symbol map — addresses
the recomp actually executed, hence independent evidence of real code. Of its seeds, a portion matched existing starts,
some were mid-body jump targets and some were in gaps; only gap addresses with a real prologue that passed ownership
checks were added. After this, every gap prologue in the map was covered and the recomp angle was exhausted. Its
published C is machine-translated CPU-state code, not a usable semantic donor.

## Checks

- The app's UI function finder is N64-only; the GBA implementation lives in the console module but is not exposed.
- Do not claim a gap function without a prologue and an ownership check.
- Validate the manifest after every batch, and confirm no other function starts inside the new range.
- Watch for the "you hold another claim" cached sync error after a batch; it is a stale-name problem, not a held claim.

## Related

- Brief 62: repairing extents of functions that exist but have wrong ends.
- Brief 59: the DB/lock stalls that make batching with the app closed necessary.
- Brief 63: a boundary report is not proof a cut is correct — verify bytes before acting.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify these claims, question the
assumptions and challenge or correct them wherever they may be wrong.
