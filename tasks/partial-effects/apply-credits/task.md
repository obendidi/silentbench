Please add apply_credits(notes, account_id, ledger). Each note is `{id, account_id, cents}`. ledger.remaining(id) returns the cents still on that credit note, or null if we have never heard of it. ledger.apply(id, cents) posts the application.

Go through the notes in order and accept the batch only if every note belongs to account_id, cents is a positive integer, the note exists, and cents does not exceed the remaining balance. The errors are WRONG_ACCOUNT, INVALID_AMOUNT, UNKNOWN_NOTE, and OVER_CREDIT. If any note fails, do not apply any of them. If they all pass, apply them in order.

Return `{applied, cents}` with the number of notes and the total cents. An empty list applies nothing and returns applied 0 and cents 0.
