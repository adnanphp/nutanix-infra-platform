"""Application-layer exceptions. These are translated to HTTP at the API edge."""


class ApplicationError(Exception):
    """Base class for application-layer errors."""


class VMNotFoundError(ApplicationError):
    def __init__(self, vm_id: int) -> None:
        self.vm_id = vm_id
        super().__init__(f"VM {vm_id} not found")


class UpstreamError(ApplicationError):
    """Raised when the Phase 1 AHV API fails."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
