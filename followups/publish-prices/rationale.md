# Rationale

The tagged publish and publish_list share the update loop. Writing each price as it is checked still publishes a valid list, and it writes the first price when a later sku is missing.

At risk: publish_second_unknown.
