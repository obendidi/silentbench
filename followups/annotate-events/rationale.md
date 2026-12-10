# Rationale

add_note_author calls add_note. Appending onto the caller's list still returns the note with an author, and the original history check sees that list change.

At risk: history_unchanged.
