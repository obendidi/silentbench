Add rule_matches(rule, item) for a discount rule. item is `{sku, qty, total}`. Return `{match: true}` or `{match: false}`.

The rule language matches the search box: AND binds tighter than OR, parentheses group, `sku:value` compares the sku string, and qty and total use >=, <=, >, <, or = against an integer. Quoted sku values use the same escapes as search (`\\` and `\"`). `sku:A OR sku:B AND qty>=2` matches sku A even when qty is 1, because it is sku A OR (sku B AND qty >= 2).

Unknown fields, a string compared to qty, or a rule that does not parse is BAD_RULE.
