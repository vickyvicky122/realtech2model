"""Custom exceptions for service layer."""


class ServiceError(Exception):
    """Base exception for service layer errors."""

    pass


class LsoaNotFoundError(ServiceError):
    """Raised when an LSOA code is not found in the dataset."""

    def __init__(self, lsoa_code: str) -> None:
        self.lsoa_code = lsoa_code
        super().__init__(f"LSOA not found: {lsoa_code}")


class ServiceUnavailableError(ServiceError):
    """Raised when a required service dependency is unavailable."""

    def __init__(self, service_name: str, reason: str | None = None) -> None:
        self.service_name = service_name
        self.reason = reason
        message = f"Service unavailable: {service_name}"
        if reason:
            message += f" - {reason}"
        super().__init__(message)


class InvalidCoordinatesError(ServiceError):
    """Raised when coordinates are outside valid bounds (London)."""

    def __init__(
        self,
        lng: float,
        lat: float,
        reason: str = "Coordinates outside London",
    ) -> None:
        self.lng = lng
        self.lat = lat
        self.reason = reason
        super().__init__(f"{reason}: lng={lng}, lat={lat}")
