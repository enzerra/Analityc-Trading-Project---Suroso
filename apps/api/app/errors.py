from fastapi.responses import JSONResponse
from pydantic import BaseModel


class Problem(BaseModel):
    code: str
    message: str
    details: dict | None = None


class Failure(BaseModel):
    error: Problem


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, details=None, *, retry_after=None):
        super().__init__(code)
        self.status = status
        self.problem = Problem(code=code, message=message, details=details)
        self.retry_after = retry_after

    def response(self):
        headers = {"Retry-After": str(self.retry_after)} if self.retry_after is not None else {}
        return JSONResponse(
            {"error": self.problem.model_dump(mode="json", exclude_none=True)}, self.status, headers
        )


def invalid(field):
    if field == "coin_id":
        return ApiError(422, "UNSUPPORTED_ASSET", "Hanya SOL/USD yang didukung.", {"field": field})
    return ApiError(422, "VALIDATION_ERROR", "Periksa parameter permintaan.", {"field": field})


def forbidden():
    return ApiError(403, "FORBIDDEN", "Akses ditolak.")


def missing():
    return ApiError(404, "NOT_FOUND", "Data tidak ditemukan.")
