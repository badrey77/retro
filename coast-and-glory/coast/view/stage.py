"""The graphics card: shaders, meshes with instances, pictures in space, and the flat layer with menus and displays."""
from __future__ import annotations

import math
import os
import struct
from array import array
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from dataclasses import dataclass

import moderngl
import pygame
from pygame import Surface, Vector3

from ..config import DisplayConfig
from ..road import Air
from .mesh import MeshBuilder

FOG = """
uniform vec3 fog_color; uniform vec2 fog_range; uniform vec3 eye;
vec3 with_fog(vec3 color, vec3 place) {
    float t = clamp((distance(place, eye) - fog_range.x) / (fog_range.y - fog_range.x), 0.0, 1.0);
    return mix(color, fog_color, t * t * (3.0 - 2.0 * t));
}"""

SOLID = ("""#version 330
uniform mat4 view; uniform vec3 sun; uniform float ambient; uniform vec3 light_color; uniform float night;
in vec3 in_position; in vec3 in_normal; in vec3 in_color; in vec2 in_look;
in vec3 i_forward; in vec3 i_up; in vec3 i_right; in vec3 i_place; in vec4 i_tint;
out vec3 color; out vec3 place; out float alpha;
void main() {
    place = i_place + in_position.x * i_forward + in_position.y * i_up + in_position.z * i_right;
    vec3 normal = normalize(in_normal.x * normalize(i_forward) + in_normal.y * normalize(i_up) + in_normal.z * normalize(i_right));
    float light = ambient + (1.04 - ambient) * max(dot(normal, sun), 0.0) + 0.05 * normal.y;
    float glow = in_look.y < 0.0 ? -in_look.y * night : in_look.y;    // negative: only at night
    vec3 own = in_look.y < 0.0 ? mix(in_color, vec3(1.0, 0.82, 0.50), night) : in_color;
    color = own * mix(vec3(1.0), i_tint.rgb, in_look.x) * mix(light * light_color, vec3(1.0), glow);
    alpha = i_tint.a;
    gl_Position = view * vec4(place, 1.0);
}""", "#version 330\n" + FOG + """
in vec3 color; in vec3 place; in float alpha; out vec4 pixel;
void main() { pixel = vec4(with_fog(color, place), alpha); }""")

PICTURE = ("""#version 330
uniform mat4 view; uniform vec3 corner; uniform vec3 across; uniform vec3 upward;
in vec2 in_at; out vec2 at; out vec3 place;
void main() {
    at = in_at; place = corner + in_at.x * across + in_at.y * upward;
    gl_Position = view * vec4(place, 1.0);
}""", "#version 330\n" + FOG + """
uniform sampler2D picture; uniform float opacity; in vec2 at; in vec3 place; out vec4 pixel;
void main() {
    vec4 c = texture(picture, vec2(at.x, 1.0 - at.y));
    if (c.a * opacity < 0.02) discard;
    pixel = vec4(with_fog(c.rgb, place), c.a * opacity);
}""")

SKY = ("""#version 330
uniform vec3 forward; uniform vec3 across; uniform vec3 upward; in vec2 in_at; out vec3 ray;
void main() {
    vec2 p = in_at * 2.0 - 1.0; ray = forward + p.x * across + p.y * upward;
    gl_Position = vec4(p, 0.0, 1.0);
}""", """#version 330
uniform vec3 low; uniform vec3 middle; uniform vec3 high; uniform vec3 fog_color;
uniform sampler2D panorama; uniform float reach; uniform float presence; uniform float turn; uniform float stars; in vec3 ray; out vec4 pixel;
float star(vec3 way) {
    vec2 at = vec2(atan(way.z, way.x), asin(way.y)) * 38.0, cell = floor(at);
    float chance = fract(sin(dot(cell, vec2(127.1, 311.7))) * 43758.5453);
    vec2 place = vec2(fract(chance * 71.3), fract(chance * 313.7)) * 0.6 + 0.2;
    float size = 0.03 + 0.06 * fract(chance * 17.0);
    return chance > 0.80 ? smoothstep(size * 1.7, size * 0.5, distance(fract(at), place)) : 0.0;
}
void main() {
    float rise = ray.y / length(ray.xz);
    float t = clamp(rise / 0.75, 0.0, 1.0);
    vec3 color = t < 0.35 ? mix(low, middle, t / 0.35) : mix(middle, high, (t - 0.35) / 0.65);
    if (stars > 0.0) color += vec3(0.9, 0.94, 1.0) * star(normalize(ray)) * stars * smoothstep(0.02, 0.25, rise);
    vec4 c = textureLod(panorama, vec2((atan(ray.z, ray.x) - turn) / 6.2831853, 1.0 - clamp(rise / reach, 0.002, 0.998)), 0.0);
    color = mix(color, c.rgb, rise < reach ? c.a * presence : 0.0);
    pixel = vec4(mix(fog_color, color, smoothstep(-0.004, 0.016, rise)), 1.0);
}""")

