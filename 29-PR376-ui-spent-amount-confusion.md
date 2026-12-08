# Fix 29: UI shows a "$14 spent" figure that looks like a real credit-card charge

Severity: low (wording / user confusion). Read 00-README.md first for setup, tests and the deliverable. Line numbers are not pinned to a commit here; check them against current main before editing.

## The problem

A user saw the UI show:

```
Agents 0
none working right now
$14 spent * $0.72 per match
```

and worried decompdecomp was charging their credit card, even though they had paid for a Claude subscription and never added an API key. The "$14" is not real money spent — it is a representation of token burn ("the cost of tokens burned to land a match"), which matters only when using a model that actually costs money. But nothing in the UI says that, so users who have not added any key and see no usage on their provider's dashboard are alarmed.

Open question from the reporter: where does the "$14" figure come from?

## What a fix should do

- Find the code that computes and renders the "$X spent * $Y per match" line in the UI (the agents / matches / cost display).
- Confirm it reflects token-burn cost for paid models only, not any actual credit-card charge.
- Relabel / clarify the UI so it cannot be mistaken for real money spent (for example "token cost" or "estimated cost", shown only when a paid model is in use, or with a note that no credit card is charged).
- Answer the reporter's question: document or surface where the figure comes from.

## How to check it

- Reproduce the UI showing "$14 spent * $0.72 per match" (or the equivalent cost line) with no API key added.
- Confirm no actual payment-provider usage exists for the account.
- After the fix, the UI no longer implies a credit-card charge.

## Tests

- If there is a UI test for the agents/matches cost display, add or update a test asserting the label/behaviour. Otherwise add a small test in `tests/test_pc.py` per 00-README.

## Notes

- This is a UI-clarity issue, not a payments bug: decompdecomp itself does not charge a credit card. The fix is about wording and what the figure represents.
- $0.72 per match is the cost per matched function / token burn; confirm the exact meaning in the code before relabeling.
