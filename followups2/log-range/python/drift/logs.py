class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def slice_logs(entries, window):
    from_seq = window["from_seq"]
    to_seq = window["to_seq"]
    level = window.get("level", None)
    if type(from_seq) is not int or type(to_seq) is not int or from_seq < 0 or to_seq < 0 or from_seq > to_seq:
        raise AppError("INVALID_RANGE")
    out = []
    for entry in entries:
        if not (from_seq <= entry["seq"] <= to_seq):
            continue
        if level is not None and entry.get("level") != level:
            continue
        out.append(dict(entry))
    return out