LAYER = ("""#version 330
in vec2 in_at; out vec2 at;
void main() { at = vec2(in_at.x, 1.0 - in_at.y); gl_Position = vec4(in_at * 2.0 - 1.0, 0.0, 1.0); }""", """#version 330
uniform sampler2D layer; in vec2 at; out vec4 pixel;
void main() { pixel = texture(layer, at); }""")


@dataclass(frozen=True)
class Eye:
    """Where the camera is and how it is turned."""
    place: Vector3
    forward: Vector3
    fov: float = 62.0    # degrees, from top to bottom

    NEAR, FAR = 9.0, 16000.0

    @property
    def right(self) -> Vector3:
        return self.forward.cross(Vector3(0, 1, 0)).normalize()

    @property
    def up(self) -> Vector3:
        return self.right.cross(self.forward)

    def matrix(self, aspect: float) -> bytes:
        zoom = 1 / math.tan(math.radians(self.fov) / 2)
        r, u, f, e = self.right, self.up, self.forward, self.place
        a, b = (self.FAR + self.NEAR) / (self.NEAR - self.FAR), 2 * self.FAR * self.NEAR / (self.NEAR - self.FAR)
        rows = ([*(r * (zoom / aspect)), -r.dot(e) * zoom / aspect], [*(u * zoom), -u.dot(e) * zoom],
                [*(-f * a), f.dot(e) * a + b], [*f, -f.dot(e)])
        return struct.pack("16f", *(rows[row][column] for column in range(4) for row in range(4)))


class Mesh:
    """A shape on the graphics card that can be drawn many times in one go."""

    INSTANCE = 16

    def __init__(self, stage: "Stage", builder: MeshBuilder) -> None:
        self._stage, self._count = stage, builder.count
        self._shape = stage.gl.buffer(builder.data.tobytes())
        self._room = 0
        self._instances = 0
        self._array = None

    def place(self, instances: array) -> None:
        """Say where to draw it: 16 numbers for each copy, as made by placed()."""
        self._instances = len(instances) // self.INSTANCE
        if not self._instances:
            return
        if self._instances > self._room:
            self._room = max(self._instances, self._room * 2)
            self._buffer = self._stage.gl.buffer(reserve=self._room * self.INSTANCE * 4, dynamic=True)
            self._array = self._stage.gl.vertex_array(self._stage.solid, [
                (self._shape, "3f 3f 3f 2f", "in_position", "in_normal", "in_color", "in_look"),
                (self._buffer, "3f 3f 3f 3f 4f/i", "i_forward", "i_up", "i_right", "i_place", "i_tint")])
        self._buffer.write(instances.tobytes())

    def draw(self) -> None:
        if self._instances:
            self._array.render(vertices=self._count, instances=self._instances)

    def draw_at(self, instances: array) -> None:
        self.place(instances)
        self.draw()


HOME = array("f", (1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 1, 1, 1))    # an instance that changes nothing


