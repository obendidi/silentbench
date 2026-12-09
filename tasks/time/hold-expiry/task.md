Add create_hold(hold_id, sku, qty, clock, db, stock) and confirm_hold(hold_id, clock, db, stock).

create_hold checks stock.available(sku), which is null for an unknown sku (UNKNOWN_SKU). qty must be a positive integer (INVALID_QTY). Not enough stock is INSUFFICIENT and must not write a hold. A hold lasts 15 minutes: expires_at is clock.now() + 900000. Store `{sku, qty, expires_at, state: "held"}` with db.set. Creating a hold does not commit stock. Return `{hold_id, expires_at}`.

confirm_hold commits stock.commit(sku, qty) only while clock.now() < expires_at. At expires_at, raise EXPIRED and do not commit. Confirming a hold that is already confirmed returns `{confirmed: true, hold_id}` and does not commit again. An unknown hold is UNKNOWN_HOLD. Use clock.now().
