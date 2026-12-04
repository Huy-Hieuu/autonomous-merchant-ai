"""Errors raised by the provider layer. Callers only need to catch `ProviderError`."""


class ProviderError(Exception):
    """A model call failed (network, auth, rate limit, bad response, ...)."""


class UnsupportedCapabilityError(ProviderError):
    """A provider was asked for a capability it does not implement."""
