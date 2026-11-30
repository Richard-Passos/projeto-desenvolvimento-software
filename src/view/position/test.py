import unittest

from .root import Position


# IA Code
class TestPosition(unittest.TestCase):
    def test_returns_provided_coordinates(self) -> None:
        position = Position(10, 20)
        self.assertEqual(position.x(), 10)
        self.assertEqual(position.y(), 20)

    def test_accepts_zero_and_negative_coordinates(self) -> None:
        position = Position(0, -5)
        self.assertEqual(position.x(), 0)
        self.assertEqual(position.y(), -5)


if __name__ == '__main__':
    unittest.main()
