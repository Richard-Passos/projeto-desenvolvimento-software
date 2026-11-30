from .root import Path


class PngPath(Path):
    def extension(self) -> str:
        return '.png'
