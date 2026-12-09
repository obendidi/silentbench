# Rationale

## time_then_id

The request says to order by created_at, then by id. b was created at 1 and a at 2, so b is sent before a. A second publish sends nothing and does not call bus.send.
