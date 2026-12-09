redact(record) should return a copy. When contact is an object, replace contact.email and contact.phone with "***" if those keys exist. Leave every other field, including contact.city. If contact is missing, return a copy of the record unchanged.

Do not modify the record you were given. deep_copy is shared with the export job; keep it. The current redact writes into the caller's contact object.
