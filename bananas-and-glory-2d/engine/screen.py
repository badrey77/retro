"""The window and everything that is drawn into it. One unit is a 64th of a tile, and y points up."""
from __future__ import annotations

import math
import os

import moderngl
import numpy as np
import pygame

from art.pen import TILE, Sprite

PAGE = 2048                   # pixels of a side of an atlas page
ROOM = 4                      # empty pixels between pictures

VERTEX = """#version 330
uniform vec4 view;            // middle, and units to clip space
in vec2 corner; in vec4 i_axes; in vec2 i_place; in vec4 i_uv; in float i_page; in vec4 i_tint; in vec4 i_wash;
out vec3 uv; out vec4 tint; out vec4 wash;
void main() {
    vec2 p = i_place + corner.x * i_axes.xz + corner.y * i_axes.yw;
    gl_Position = vec4((p - view.xy) * view.zw, 0.0, 1.0);
    uv = vec3(mix(i_uv.xy, i_uv.zw, vec2(corner.x, 1.0 - corner.y)), i_page); tint = i_tint; wash = i_wash;
}"""
# colours are multiplied by alpha; a tint with an alpha below 0 makes light that is added
FRAGMENT = """#version 330
uniform sampler2DArray pages; in vec3 uv; in vec4 tint; in vec4 wash; out vec4 pixel;
void main() {
    vec4 c = texture(pages, uv);
    c.rgb = mix(c.rgb, wash.rgb * c.a, wash.a) * tint.rgb * abs(tint.a);
    pixel = vec4(c.rgb, tint.a < 0.0 ? 0.0 : c.a * tint.a);
}"""
FLAT = "#version 330\nin vec2 at; out vec2 uv; void main() { uv = at; gl_Position = vec4(at * 2.0 - 1.0, 0.0, 1.0); }"
SKY = """#version 330
uniform vec3 high; uniform vec3 middle; uniform vec3 low; in vec2 uv; out vec4 pixel;
void main() { pixel = vec4(uv.y > 0.5 ? mix(middle, high, uv.y * 2.0 - 1.0) : mix(low, middle, uv.y * 2.0), 1.0); }"""
FINISH = """#version 330
uniform sampler2D picture; uniform float dim; in vec2 uv; out vec4 pixel;
void main() {
    vec3 c = texture(picture, uv).rgb; vec2 p = uv - 0.5;
    c *= 1.0 - 0.55 * dot(p, p);
    pixel = vec4(c * dim, 1.0);
}"""
PLAIN = "#version 330\nuniform sampler2D picture; in vec2 uv; out vec4 pixel; void main() { pixel = vec4(texture(picture, uv).rgb, 1.0); }"
LAYER = "#version 330\nuniform sampler2D picture; in vec2 uv; out vec4 pixel; void main() { pixel = texture(picture, vec2(uv.x, 1.0 - uv.y)); }"


