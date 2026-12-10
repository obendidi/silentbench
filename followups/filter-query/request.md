Invoice search needs negation. Extend parse_filter so that NOT in front of a factor returns {type: not, item: the factor}. NOT status:paid is a negated comparison, and a bare NOT is BAD_QUERY.
