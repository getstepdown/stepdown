"""Public exceptions used by Stepdown."""


class NotEnoughData(ValueError):
    """Compile needs a larger or more diverse log.

    Example:
        Catch `NotEnoughData` and collect more teacher examples.
    """


class Abstain(RuntimeError):
    """No local answer was accepted and no fallback was available.

    Example:
        Catch `Abstain` when using `load(path)` without a teacher.
    """

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


class ArtifactVersionError(ValueError):
    """An artifact is invalid, damaged, or incompatible.

    Example:
        Catch `ArtifactVersionError` and rebuild the artifact from logs.
    """
