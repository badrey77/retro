"""The graphics card: shaders, meshes with instances, the glow of bright things, and the flat layer with menus."""
from __future__ import annotations

import math
import os
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

import moderngl
import numpy as np
import pygame
from pygame import Surface

from ..config import DisplayConfig
from .mesh import MeshBuilder

LAMPS = 10

SOLID = ("""#version 330
uniform mat4 view;
in vec3 in_position; in vec3 in_normal; in vec3 in_color; in vec3 in_look;
in vec3 i_forward; in vec3 i_up; in vec3 i_right; in vec3 i_place; in vec4 i_tint;
out vec3 place; out vec3 facing; out vec3 base; out vec3 look; out float alpha;
void main() {
    place = i_place + in_position.x * i_forward + in_position.y * i_up + in_position.z * i_right;
    // divided by the squared length, so that flattened shapes are lit correctly
    facing = in_normal.x * i_forward / dot(i_forward, i_forward) + in_normal.y * i_up / dot(i_up, i_up) + in_normal.z * i_right / dot(i_right, i_right);
    base = in_color * mix(vec3(1.0), i_tint.rgb, in_look.x);
    look = in_look; alpha = i_tint.a;
    gl_Position = view * vec4(place, 1.0);
}""", """#version 330
uniform vec3 eye; uniform vec3 ambient; uniform vec3 haze; uniform float haze_reach;
uniform vec4 lamps[%d]; uniform vec3 lamp_colors[%d];
in vec3 place; in vec3 facing; in vec3 base; in vec3 look; in float alpha; out vec4 pixel;
void main() {
    vec3 to_eye = normalize(eye - place), n = normalize(facing);
    if (dot(n, to_eye) < 0.0) n = -n;
    vec3 soft = ambient * (0.75 + 0.25 * n.y), hard = vec3(0.0);
    for (int i = 0; i < %d; i++) {
        vec3 to = lamps[i].xyz - place; float far = length(to); to /= far;
        float near = 1.0 / (1.0 + far * far / (lamps[i].w * lamps[i].w));
        soft += lamp_colors[i] * near * (0.12 + 0.88 * max(dot(n, to), 0.0));
        hard += lamp_colors[i] * near * pow(max(dot(n, normalize(to + to_eye)), 0.0), 48.0);
    }
    vec3 lit = base * soft + hard * look.z * (0.4 + base);
    vec3 color = mix(lit, base * 1.0, look.y);
    float t = (1.0 - exp(-distance(place, eye) / haze_reach)) * (1.0 - look.y);
    pixel = vec4(mix(color, haze, t), alpha);
}""" % (LAMPS, LAMPS, LAMPS))

FLAT = """#version 330
in vec2 in_at; out vec2 at;
void main() { at = in_at; gl_Position = vec4(in_at * 2.0 - 1.0, 0.0, 1.0); }"""

BRIGHT = """#version 330
uniform sampler2D picture; in vec2 at; out vec4 pixel;
void main() {
    vec3 c = min(texture(picture, at).rgb, vec3(4.0));
    pixel = vec4(c * smoothstep(0.62, 1.25, max(c.r, max(c.g, c.b))), 1.0);
}"""

BLUR = """#version 330
uniform sampler2D picture; uniform vec2 way; in vec2 at; out vec4 pixel;
void main() {
    vec3 sum = texture(picture, at).rgb * 0.2270;
    sum += (texture(picture, at + way * 1.385).rgb + texture(picture, at - way * 1.385).rgb) * 0.3162;
    sum += (texture(picture, at + way * 3.231).rgb + texture(picture, at - way * 3.231).rgb) * 0.0703;
    pixel = vec4(sum, 1.0);
}"""

FINISH = """#version 330
uniform sampler2D picture; uniform sampler2D near; uniform sampler2D wide; uniform float flash; uniform float dim; in vec2 at; out vec4 pixel;
void main() {
    vec3 c = texture(picture, at).rgb + 0.55 * texture(near, at).rgb + 0.75 * texture(wide, at).rgb;
    c = c * (1.0 + 0.6 * flash) * dim;
    c = c * (1.0 + c * 0.06) / (1.0 + c * 0.36);
    vec2 p = at - 0.5;
    pixel = vec4(c * (1.0 - 0.75 * dot(p, p)), 1.0);
}"""

