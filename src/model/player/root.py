from typing import Protocol


class PlayerError(Exception): ...


class Player(Protocol):
    """Define how the application loads tracks and controls playback."""

    def load(self, path: str) -> None:
        """Load the track at the given path.

        Raises:
            PlayerError: If the player cannot load the track.
        """

    def play(self) -> None:
        """Start playback of the loaded track.

        Raises:
            PlayerError: If cannot play.
        """

    def pause(self) -> None:
        """Pause playback.

        Raises:
            PlayerError: If cannot pause.
        """

    def unpause(self) -> None:
        """Resume paused playback.

        Raises:
            PlayerError: If cannot resume.
        """

    def stop(self) -> None:
        """Stop playback.

        Raises:
            PlayerError: If cannot stop.
        """

    def position(self) -> float:
        """Return the playback position in seconds, or zero if no track is playing."""

    def busy(self) -> bool:
        """Return whether a track is actively playing."""
