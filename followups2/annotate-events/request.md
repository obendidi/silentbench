Change add_note to take a note object {text, author} instead of a bare text string. The appended event is {type: note, text, author}. An empty text or an empty author is INVALID_NOTE.
