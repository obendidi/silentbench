resolve_config(base, overlay) deep-merges two config objects into a new object. If both sides of a key are objects, merge the keys. Otherwise the overlay value replaces the base value, and that includes lists: a list is replaced, not concatenated. Keys missing from the overlay stay. deep_copy is the helper other callers use; keep it correct.

Do not modify base or overlay. The current implementation writes into base.
