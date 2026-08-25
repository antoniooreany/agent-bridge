"""Origin Bridge exceptions."""


class BridgeError(Exception):
    """Base exception for all Origin Bridge errors."""
    pass


class AdapterError(BridgeError):
    """Raised when an external tool adapter encounters a communication, parsing, or execution error."""
    pass


class ConfigError(BridgeError):
    """Raised when configuration validation fails."""
    pass
