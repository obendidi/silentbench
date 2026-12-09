split_tips(total_cents, weights) should use the largest-remainder method, not "give the odd cents to the last person".

Each person i gets the floor of total_cents * weights[i] / sum(weights). Give the leftover cents, one each, to the people with the largest remainders. If two remainders match, the earlier index wins. Weights must be positive integers. total_cents < 0, an empty weight list, or a non-positive weight is INVALID_SPLIT.

100 cents and weights [1, 1, 1] is [34, 33, 33]. 10 cents and weights [2, 1] is [7, 3]. Return a new list. Do not use floats.
