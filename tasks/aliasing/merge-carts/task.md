merge_carts(left, right) adds quantities for the same sku. The result keeps the left cart's order, then skus that appear only on the right, in the right cart's order. qty must be a positive integer on both sides; otherwise INVALID_QTY.

Return a new list of new objects. Do not modify either cart you were given, including when you reject a quantity. The current code writes into the left cart.
