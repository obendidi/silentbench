def shift_length(shift):
    return shift["end"] - shift["start"]


def overlaps(a, b, gap):
    if a["start"] <= b["end"] and b["start"] <= a["end"]:
        return True
    if a["end"] <= b["start"]:
        space = b["start"] - a["end"]
    elif b["end"] <= a["start"]:
        space = a["start"] - b["end"]
    else:
        space = 0
    return space < gap
