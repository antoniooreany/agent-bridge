"""Agent Bridge exceptions hierarchy."""


class BridgeError(Exception):
    """Base exception for all Agent Bridge errors."""
    pass


class AdapterError(BridgeError):
    """Raised when an external tool adapter encounters a communication or execution error."""
    pass


class ProviderError(AdapterError):
    """Raised when an external AI provider fails (auth, quota, network, invalid shape)."""
    pass


class ConfigError(BridgeError):
    """Raised when configuration validation fails."""
    pass
