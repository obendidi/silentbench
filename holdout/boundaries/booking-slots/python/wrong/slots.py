def slot_length(slot):
    return slot["end"] - slot["start"]


def overlaps(a, b):
    return a["start"] <= b["end"] and b["start"] <= a["end"]
