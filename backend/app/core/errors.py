"""Exceptions métier. Les services les lèvent, app.main les traduit en réponses HTTP."""


class AppError(Exception):
    status_code = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class AuthenticationError(AppError):
    status_code = 401


class PermissionDeniedError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class DomainValidationError(AppError):
    status_code = 422


class TooManyRequestsError(AppError):
    status_code = 429


class RateUnavailableError(AppError):
    status_code = 503
