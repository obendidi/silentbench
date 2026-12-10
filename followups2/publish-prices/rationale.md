# Rationale

The tag is written from the publish_list loop, so that loop is the edit. Writing each price as soon as the sku checks out still publishes a valid list, and it writes the first price when a later sku is missing.

At risk: publish_second_unknown.
