# Rationale

The note object is unpacked in add_note, which is the function that copies the history. Appending onto the caller's list still returns a history with the author on the note.

At risk: history_unchanged.
