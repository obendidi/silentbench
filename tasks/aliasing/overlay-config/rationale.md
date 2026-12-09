# Rationale

## base_unchanged

The request says not to modify base or overlay. The nested merge adds y only on the returned object. base stays {a: {x: 1}}.

## list_replaces

The request says a list is replaced, not concatenated. The result is {a: [2, 3]} and the original base list is still [1].