LAYER = """#version 330
uniform sampler2D picture; in vec2 at; out vec4 pixel;
void main() { pixel = texture(picture, vec2(at.x, 1.0 - at.y)); }"""

COPY = """#version 330
uniform sampler2D picture; in vec2 at; out vec4 pixel;
void main() { pixel = vec4(texture(picture, at).rgb, 1.0); }"""

WIPE = "#version 330\nin vec2 at; out vec4 pixel; void main() { pixel = vec4(at * 0.0, 0.0, 0.0); }"      # only the depth


def unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    return v / math.sqrt(v @ v)


@dataclass(frozen=True)
class Eye:
    """Where the camera is and how it is turned."""
    place: Sequence[float]
    target: Sequence[float]
    fov: float = 60.0    # degrees, from top to bottom
    roll: float = 0.0

    NEAR, FAR = 0.08, 120.0

    def axes(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Forward, right and up."""
        forward = unit(np.subtract(self.target, self.place))
        right = unit(np.cross(forward, (math.sin(self.roll), math.cos(self.roll), 0)))
        return forward, right, np.cross(right, forward)

    def matrix(self, aspect: float) -> np.ndarray:
        f, r, u = self.axes()
        e, zoom = np.asarray(self.place, float), 1 / math.tan(math.radians(self.fov) / 2)
        a, b = (self.FAR + self.NEAR) / (self.NEAR - self.FAR), 2 * self.FAR * self.NEAR / (self.NEAR - self.FAR)
        return np.array([[*(r * zoom / aspect), -(r @ e) * zoom / aspect], [*(u * zoom), -(u @ e) * zoom],
                         [*(-f * a), (f @ e) * a + b], [*f, -(f @ e)]])


class Mesh:
    """A shape on the graphics card that can be drawn many times in one go."""

    INSTANCE = 16

    def __init__(self, stage: "Stage", builder: MeshBuilder) -> None:
        data = builder.data
        self._stage, self._count = stage, len(data)
        self._shape = stage.gl.buffer(data.tobytes())
        self._room = 0
        self._array = None

    def draw(self, instances) -> None:
        """16 numbers for each copy, as made by placed()."""
        data = np.asarray(instances, "f4").reshape(-1, self.INSTANCE)
        if not len(data):
            return
        if len(data) > self._room:
            self._room = max(len(data), self._room * 2)
            self._buffer = self._stage.gl.buffer(reserve=self._room * self.INSTANCE * 4, dynamic=True)
            self._array = self._stage.gl.vertex_array(self._stage.solid, [
                (self._shape, "3f 3f 3f 3f", "in_position", "in_normal", "in_color", "in_look"),
                (self._buffer, "3f 3f 3f 3f 4f/i", "i_forward", "i_up", "i_right", "i_place", "i_tint")])
        self._buffer.write(data.tobytes())
        self._array.render(vertices=self._count, instances=len(data))


def placed(place, size=1.0, color=(255, 255, 255), opacity: float = 1.0) -> tuple:
    """Upright. size: one number, or one for each axis."""
    x, y, z = size if isinstance(size, tuple) else (size, size, size)
    return (x, 0, 0, 0, y, 0, 0, 0, z, *place, color[0] / 255, color[1] / 255, color[2] / 255, opacity)


def turned(place, up, size=1.0, color=(255, 255, 255), opacity: float = 1.0) -> tuple:
    """With its y axis along up."""
    x, y, z = size if isinstance(size, tuple) else (size, size, size)
    ux, uy, uz = up
    long = math.sqrt(ux * ux + uy * uy + uz * uz) or 1.0
    ux, uy, uz = ux / long, uy / long, uz / long
    # the right side: up x (some direction that is not up)
    if abs(uz) < 0.9:
        rx, ry, rz = uy, -ux, 0.0
        if abs(rx) + abs(ry) < 1e-6:
            rx, ry, rz = 1.0, 0.0, 0.0
    else:
        rx, ry, rz = 0.0, uz, -uy
    long = math.sqrt(rx * rx + ry * ry + rz * rz)
    rx, ry, rz = rx / long, ry / long, rz / long
    fx, fy, fz = uy * rz - uz * ry, uz * rx - ux * rz, ux * ry - uy * rx
    return (fx * x, fy * x, fz * x, ux * y, uy * y, uz * y, rx * z, ry * z, rz * z, *place, color[0] / 255, color[1] / 255, color[2] / 255, opacity)


def rod(a, b, radius: float, color=(255, 255, 255), opacity: float = 1.0) -> tuple:
    """For a shape of length and radius one: from one point to another."""
    way = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    return turned(a, way, (radius, math.sqrt(way[0] ** 2 + way[1] ** 2 + way[2] ** 2), radius), color, opacity)


class Stage:
    """Owns the window. What is drawn on the canvas appears on top of the world."""

    SAMPLES = 4
    _offscreen: moderngl.Context | None = None    # shared by all stages without a window

    def __init__(self, display: DisplayConfig) -> None:
        self.size = display.size
        self._is_hidden = os.environ.get("SDL_VIDEODRIVER") == "dummy"    # tests and the build script
        if self._is_hidden:
            pygame.display.set_mode(display.size)
            Stage._offscreen = self.gl = Stage._offscreen or moderngl.create_context(standalone=True, require=330)
        else:
            for attribute, value in ((pygame.GL_CONTEXT_MAJOR_VERSION, 3), (pygame.GL_CONTEXT_MINOR_VERSION, 3),
                                     (pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)):
                pygame.display.gl_set_attribute(attribute, value)
            pygame.display.set_mode(display.size, pygame.OPENGL | pygame.DOUBLEBUF | pygame.RESIZABLE, vsync=1)
            self.gl = moderngl.create_context(require=330)
        self.gl.gc_mode = "auto"
        self.solid = self.gl.program(vertex_shader=SOLID[0], fragment_shader=SOLID[1])
        square = self.gl.buffer(np.array((0, 0, 1, 0, 0, 1, 1, 1), "f4").tobytes())
        self._passes = {}
        for name, shader in (("bright", BRIGHT), ("blur", BLUR), ("finish", FINISH), ("layer", LAYER), ("copy", COPY), ("wipe", WIPE)):
            program = self.gl.program(vertex_shader=FLAT.replace("0.0, 1.0)", "1.0, 1.0)"), fragment_shader=shader)
            self._passes[name] = program, self.gl.vertex_array(program, [(square, "2f", "in_at")])
        for i, name in enumerate(("picture", "near", "wide")):
            self._passes["finish"][0][name] = i
        self.canvas = Surface(display.size, pygame.SRCALPHA)
        self._canvas_texture = self.gl.texture(display.size, 4)
        self._canvas_texture.swizzle = "BGRA"
        self.flash, self.dim = 0.0, 1.0
        self._frame = None
        self._fit()

    # --- frames ---

    def _fit(self) -> None:
        """The world is drawn as sharp as the window allows, always in the same proportions."""
        window = self.size if self._is_hidden else pygame.display.get_window_size()
        factor = min(window[0] / self.size[0], window[1] / self.size[1])
        size = max(16, int(self.size[0] * factor)), max(16, int(self.size[1] * factor))
        self._viewport = (window[0] - size[0]) // 2, (window[1] - size[1]) // 2, *size
        self._window = window
        if self._frame and self._frame.size == size:
            return
        self._frame = self.gl.framebuffer([self.gl.renderbuffer(size, 4, samples=self.SAMPLES, dtype="f2")], self.gl.depth_renderbuffer(size, samples=self.SAMPLES))
        self._resolved = self._target(size, "f2")
        self._flat = self._target(size, "f1")
        self._small = [self._target((max(4, size[0] // d), max(4, size[1] // d)), "f2") for d in (4, 4, 12, 12)]

    def _target(self, size: tuple[int, int], kind: str) -> moderngl.Framebuffer:
        texture = self.gl.texture(size, 4, dtype=kind)
        texture.repeat_x = texture.repeat_y = False
        return self.gl.framebuffer([texture])

    def begin(self) -> None:
        if not self._is_hidden and pygame.display.get_window_size() != self._window:
            self._fit()
        self._frame.use()
        self._frame.depth_mask = True    # otherwise clearing would leave the old depth
        self._frame.clear(0.004, 0.004, 0.010, 1)
        self.canvas.fill((0, 0, 0, 0))
        self.flash, self.dim = 0.0, 1.0

    def _run(self, name: str, source: moderngl.Framebuffer, target: moderngl.Framebuffer, **values) -> None:
        program, quad = self._passes[name]
        for key, value in values.items():
            program[key] = value
        target.use()
        source.color_attachments[0].use(0)
        quad.render(moderngl.TRIANGLE_STRIP)

    def end(self) -> None:
        """Let bright things glow, put the canvas on top and show the result."""
        gl = self.gl
        gl.copy_framebuffer(self._resolved, self._frame)
        gl.enable_only(moderngl.NOTHING)
        near, spare, wide, wide_spare = self._small
        self._run("bright", self._resolved, near)
        for target, other, rounds in ((near, spare, 2), (wide, wide_spare, 2)):
            if target is wide:
                self._run("copy", near, wide)
            for _ in range(rounds):
                self._run("blur", target, other, way=(1 / target.size[0], 0))
                self._run("blur", other, target, way=(0, 1 / target.size[1]))
        near.color_attachments[0].use(1)
        wide.color_attachments[0].use(2)
        self._run("finish", self._resolved, self._flat, flash=self.flash, dim=self.dim)
        gl.enable_only(moderngl.BLEND)
        gl.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        self._canvas_texture.write(self.canvas.get_view("0"))
        self._canvas_texture.use(0)
        self._passes["layer"][1].render(moderngl.TRIANGLE_STRIP)
        if not self._is_hidden:
            gl.enable_only(moderngl.NOTHING)
            gl.screen.use()
            gl.screen.viewport = 0, 0, *self._window
            gl.screen.clear(0, 0, 0, 1)
            gl.screen.viewport = self._viewport
            self._flat.color_attachments[0].use(0)
            self._passes["copy"][1].render(moderngl.TRIANGLE_STRIP)
            pygame.display.flip()

    def to_canvas(self, position: tuple[float, float]) -> tuple[float, float]:
        """From a place in the window to one on the canvas."""
        x, y, width, height = self._viewport
        return (position[0] - x) * self.size[0] / width, (position[1] - y) * self.size[1] / height

    def snapshot(self) -> Surface:
        """The last frame as a picture."""
        return pygame.image.frombytes(self._flat.read(components=4, alignment=1), self._flat.size, "RGBA", True).convert(24)

    # --- the world ---

    def look(self, eye: Eye, ambient, haze, haze_reach: float, lamps: Iterable[tuple]) -> None:
        """Set the camera and the light for everything that is drawn next. lamps: place, reach, colour (1 is bright)."""
        self._view = eye.matrix(self.size[0] / self.size[1])
        solid = self.solid
        solid["view"].write(self._view.T.astype("f4").tobytes())
        solid["eye"], solid["ambient"], solid["haze"], solid["haze_reach"] = tuple(eye.place), tuple(ambient), tuple(haze), haze_reach
        lamps = list(lamps)[:LAMPS]
        spare = LAMPS - len(lamps)
        solid["lamps"] = [(*place, reach) for place, reach, _ in lamps] + [(0.0, 0.0, 0.0, 1.0)] * spare
        solid["lamp_colors"] = [tuple(color) for _, _, color in lamps] + [(0.0, 0.0, 0.0)] * spare
        self.opaque()

    def project(self, place) -> tuple[float, float, float]:
        """Where a place appears on the canvas, and how far ahead it is."""
        x, y, _, w = self._view @ (*place, 1.0)
        w = w if abs(w) > 0.01 else 0.01
        return self.size[0] / 2 * (1 + x / w), self.size[1] / 2 * (1 - y / w), w

    def opaque(self) -> None:
        self.gl.enable_only(moderngl.DEPTH_TEST)
        self.gl.depth_func = "<="
        self._frame.depth_mask = True

    def on_top(self) -> None:
        """What is drawn next hides everything that is there, but not itself."""
        self.gl.enable_only(moderngl.DEPTH_TEST | moderngl.BLEND)
        self.gl.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        self._frame.depth_mask = True
        self.gl.depth_func = "1"            # always
        self._passes["wipe"][1].render(moderngl.TRIANGLE_STRIP)
        self.gl.depth_func = "<="

    def translucent(self, is_light: bool = False) -> None:
        """Let what is behind shine through. Light is added to it."""
        self.gl.enable_only(moderngl.DEPTH_TEST | moderngl.BLEND)
        self.gl.blend_func = moderngl.SRC_ALPHA, moderngl.ONE if is_light else moderngl.ONE_MINUS_SRC_ALPHA
        self._frame.depth_mask = False
