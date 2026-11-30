from collections.abc import Callable

from PIL import Image, ImageTk

from model.path import PngPath
from utils.alignment import Alignment
from utils.cursor import Cursor
from utils.event import Event
from view.bound import Bounds
from view.label import Label
from view.layout import Layout
from view.position import Position

type PointerHandler = Callable[[Position], None]


class Canvas:
    _BACKGROUND = Bounds(0, 0, 1920, 1080)

    def __init__(self, layout: Layout) -> None:
        self._layout = layout
        self._canvas = layout.canvas()
        self._background_id: int | None = None

    def bind(self, event: Event, handler: PointerHandler) -> None:
        self._canvas.bind(
            event,
            lambda ev: handler(self._layout.artwork_position(ev.x, ev.y)),
        )

    def cursor(self, cursor: Cursor) -> None:
        self._canvas.configure(cursor=cursor)

    def label(self, position: Position, label: Label) -> int:
        x, y = self._layout.point(position)

        return self._canvas.create_text(
            x,
            y,
            text=label.text(),
            fill=label.color(),
            font=(label.font(), -label.size()),
        )

    def box(self, bounds: Bounds, color: str) -> int:
        x, y, width, height = self._layout.box(bounds)

        return self._canvas.create_rectangle(
            x,
            y,
            width,
            height,
            fill=color,
            outline='',
        )

    def remove(self, id: int) -> None:
        return self._canvas.delete(id)

    def background(self, path: PngPath) -> bool:
        photo = self._load_background(path)
        if photo is None:
            return False

        self._place_background(photo)
        self._background_photo = photo
        return True

    def _load_background(self, path: PngPath) -> ImageTk.PhotoImage | None:
        _, _, width, height = self._layout.box(self._BACKGROUND)

        try:
            with Image.open(path.full()) as image:
                resized = image.resize((width, height), Image.Resampling.LANCZOS)
                return ImageTk.PhotoImage(image=resized, master=self._canvas)
        except OSError:
            return None

    def _place_background(self, photo: ImageTk.PhotoImage) -> None:
        left, top, _, _ = self._layout.box(self._BACKGROUND)

        if self._background_id is None:
            self._background_id = self._canvas.create_image(
                left,
                top,
                anchor=Alignment.TOP_LEFT,
                image=photo,
            )
            self._canvas.tag_lower(self._background_id)
        else:
            self._canvas.itemconfigure(self._background_id, image=photo)
