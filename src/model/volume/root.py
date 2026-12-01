from utils.error import OutOfRangeError


class Volume:
    """Represent a MIDI volume value within the allowed range."""

    MIN: int = 0
    MAX: int = 127

    def __init__(self, value: int) -> None:
        """Create a volume with the given value.

        Raises:
            VolumeOutOfRangeError: If the value is outside the allowed range.
        """
        if not self.in_range(value):
            raise VolumeOutOfRangeError(value, self.MIN, self.MAX)

        self._value = value

    def value(self) -> int:
        return self._value

    def increase(self) -> Volume:
        """Increase volume by one unit, up to the maximum value."""
        return Volume(min(self._value + 1, self.MAX))

    def decrease(self) -> Volume:
        """Decrease volume by one unit, down to the minimum value."""
        return Volume(max(self._value - 1, self.MIN))

    def double(self) -> Volume:
        """Double the volume, up to the maximum value."""
        return Volume(min(self._value * 2, self.MAX))

    def halve(self) -> Volume:
        """Halve the volume, down to the minimum value."""
        return Volume(max(self._value // 2, self.MIN))

    @classmethod
    def in_range(cls, value: int) -> bool:
        return cls.MIN <= value <= cls.MAX


class VolumeOutOfRangeError(OutOfRangeError): ...
