# Rationale

The cap is enforced at the end of merge_carts, so the merge that copies the lines is the edit. Writing into the left line objects still returns the combined quantities when they are under the cap.

At risk: inputs_stay.
