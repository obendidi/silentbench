def shift_length(shift):
    return shift["end"] - shift["start"]


def overlaps(a, b):
    return a["start"] <= b["end"] and b["start"] <= a["end"]
