class Position:
    """Defines x and y in canvas coordinates."""

    def __init__(self, x: float, y: float) -> None:
        self._coordinates = (x, y)

    def x(self) -> float:
        return self._coordinates[0]

    def y(self) -> float:
        return self._coordinates[1]

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Position):
            return False

        return self._coordinates == other._coordinates
