Add assign_worker(schedule, shift_id, worker_id). schedule is `{shifts: [{id, worker, start, end}]}`. Return a new schedule whose matching shift has that worker. Copy every shift object. Do not modify the schedule, the shifts list, or any shift you were given.

Shifts are half-open [start, end). A worker cannot take a shift that overlaps one they already have. Touching ends is fine: [0, 10) and [10, 20) do not conflict. An overlap is CONFLICT, and the input is unchanged. An unknown shift id is UNKNOWN_SHIFT.
