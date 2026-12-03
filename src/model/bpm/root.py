from utils.error import OutOfRangeError


class Bpm:
    """Represent a beats-per-minute value within an allowed range."""

    MIN: int = 20
    MAX: int = 300
    STEP: int = 10
    DEFAULT: int = 120

    def __init__(self, value: int = DEFAULT, step: int = STEP) -> None:
        """Initialize a BPM value.

        Raises:
            BpmOutOfRangeError: If the value is outside the allowed range.
        """
        if not self.in_range(value):
            raise BpmOutOfRangeError(value, self.MIN, self.MAX)

        self._value: int = value
        self._step: int = step

    def value(self) -> int:
        return self._value

    def increase(self) -> Bpm:
        """Increase BPM by one step, up to the maximum value."""
        return Bpm(min(self._value + self._step, self.MAX), self._step)

    def decrease(self) -> Bpm:
        """Decrease BPM by one step, down to the minimum value."""
        return Bpm(max(self._value - self._step, self.MIN), self._step)

    @classmethod
    def in_range(cls, value: int) -> bool:
        return cls.MIN <= value <= cls.MAX


class BpmOutOfRangeError(OutOfRangeError): ...
