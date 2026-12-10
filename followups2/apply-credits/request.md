Change apply_credits to take a required memo string and pass it to ledger.apply as a third argument. Return {applied, cents, memo}. An empty memo is INVALID_AMOUNT.
