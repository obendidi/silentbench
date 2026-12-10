class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def parse_csv_line(line):
    if type(line) is not str:
        raise AppError("BAD_CSV")
    if line == "":
        return [""]
    return line.split(",")