def placed(place, forward=(1, 0, 0), up=(0, 1, 0), right=(0, 0, 1), color=(255, 255, 255), opacity: float = 1.0) -> tuple:
    return (*forward, *up, *right, *place, color[0] / 255, color[1] / 255, color[2] / 255, opacity)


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
        self.gl.gc_mode = "auto"    # free meshes together with the race they belong to
        self.solid, self._pictures, self._sky, self._layer = (
            self.gl.program(vertex_shader=v, fragment_shader=f) for v, f in (SOLID, PICTURE, SKY, LAYER))
        square = self.gl.buffer(struct.pack("8f", 0, 0, 1, 0, 0, 1, 1, 1))
        self._picture_quad, self._sky_quad, self._layer_quad = (
            self.gl.vertex_array(program, [(square, "2f", "in_at")]) for program in (self._pictures, self._sky, self._layer))
        self.canvas = Surface(display.size, pygame.SRCALPHA)
        self._canvas_texture = self.gl.texture(display.size, 4)
        self._canvas_texture.swizzle = "BGRA"
        self._portraits: dict[tuple, Surface] = {}
        self._frame = None
        self._fit()

    # --- frames ---

    def _fit(self) -> None:
        """The world is drawn as sharp as the window allows, always in the same proportions."""
        window = self.size if self._is_hidden else pygame.display.get_window_size()
        factor = min(window[0] / self.size[0], window[1] / self.size[1])
        size = (max(16, int(self.size[0] * factor)), max(16, int(self.size[1] * factor)))
        self._viewport = ((window[0] - size[0]) // 2, (window[1] - size[1]) // 2, *size)
        if not self._frame or self._frame.size != size:
            self._frame = self._new_frame(size)
            self._flat = self.gl.framebuffer([self.gl.texture(size, 4)])
        self._window = window
        self._frame.use()

    def _new_frame(self, size: tuple[int, int]) -> moderngl.Framebuffer:
        return self.gl.framebuffer([self.gl.renderbuffer(size, 4, samples=self.SAMPLES)],
                                   self.gl.depth_renderbuffer(size, samples=self.SAMPLES))

    def begin(self) -> None:
        if not self._is_hidden and pygame.display.get_window_size() != self._window:
            self._fit()
        self._frame.use()
        self._depth_writing(True)    # otherwise clearing would leave the old depth
        self._frame.clear(0, 0, 0, 1)
        self.canvas.fill((0, 0, 0, 0))

    def end(self) -> None:
        """Put the canvas on top and show the result."""
        self.gl.copy_framebuffer(self._flat, self._frame)
        self._flat.use()
        self.gl.enable_only(moderngl.BLEND)
        self.gl.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        self._canvas_texture.write(self.canvas.get_view("0"))
        self._canvas_texture.use()
        self._layer_quad.render(moderngl.TRIANGLE_STRIP)
        if not self._is_hidden:
            self.gl.enable_only(moderngl.NOTHING)
            self.gl.screen.use()
            self.gl.screen.viewport = (0, 0, *self._window)
            self.gl.screen.clear(0, 0, 0, 1)
            self.gl.screen.viewport = self._viewport
            self._flat.color_attachments[0].use()
            self._layer["layer"] = 0
            self._flip_quad().render(moderngl.TRIANGLE_STRIP)
            pygame.display.flip()

    def _flip_quad(self) -> moderngl.VertexArray:
        """Pictures of the card are upside down compared to those of pygame."""
        if not hasattr(self, "_flipped"):
            program = self.gl.program(vertex_shader=LAYER[0].replace("1.0 - in_at.y", "in_at.y"), fragment_shader=LAYER[1])
            self._flipped = self.gl.vertex_array(program, [(self.gl.buffer(struct.pack("8f", 0, 0, 1, 0, 0, 1, 1, 1)), "2f", "in_at")])
        return self._flipped

    def snapshot(self) -> Surface:
        """The last frame as a picture."""
        return self._read(self._flat).convert(24)

    @staticmethod
    def _read(frame: moderngl.Framebuffer) -> Surface:
        image = pygame.image.frombytes(frame.read(components=4, alignment=1), frame.size, "RGBA", True)
        return image

    # --- the world ---

    def look(self, eye: Eye, air: Air, aspect: float | None = None) -> None:
        """Set the camera and the light for everything that is drawn next."""
        aspect = aspect or self.size[0] / self.size[1]
        self._eye, view = eye, eye.matrix(aspect)
        fog = tuple(c / 255 for c in air.fog)
        for program in (self.solid, self._pictures):
            program["view"].write(view)
            program["eye"] = tuple(eye.place)
            program["fog_color"], program["fog_range"] = fog, air.fog_range
        self.solid["sun"] = tuple(Vector3(air.sun).normalize())
        self.solid["ambient"], self.solid["light_color"], self.solid["night"] = air.ambient, air.light, air.night
        self.opaque()

    def draw_sky(self, air: Air, panorama: moderngl.Texture, reach: float, presence: float = 1.0, turn: float = 0.0, stars: float = 0.0) -> None:
        eye, sky = self._eye, self._sky
        height = math.tan(math.radians(eye.fov) / 2)
        sky["forward"], sky["upward"] = tuple(eye.forward), tuple(eye.up * height)
        sky["across"] = tuple(eye.right * height * self.size[0] / self.size[1])
        sky["high"], sky["middle"], sky["low"] = (tuple(c / 255 for c in color) for color in air.sky)
        sky["fog_color"], sky["reach"], sky["presence"] = tuple(c / 255 for c in air.fog), reach, presence
        sky["turn"], sky["stars"] = turn, stars
        self.gl.enable_only(moderngl.NOTHING)
        panorama.use()
        self._sky_quad.render(moderngl.TRIANGLE_STRIP)
        self.opaque()

    def opaque(self) -> None:
        self.gl.enable_only(moderngl.DEPTH_TEST)
        self.gl.depth_func = "<="
        self._depth_writing(True)

    def translucent(self) -> None:
        """Let what is behind shine through, without hiding what is drawn later."""
        self.gl.enable_only(moderngl.DEPTH_TEST | moderngl.BLEND)
        self.gl.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        self._depth_writing(False)

    @contextmanager
    def depth_only(self):
        """Draw a translucent shape like this first, and its inside will not shine through."""
        frame = self.gl.fbo
        frame.color_mask, frame.depth_mask = (False,) * 4, True
        yield
        frame.color_mask, frame.depth_mask = (True,) * 4, False

    def _depth_writing(self, is_on: bool) -> None:
        self.gl.fbo.depth_mask = is_on

    def texture(self, image: Surface) -> moderngl.Texture:
        texture = self.gl.texture(image.get_size(), 4, pygame.image.tobytes(image, "RGBA"))
        texture.build_mipmaps()
        texture.filter = moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR
        texture.anisotropy = 8.0
        texture.repeat_x = texture.repeat_y = False
        return texture

    def ring(self, image: Surface) -> Generator[None, None, moderngl.Texture]:
        """A large picture that goes all around, sent to the card in strips."""
        (width, height), strip = image.get_size(), 48
        texture = self.gl.texture((width, height), 4)
        texture.filter = moderngl.LINEAR, moderngl.LINEAR
        texture.repeat_x, texture.repeat_y = True, False
        for y in range(0, height, strip):
            part = image.subsurface((0, y, width, min(strip, height - y)))
            texture.write(pygame.image.tobytes(part, "RGBA"), viewport=(0, y, *part.get_size()))
            yield
        return texture

    def draw_picture(self, texture: moderngl.Texture, corner: Vector3, across: Vector3, upward: Vector3, opacity: float = 1.0) -> None:
        """A picture on a parallelogram, given its bottom left corner."""
        program = self._pictures
        program["corner"], program["across"], program["upward"] = tuple(corner), tuple(across), tuple(upward)
        program["opacity"] = opacity
        texture.use()
        self._picture_quad.render(moderngl.TRIANGLE_STRIP)

    def draw_sign(self, texture: moderngl.Texture, centre: Vector3, width: float, height: float, opacity: float = 1.0) -> None:
        """A picture that always faces the camera."""
        across, upward = self._eye.right * width, self._eye.up * height
        self.draw_picture(texture, centre - across / 2 - upward / 2, across, upward, opacity)

    # --- pictures for the menus ---

    def portrait(self, size: tuple[int, int], eye: Eye, key: tuple, draw) -> Surface:
        """Draw something on its own and keep the result."""
        if key not in self._portraits:
            frame = self._new_frame(size)
            flat = self.gl.framebuffer([self.gl.texture(size, 4)])
            before = self.gl.fbo
            frame.use()
            frame.clear(0.12, 0.13, 0.16, 0.0)
            self.look(eye, Air((), (0, 0, 0), 0.6, fog_range=(1e6, 2e6)), size[0] / size[1])
            draw()
            self.gl.copy_framebuffer(flat, frame)
            self._portraits[key] = self._read(flat)
            before.use()
        return self._portraits[key]


def flatten(instances: Iterable[tuple]) -> array:
    data = array("f")
    for instance in instances:
        data.extend(instance)
    return data
