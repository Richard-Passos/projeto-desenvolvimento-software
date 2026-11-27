from typing import Protocol


class View(Protocol): ...


# TODO tests
class AppController:
    def __init__(self, view: View) -> None:
        self._view = view
