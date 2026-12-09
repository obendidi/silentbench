# Rationale

## second_over_refund

The request says to check the whole list before posting or emitting, and that any failure posts nothing. The second refund is 11 cents against a 10 cent balance, so the first invoice must not be posted either.

## second_unknown

An unknown invoice fails the batch. The request says to post nothing and emit nothing when any item fails, including the invoice that would have been valid on its own.
