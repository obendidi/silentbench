class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def parse_csv_line(line, delimiter=","):
    if type(line) is not str or type(delimiter) is not str or len(delimiter) != 1:
        raise AppError("BAD_CSV")
    if line == "":
        return [""]
    return line.split(delimiter)
