class ActivityPersistenceError(RuntimeError):
    """Base for activity data access failures, not semantic validation."""


class ActivityReadError(ActivityPersistenceError):
    """Activity source files could not be read or parsed."""


class ActivityMappingError(ActivityPersistenceError):
    """CSV records could not be mapped to typed activity entities."""


class ActivityWriteError(ActivityPersistenceError):
    """A selected activity table could not be persisted."""


class InvalidPersistedActivityModelError(ValueError):
    """Loaded or candidate persisted activity data fails integrity validation."""

    def __init__(self, validation_error: Exception) -> None:
        self.validation_error = validation_error
        self.issues = getattr(validation_error, "issues", ())
        super().__init__(str(validation_error))


class InvalidActivityDraftError(ValueError):
    """The complete current draft fails persistence-integrity validation."""

    def __init__(self, validation_error: Exception) -> None:
        self.validation_error = validation_error
        self.issues = getattr(validation_error, "issues", ())
        super().__init__(str(validation_error))
