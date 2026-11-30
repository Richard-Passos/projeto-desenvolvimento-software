from utils.error import Error
from view.position import Position

type Coordinates = tuple[float, float, float, float]


class Bounds:
    """Defines a rectangular hitbox in canvas coordinates."""

    def __init__(self, x: float, y: float, right: float, bottom: float) -> None:
        self._coordinates: Coordinates = (x, y, right, bottom)

        if min(self._coordinates) < 0:
            raise NegativeCoordinateError(self._coordinates)

        if right <= x or bottom <= y:
            raise InvalidBoundsSizeError(self._coordinates)

    def x(self) -> float:
        return self._coordinates[0]

    def y(self) -> float:
        return self._coordinates[1]

    def right(self) -> float:
        return self._coordinates[2]

    def bottom(self) -> float:
        return self._coordinates[3]

    def width(self) -> float:
        return self.x() + self.right()

    def height(self) -> float:
        return self.y() + self.bottom()

    def coordinates(self) -> Coordinates:
        return self._coordinates

    def contains(self, position: Position) -> bool:
        x, y, right, bottom = self._coordinates
        return x <= position.x() < right and y <= position.y() < bottom

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Bounds):
            return False

        return self._coordinates == other._coordinates

    def __hash__(self) -> int:
        return hash(self._coordinates)


class NegativeCoordinateError(Error[Coordinates]): ...


class InvalidBoundsSizeError(Error[Coordinates]): ...