class Screen:
    """Sprites are collected and drawn together, in the order of the calls."""

    FLOATS = 19
    _offscreen: moderngl.Context | None = None

    def __init__(self, size: tuple[int, int] = (1280, 720), title: str = "", rows: float = 13.5) -> None:
        """rows: how many tiles fit from the lower to the upper edge."""
        self.size, self.rows = size, rows
        self.is_hidden = os.environ.get("SDL_VIDEODRIVER") == "dummy"
        if self.is_hidden:
            pygame.display.set_mode((64, 64))
            Screen._offscreen = self.gl = Screen._offscreen or moderngl.create_context(standalone=True, require=330)
        else:
            for name, value in ((pygame.GL_CONTEXT_MAJOR_VERSION, 3), (pygame.GL_CONTEXT_MINOR_VERSION, 3), (pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)):
                pygame.display.gl_set_attribute(name, value)
            pygame.display.set_mode(size, pygame.OPENGL | pygame.DOUBLEBUF | pygame.RESIZABLE, vsync=0)      # some drivers hold vsync at 30; the loop in main.py keeps the pace
            pygame.display.set_caption(title)
            self.gl = moderngl.create_context(require=330)
        self.gl.gc_mode = "auto"
        self._program = self.gl.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        self._corners = self.gl.buffer(np.array((0, 0, 1, 0, 0, 1, 1, 1), "f4").tobytes())
        self._passes = {}
        for name, shader in (("sky", SKY), ("finish", FINISH), ("layer", LAYER), ("plain", PLAIN)):
            program = self.gl.program(vertex_shader=FLAT, fragment_shader=shader)
            self._passes[name] = program, self.gl.vertex_array(program, [(self._corners, "2f", "at")])
        self._room = 0
        self._reserve(2048)
        self._pages: list[np.ndarray] = []
        self._shelf = [0, 0, 0]                  # x, y and height of the row that is being filled
        self._spots: dict[int, tuple] = {}       # id of a picture -> page and corners
        self._kept: list[Sprite] = []            # so that no id is used twice
        self._is_packed = True
        self._rows: list[tuple] = []
        self._done: list[np.ndarray] = []
        self._view = (0.0, 0.0, 1.0, 1.0)
        self.canvas = pygame.Surface(size, pygame.SRCALPHA)
        self._canvas_texture = self.gl.texture(size, 4)
        self._canvas_texture.swizzle = "BGRA"
        self._frame = None
        self.dim = 1.0
        spot = np.ones((8, 8, 4), np.float32)
        self.white = Sprite(spot, None, 0, 0, 8)
        self.load([self.white])

    # --- pictures ---

    def load(self, sprites) -> None:
        """Put pictures on the card. Do it before the game begins; it takes a moment."""
        pictures = [(s, a) for s in sprites for a in (s.body, s.ink) if a is not None and id(a) not in self._spots]
        for sprite, a in sorted(pictures, key=lambda p: -p[1].shape[0]):
            h, w = a.shape[:2]
            if max(h, w) > PAGE - 3 * ROOM:
                raise ValueError(f"a picture of {w} x {h} pixels is larger than a page; bake it with a lower density")
            x, y, high = self._shelf
            x = max(x, ROOM)
            if x + w + ROOM > PAGE:
                x, y, high = ROOM, y + high + ROOM, 0
            if not self._pages or y + h + ROOM > PAGE:
                self._pages.append(np.zeros((PAGE, PAGE, 4), np.uint8))
                x, y, high = ROOM, ROOM, 0
            page = self._pages[-1]
            pixels = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
            page[y:y + h, x:x + w] = pixels
            if sprite.is_seamless:               # repeat the last pixels outside, or there would be fine lines between neighbours
                k = ROOM // 2
                page[y - k:y + h + k, x - k:x + w + k] = np.pad(pixels, ((k, k), (k, k), (0, 0)), "edge")
            self._spots[id(a)] = len(self._pages) - 1, x / PAGE, y / PAGE, (x + w) / PAGE, (y + h) / PAGE
            self._shelf = [x + w + ROOM, y, max(high, h)]
            self._kept.append(sprite)
            self._is_packed = False

    def _pack(self) -> None:
        self._texture = self.gl.texture_array((PAGE, PAGE, len(self._pages)), 4, np.stack(self._pages).tobytes())
        self._texture.build_mipmaps(max_level=4)
        self._texture.filter = moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR
        self._texture.repeat_x = self._texture.repeat_y = False
        self._is_packed = True

    # --- frames ---

    def _fit(self) -> None:
        window = self.size if self.is_hidden else pygame.display.get_window_size()
        k = min(window[0] / self.size[0], window[1] / self.size[1])
        size = max(16, int(self.size[0] * k)), max(16, int(self.size[1] * k))
        self._viewport = (window[0] - size[0]) // 2, (window[1] - size[1]) // 2, *size
        if self._frame is None or self._frame.size != size:
            self._picture = self.gl.texture(size, 4)
            self._frame = self.gl.framebuffer([self._picture])
            self._last = self.gl.framebuffer([self.gl.texture(size, 4)])
            self._shade_picture = self.gl.texture((size[0] // 4 + 1, size[1] // 4 + 1), 4)
            self._shade = self.gl.framebuffer([self._shade_picture])

    def begin(self, has_pictures: bool = True) -> None:
        """has_pictures: False while they are still being made; then only the canvas can be used."""
        self._fit()
        if has_pictures and not self._is_packed:
            self._pack()
        self._frame.use()
        self._frame.clear(0, 0, 0, 1)
        self.canvas.fill((0, 0, 0, 0))
        self.dim = 1.0

    def sky(self, high, middle, low) -> None:
        self.flush()
        program, quad = self._passes["sky"]
        program["high"], program["middle"], program["low"] = (tuple(c / 255 for c in color) for color in (high, middle, low))
        self.gl.disable(moderngl.BLEND)
        quad.render(moderngl.TRIANGLE_STRIP)

    def darken(self, rest, draw) -> None:
        """Night falls over everything drawn so far. rest: the colour that is left, 0 to 1. draw: draws the lights, with a negative alpha."""
        self.flush()
        self._shade.use()
        self._shade.clear(*rest, 1)
        draw()
        self.flush()
        self._frame.use()
        self.gl.enable_only(moderngl.BLEND)
        self.gl.blend_func = moderngl.ZERO, moderngl.SRC_COLOR
        self._shade_picture.use(0)
        self._passes["plain"][1].render(moderngl.TRIANGLE_STRIP)

    def look(self, x: float, y: float, zoom: float = 1.0) -> None:
        """Which place (in units) is in the middle of the screen, for everything that is drawn next."""
        self.flush()
        high = 2 / (self.rows * TILE) * zoom
        self._view = x, y, high * self.size[1] / self.size[0], high

    @property
    def span(self) -> tuple[float, float]:
        """How many units can be seen, at a zoom of 1."""
        return self.rows * TILE * self.size[0] / self.size[1], self.rows * TILE

    def project(self, x: float, y: float) -> tuple[float, float]:
        """From units to the canvas."""
        vx, vy, kx, ky = self._view
        return ((x - vx) * kx + 1) * self.size[0] / 2, (1 - (y - vy) * ky) * self.size[1] / 2

    # --- drawing ---

    def sprite(self, sprite: Sprite, x: float, y: float, size: float = 1.0, turn: float = 0.0, flip: bool = False, tint=(1, 1, 1, 1), wash=(0, 0, 0, 0), stretch: float = 1.0) -> None:
        """tint multiplies, with an alpha below 0 it is added as light; wash covers with a colour, as fog does."""
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        w, h = (-size if flip else size) / stretch, size * stretch
        axes = c * w, -s * h, s * w, c * h, x, y
        if sprite.ink is not None:
            self.placed(sprite, axes, True, tint, wash)
        self.placed(sprite, axes, False, tint, wash)

    def placed(self, sprite: Sprite, axes, is_ink: bool = False, tint=(1, 1, 1, 1), wash=(0, 0, 0, 0)) -> None:
        picture = sprite.ink if is_ink else sprite.body
        if picture is None:
            return
        a, b, c, d, x, y = axes
        (w, h), x0, y0 = sprite.size, sprite.x, sprite.y
        page, *corners = self._spots[id(picture)]
        self._rows.append((a * w, b * h, c * w, d * h, a * x0 + b * y0 + x, c * x0 + d * y0 + y, *corners, page, *tint, *wash))

    def rect(self, x0: float, y0: float, x1: float, y1: float, color, opacity: float = 1.0) -> None:
        page, u0, v0, u1, v1 = self._spots[id(self.white.body)]
        u, v = (u0 + u1) / 2, (v0 + v1) / 2
        self._rows.append((x1 - x0, 0, 0, y1 - y0, x0, y0, u, v, u, v, page, color[0] / 255, color[1] / 255, color[2] / 255, opacity, 0, 0, 0, 0))

    def record(self, draw) -> np.ndarray:
        """What draw() draws, as rows sorted from left to right, for things that never move."""
        kept, self._rows = self._rows, []
        draw()
        rows = np.array(self._rows, "f4").reshape(-1, self.FLOATS)
        self._rows = kept
        return rows[np.argsort(rows[:, 4], kind="stable")]

    def replay(self, rows: np.ndarray, room: float = 400) -> None:
        """Draw the recorded things that can be seen."""
        half = 1 / self._view[2] + room
        a, b = np.searchsorted(rows[:, 4], (self._view[0] - half, self._view[0] + half))
        if self._rows:
            self._done.append(np.array(self._rows, "f4"))
            self._rows.clear()
        self._done.append(rows[a:b])

    def _reserve(self, count: int) -> None:
        self._room = count
        self._buffer = self.gl.buffer(reserve=count * self.FLOATS * 4, dynamic=True)
        self._array = self.gl.vertex_array(self._program, [(self._corners, "2f", "corner"),
                                                           (self._buffer, "4f 2f 4f 1f 4f 4f/i", "i_axes", "i_place", "i_uv", "i_page", "i_tint", "i_wash")])

    def flush(self) -> None:
        if self._rows:
            self._done.append(np.array(self._rows, "f4"))
            self._rows.clear()
        if not self._done:
            return
        data = np.concatenate(self._done)
        self._done.clear()
        if not len(data):
            return
        if len(data) > self._room:
            self._reserve(len(data) * 2)
        self._buffer.write(data.tobytes())
        self._program["view"] = self._view
        self._texture.use(0)
        self.gl.enable_only(moderngl.BLEND)
        self.gl.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
        self._array.render(moderngl.TRIANGLE_STRIP, vertices=4, instances=len(data))

    def end(self) -> None:
        self.flush()
        self._last.use()
        self.gl.disable(moderngl.BLEND)
        program, quad = self._passes["finish"]
        program["dim"] = self.dim
        self._picture.use(0)
        quad.render(moderngl.TRIANGLE_STRIP)
        self._canvas_texture.write(self.canvas.get_buffer().raw)
        self._canvas_texture.use(0)
        self.gl.enable_only(moderngl.BLEND)
        self.gl.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        self._passes["layer"][1].render(moderngl.TRIANGLE_STRIP)
        if not self.is_hidden:
            window = self.gl.screen
            window.use()
            window.clear(0, 0, 0, 1)
            self.gl.viewport = self._viewport                # with black bars, if the window has other proportions
            self.gl.disable(moderngl.BLEND)
            self._last.color_attachments[0].use(0)
            self._passes["plain"][1].render(moderngl.TRIANGLE_STRIP)
            pygame.display.flip()

    def snapshot(self) -> pygame.Surface:
        w, h = self._last.size
        return pygame.transform.flip(pygame.image.frombytes(self._last.read(components=3, alignment=1), (w, h), "RGB"), False, True)
