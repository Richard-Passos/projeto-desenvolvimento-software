from __future__ import annotations

import importlib
import math
import os
import sys
import threading
import time
from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

if TYPE_CHECKING:
    from model.playback import EventoMusical


class _Synth(Protocol):
    def start(self, driver: str | None = None) -> None: ...
    def sfload(self, filename: str) -> int: ...
    def program_change(self, channel: int, program: int) -> None: ...
    def noteon(self, channel: int, key: int, velocity: int) -> None: ...
    def noteoff(self, channel: int, key: int) -> None: ...
    def delete(self) -> None: ...


class FluidSynthEventPlayer:
    def __init__(
        self,
        soundfont_path: str | Path,
        *,
        native_library_directory: str | Path | None = None,
        driver: str | None = None,
        synthesizer: _Synth | None = None,
    ) -> None:
        self._soundfont_path = Path(soundfont_path)
        if not self._soundfont_path.is_file():
            raise FileNotFoundError(
                f"FluidSynth SoundFont not found: {self._soundfont_path}"
            )

        self._dll_directory: Any = None
        self._synth = (
            self._create_synth(native_library_directory)
            if synthesizer is None
            else synthesizer
        )
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._active_notes: dict[tuple[int, int], int] = {}
        self._closed = False
        self._start_perf: float | None = None
        self._paused_position: float = 0.0

        try:
            effective_driver = (
                self.default_driver()
                if driver is None and synthesizer is None
                else driver
            )
            if effective_driver is None:
                self._synth.start()
            else:
                self._synth.start(driver=effective_driver)
            soundfont_id = self._synth.sfload(str(self._soundfont_path))
        except (OSError, RuntimeError) as error:
            self._synth.delete()
            self._close_dll_directory()
            raise RuntimeError(
                "Could not initialize FluidSynth or load its SoundFont."
            ) from error

        if not isinstance(soundfont_id, int) or soundfont_id < 0:
            self._synth.delete()
            self._close_dll_directory()
            raise RuntimeError(
                f"FluidSynth rejected the SoundFont: {self._soundfont_path}"
            )

    def play(self, events: Iterable[EventoMusical]) -> threading.Thread:
        self._ensure_open()
        sequence = tuple(events)
        self._validate_events(sequence)

        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                if self._pause_event.is_set():
                    self.resume()
                return self._thread

            self._stop_event.clear()
            self._pause_event.clear()
            self._paused_position = 0.0
            self._start_perf = time.perf_counter()
            self._thread = threading.Thread(
                target=self._run,
                args=(sequence,),
                name="fluidsynth-event-playback",
                daemon=True,
            )
            self._thread.start()
            return self._thread

    def pause(self) -> None:
        self._ensure_open()
        with self._lock:
            if (
                self._thread is None
                or not self._thread.is_alive()
                or self._pause_event.is_set()
            ):
                return
            if self._start_perf is not None:
                self._paused_position = max(0.0, time.perf_counter() - self._start_perf)
            self._pause_event.set()
            self._silence_active(preserve=True)

    def resume(self) -> None:
        self._ensure_open()
        with self._lock:
            if not self._pause_event.is_set():
                return
            for (channel, pitch), volume in self._active_notes.items():
                self._synth.noteon(channel, pitch, volume)
            self._start_perf = time.perf_counter() - self._paused_position
            self._pause_event.clear()

    def stop(self) -> None:
        if self._closed:
            return
        with self._lock:
            thread = self._thread
            self._stop_event.set()
            self._pause_event.clear()

        if thread is not None and thread is not threading.current_thread():
            thread.join()

        with self._lock:
            self._silence_active()
            self._thread = None
            self._start_perf = None
            self._paused_position = 0.0
            self._stop_event.clear()

    def position(self) -> float:
        with self._lock:
            if self._pause_event.is_set():
                return self._paused_position
            if (
                self._thread is None
                or not self._thread.is_alive()
                or self._start_perf is None
            ):
                return 0.0
            return max(0.0, time.perf_counter() - self._start_perf)

    def playing(self) -> bool:
        with self._lock:
            return (
                self._thread is not None
                and self._thread.is_alive()
                and not self._pause_event.is_set()
            )

    def paused(self) -> bool:
        with self._lock:
            return (
                self._thread is not None
                and self._thread.is_alive()
                and self._pause_event.is_set()
            )

    def close(self) -> None:
        if self._closed:
            return
        self.stop()
        self._synth.delete()
        self._close_dll_directory()
        self._closed = True

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError("FluidSynth event player is closed.")

    def _close_dll_directory(self) -> None:
        if self._dll_directory is not None:
            self._dll_directory.close()
            self._dll_directory = None

    @staticmethod
    def default_driver() -> str | None:
        if env_driver := os.environ.get("FLUIDSYNTH_DRIVER"):
            return env_driver
        if sys.platform == "win32":
            return "dsound"
        return None

    def _run(self, events: tuple[EventoMusical, ...]) -> None:
        for event in events:
            while True:
                if self._stop_event.is_set():
                    break
                if self._pause_event.is_set():
                    if self._stop_event.wait(0.02):
                        break
                    continue

                with self._lock:
                    start_time = (
                        time.perf_counter()
                        if self._start_perf is None
                        else self._start_perf
                    )
                delay = event.tempo_em_segundos - (
                    time.perf_counter() - start_time
                )
                if delay > 0:
                    self._wait_delay(delay)
                    continue

                with self._lock:
                    if self._stop_event.is_set():
                        break
                    if self._pause_event.is_set():
                        continue
                    self._dispatch(event)
                break

            if self._stop_event.is_set():
                break

        with self._lock:
            self._silence_active()
            self._start_perf = None
            self._paused_position = 0.0

    def _wait_delay(self, delay: float) -> None:
        if delay > 0.016:
            self._stop_event.wait(min(delay - 0.012, 0.04))
        elif delay > 0.0015:
            time.sleep(0.0005)
        else:
            time.sleep(0)

    def _dispatch(self, event: EventoMusical) -> None:
        from model.playback import TipoEventoMusical

        if event.tipo == TipoEventoMusical.DEFINIR_INSTRUMENTO.value:
            if event.id_midi is None:
                raise ValueError("Instrument event is missing its MIDI program.")
            self._synth.program_change(event.canal, event.id_midi)
        elif event.tipo == TipoEventoMusical.TOCAR_NOTA.value:
            if event.nota_midi is None:
                raise ValueError("Note-on event is missing its MIDI pitch.")
            self._synth.noteon(event.canal, event.nota_midi, event.volume)
            self._active_notes[(event.canal, event.nota_midi)] = event.volume
        else:
            if event.nota_midi is None:
                raise ValueError("Note-off event is missing its MIDI pitch.")
            self._synth.noteoff(event.canal, event.nota_midi)
            self._active_notes.pop((event.canal, event.nota_midi), None)

    def _silence_active(self, preserve: bool = False) -> None:
        for channel, pitch in tuple(self._active_notes):
            self._synth.noteoff(channel, pitch)
        if not preserve:
            self._active_notes.clear()

    @staticmethod
    def _validate_events(events: tuple[EventoMusical, ...]) -> None:
        from model.playback import TipoEventoMusical

        previous_time = -1.0
        valid_types = {event.value for event in TipoEventoMusical}
        for event in events:
            if (
                not math.isfinite(event.tempo_em_segundos)
                or event.tempo_em_segundos < 0
            ):
                raise ValueError('Event times must be finite and non-negative.')
            if event.tempo_em_segundos < previous_time:
                raise ValueError('FluidSynth events must be ordered by time.')
            if event.tipo not in valid_types:
                raise ValueError(f'Unknown FluidSynth event type: {event.tipo}')
            if event.canal not in range(4):
                raise ValueError('FluidSynth channel must be between 0 and 3.')
            if event.nota_midi is not None and event.nota_midi not in range(128):
                raise ValueError('MIDI pitch must be between 0 and 127.')
            if event.id_midi is not None and event.id_midi not in range(128):
                raise ValueError('MIDI program must be between 0 and 127.')
            if event.volume not in range(128):
                raise ValueError('MIDI volume must be between 0 and 127.')
            if (
                event.tipo == TipoEventoMusical.DEFINIR_INSTRUMENTO.value
                and event.id_midi is None
            ):
                raise ValueError('Instrument event is missing its MIDI program.')
            if (
                event.tipo != TipoEventoMusical.DEFINIR_INSTRUMENTO.value
                and event.nota_midi is None
            ):
                raise ValueError('Note event is missing its MIDI pitch.')
            previous_time = event.tempo_em_segundos

    def _create_synth(
        self, native_library_directory: str | Path | None
    ) -> _Synth:
        old_path = os.environ.get("PATH")
        if native_library_directory is not None:
            directory = Path(native_library_directory)
            if not directory.is_dir():
                raise FileNotFoundError(
                    f"FluidSynth library directory not found: {directory}"
                )
            if not sys.platform.startswith("win"):
                raise ValueError(
                    "native_library_directory is supported only on Windows; "
                    "configure the system library path on other platforms."
                )
            self._dll_directory = os.add_dll_directory(str(directory))
            os.environ["PATH"] = f"{directory}{os.pathsep}{old_path or ''}"

        try:
            module = importlib.import_module("fluidsynth")
            return module.Synth()
        except (ImportError, OSError, RuntimeError) as error:
            self._close_dll_directory()
            raise RuntimeError(
                "FluidSynth is unavailable. Install pyfluidsynth and make the "
                "native FluidSynth library discoverable to the operating system."
            ) from error
        finally:
            if native_library_directory is not None:
                if old_path is None:
                    os.environ.pop("PATH", None)
                else:
                    os.environ["PATH"] = old_path
