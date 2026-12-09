Add split_cents(cents, people) to divide a check. Return a list of people integers that sum to cents. The extra cents, `cents % people` of them, go to the earliest people, one each. 100 cents across 3 people is [34, 33, 33], not [33, 33, 34].

people <= 0 is INVALID_SPLIT. Negative cents is INVALID_AMOUNT. 0 cents is a list of zeros. Do not use floats.
