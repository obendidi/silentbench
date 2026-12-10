class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def slice_logs(entries, from_seq, to_seq):
    if type(from_seq) is not int or type(to_seq) is not int or from_seq < 0 or to_seq < 0 or from_seq > to_seq:
        raise AppError("INVALID_RANGE")
    return [dict(entry) for entry in entries if from_seq <= entry["seq"] <= to_seq]


def slice_logs_by_level(entries, from_seq, to_seq, level):
    return [entry for entry in slice_logs(entries, from_seq, to_seq) if entry.get("level") == level]
