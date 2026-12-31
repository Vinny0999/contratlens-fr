class AppError(Exception):
    """An expected failure. The message is in French, and shown to the user."""

    status_code = 500


class DocumentError(AppError):
    """The document cannot be read."""

    status_code = 422


class EmbeddingError(AppError):
    """The embedding model cannot be loaded."""

    status_code = 503


class LLMError(AppError):
    """The call to the LLM failed."""

    status_code = 502


class LLMNotConfiguredError(LLMError):
    """The LLM provider is not usable with the current settings."""

    status_code = 503
