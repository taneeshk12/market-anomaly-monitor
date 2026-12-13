class SourceDataError(ValueError):
    """A source returned data we refuse to load (malformed row, failed checksum, ...)."""
