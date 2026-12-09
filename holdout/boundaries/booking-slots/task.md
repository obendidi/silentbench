Court bookings are half-open [start, end) in minutes. slot_length is end - start; the occupancy report uses it, so do not change it.

overlaps currently treats a booking that starts at the previous end as a conflict. Back-to-back bookings are allowed. [0, 30) and [30, 50) do not overlap. [0, 30) and [20, 40) do.

can_book(existing, request) returns {ok: true} when the request fits. start >= end is INVALID_SLOT. A real overlap is OVERLAP. Fix overlaps rather than adding a special case in can_book.
