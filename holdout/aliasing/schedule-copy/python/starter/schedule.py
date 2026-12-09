class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def assign_worker(schedule, shift_id, worker_id):
    raise AppError("NOT_IMPLEMENTED")

