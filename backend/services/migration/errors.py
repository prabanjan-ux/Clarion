"""Errors with an HTTP status, so routes and jobs report them the same way."""


class MigrationError(ValueError):
    status = 400


class UnsupportedPackage(MigrationError):
    status = 422


class UpstreamError(MigrationError):
    status = 502
