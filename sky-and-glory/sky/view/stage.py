"""The graphics card: shaders, meshes with instances, pictures in space, and the flat layer with menus and displays."""
from __future__ import annotations

import math
import os
import struct
from array import array
from collections.abc import Iterable
from dataclasses import dataclass, field

import moderngl
import pygame
from pygame import Surface, Vector3

from ..config import DisplayConfig
from .air import STUDIO, Air
from .mesh import MeshBuilder

FOG = """
uniform vec3 fog_color; uniform vec2 fog_range; uniform vec3 eye;
vec3 with_fog(vec3 color, vec3 place) {
    float t = clamp((distance(place, eye) - fog_range.x) / (fog_range.y - fog_range.x), 0.0, 1.0);
    return mix(color, fog_color, t * t * (3.0 - 2.0 * t));
}"""

SOLID = ("""#version 330
uniform mat4 view; uniform vec3 sun; uniform float ambient; uniform vec3 light_color;
in vec3 in_position; in vec3 in_normal; in vec3 in_color; in vec2 in_look;
in vec3 i_forward; in vec3 i_up; in vec3 i_right; in vec3 i_place; in vec4 i_tint;
out vec3 color; out vec3 place; out float alpha;
void main() {
    place = i_place + in_position.x * i_forward + in_position.y * i_up + in_position.z * i_right;
    vec3 normal = normalize(in_normal.x * normalize(i_forward) + in_normal.y * normalize(i_up) + in_normal.z * normalize(i_right));
    float light = ambient + (1.04 - ambient) * max(dot(normal, sun), 0.0) + 0.05 * normal.y;
    color = in_color * mix(vec3(1.0), i_tint.rgb, in_look.x) * mix(light * light_color, vec3(1.0), in_look.y);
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
// The sky, and below the horizon the sea and the land, seen on an endless flat ground.
uniform vec3 low; uniform vec3 middle; uniform vec3 high; uniform vec3 fog_color; uniform vec2 fog_range;
uniform vec3 eye; uniform vec3 sun; uniform vec3 light_color; uniform vec3 sea; uniform float time; uniform float extent;
uniform sampler2D chart; in vec3 ray; out vec4 pixel;
float chance(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(chance(i), chance(i + vec2(1, 0)), f.x), mix(chance(i + vec2(0, 1)), chance(i + vec2(1, 1)), f.x), f.y);
}
vec3 fields(vec2 p, float blur) {
    vec2 q = p / 330.0 + 0.35 * vec2(noise(p / 900.0), noise(p / 900.0 + 40.0)), cell = floor(q);
    float first = 9.0, second = 9.0; vec2 own = cell;
    for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) {
        vec2 c = cell + vec2(x, y), d = c + 0.2 + 0.6 * vec2(chance(c), chance(c + 7.7)) - q;
        float far = max(abs(d.x + 0.25 * d.y), abs(d.y - 0.25 * d.x));
        if (far < first) { second = first; first = far; own = c; } else if (far < second) second = far;
    }
    float kind = chance(own + 3.3);
    vec3 color = kind < 0.30 ? vec3(0.42, 0.58, 0.28) : kind < 0.55 ? vec3(0.52, 0.65, 0.32) : kind < 0.74 ? vec3(0.80, 0.72, 0.42)
               : kind < 0.88 ? vec3(0.36, 0.51, 0.27) : vec3(0.62, 0.52, 0.36);
    float hedge = 1.0 - smoothstep(0.02, 0.05 + blur / 330.0, second - first);
    color = mix(color, vec3(0.24, 0.37, 0.20), hedge * 0.85);
    return mix(color, vec3(0.51, 0.59, 0.33), smoothstep(90.0, 700.0, blur));
}
vec3 streets(vec2 p, float blur) {
    vec2 q = vec2(p.x * 0.94 + p.y * 0.34, p.y * 0.94 - p.x * 0.34) / vec2(130.0, 78.0), f = fract(q);
    float kind = chance(floor(q));
    vec3 color = kind < 0.45 ? vec3(0.58, 0.45, 0.39) : kind < 0.75 ? vec3(0.54, 0.47, 0.43) : kind < 0.92 ? vec3(0.49, 0.47, 0.47) : vec3(0.46, 0.54, 0.35);
    float road = max(step(f.x, 0.13), step(f.y, 0.17));
    return mix(mix(color, vec3(0.65, 0.61, 0.56), road), vec3(0.58, 0.51, 0.46), smoothstep(25.0, 160.0, blur));
}
void main() {
    vec3 way = normalize(ray); float rise = way.y;
    float t = clamp(max(rise, 0.0) / 0.62, 0.0, 1.0);
    vec3 color = t < 0.3 ? mix(low, middle, t / 0.3) : mix(middle, high, (t - 0.3) / 0.7);
    float glare = max(dot(way, sun), 0.0);
    color += light_color * (0.16 * pow(glare, 24.0) + 1.3 * smoothstep(0.99930, 0.99965, glare));
    float reach = eye.y / max(-rise, 0.00002);
    vec2 p = eye.xz + way.xz * reach;
    float blur = reach * reach / max(eye.y, 1.0) * 0.0016 + 0.2;
    vec2 bent = p + (vec2(noise(p / 160.0), noise(p / 160.0 + 9.0)) - 0.5) * 130.0 * (1.0 - smoothstep(100.0, 900.0, blur));
    vec4 map = texture(chart, bent / extent + 0.5);
    float edge = 0.03 + 0.25 * smoothstep(200.0, 1500.0, blur);
    float land = smoothstep(0.5 - edge, 0.5 + edge, map.r);
    float wave = noise(p / 26.0 + time * 0.35) * 0.5 + noise(p / 61.0 - time * 0.22) * 0.5;
    float swell = noise(p / 900.0 + time * 0.01);
    vec3 water = sea * (0.90 + 0.22 * swell) + 0.10 * (wave - 0.5) * (1.0 - smoothstep(20.0, 160.0, blur));
    water = mix(water, vec3(0.32, 0.62, 0.62), 0.55 * smoothstep(0.10, 0.5, map.r));
    water += vec3(0.8) * smoothstep(0.80, 0.90, wave) * 0.35 * (1.0 - smoothstep(8.0, 50.0, blur));
    vec3 mirror = reflect(way, normalize(vec3((wave - 0.5) * 0.22, 1.0, (swell - 0.5) * 0.10)));
    water += light_color * pow(max(dot(mirror, sun), 0.0), 60.0) * 0.55;
    water = mix(water, vec3(0.93, 0.96, 0.95), smoothstep(0.36, 0.45, map.r) * 0.7 * (1.0 - smoothstep(60.0, 500.0, blur)));
    vec3 ground = fields(p, blur);
    float wood = smoothstep(0.55, 0.60, noise(p / 1300.0 + 5.0) * 0.75 + noise(p / 260.0) * 0.25);
    ground = mix(ground, vec3(0.25, 0.39, 0.21) * (0.85 + 0.3 * noise(p / 22.0)), wood * 0.9);
    ground = mix(ground, streets(p, blur), smoothstep(0.38, 0.5, map.g + 0.22 * (noise(p / 420.0) - 0.5)));
    ground = mix(ground, vec3(0.56, 0.69, 0.36), smoothstep(0.45, 0.55, map.b));
    ground = mix(vec3(0.86, 0.80, 0.62), ground, smoothstep(0.53, 0.66, map.r + 0.4 * smoothstep(0.1, 0.3, map.g)));
    vec3 below = mix(water, ground * (0.78 + 0.26 * light_color), land);
    float haze = clamp((reach - fog_range.x) / (fog_range.y - fog_range.x), 0.0, 1.0);
    below = mix(below, fog_color, haze * haze * (3.0 - 2.0 * haze));
    pixel = vec4(mix(below, mix(fog_color, color, smoothstep(0.0, 0.05, rise)), step(0.0, rise)), 1.0);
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
    fov: float = 60.0    # degrees, from top to bottom
    top: Vector3 = field(default_factory=lambda: Vector3(0, 1, 0))    # what is up for the camera

    near: float = 1.5
    far: float = 40000.0
    slice: float = 1.0    # of the depth, from the front. What is near uses a thin one, and so hides everything drawn with the usual eye

    @property
    def right(self) -> Vector3:
        return self.forward.cross(self.top).normalize()

    @property
    def up(self) -> Vector3:
        return self.right.cross(self.forward)

    def project(self, place: Vector3, size: tuple[int, int]) -> tuple[float, float, float]:
        """Where a place appears on the canvas, and how far ahead it is. Behind the camera, that is negative."""
        way = place - self.place
        depth = way.dot(self.forward)
        zoom = size[1] / 2 / math.tan(math.radians(self.fov) / 2) / (max(1.0, abs(depth)))
        return size[0] / 2 + way.dot(self.right) * zoom, size[1] / 2 - way.dot(self.up) * zoom, depth

    def matrix(self, aspect: float) -> bytes:
        zoom = 1 / math.tan(math.radians(self.fov) / 2)
        r, u, f, e = self.right, self.up, self.forward, self.place
        a, b = (self.far + self.near) / (self.near - self.far), 2 * self.far * self.near / (self.near - self.far)
        rows = ([*(r * (zoom / aspect)), -r.dot(e) * zoom / aspect], [*(u * zoom), -u.dot(e) * zoom],
                [*(-f * a * self.slice - f * (1 - self.slice)), (f.dot(e) * a + b) * self.slice + f.dot(e) * (1 - self.slice)], [*f, -f.dot(e)])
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
        self.solid["ambient"], self.solid["light_color"] = air.ambient, air.light
        self.opaque()

    def draw_surroundings(self, air: Air, chart: moderngl.Texture, extent: float, time: float) -> None:
        """Everything that is endlessly far away or flat: sky, sea and land."""
        eye, sky = self._eye, self._sky
        height = math.tan(math.radians(eye.fov) / 2)
        sky["forward"], sky["upward"] = tuple(eye.forward), tuple(eye.up * height)
        sky["across"] = tuple(eye.right * height * self.size[0] / self.size[1])
        sky["high"], sky["middle"], sky["low"] = (tuple(c / 255 for c in color) for color in air.sky)
        sky["fog_color"], sky["fog_range"], sky["sea"] = tuple(c / 255 for c in air.fog), air.fog_range, tuple(c / 255 for c in air.sea)
        sky["eye"], sky["sun"], sky["light_color"] = tuple(eye.place), tuple(Vector3(air.sun).normalize()), air.light
        sky["time"], sky["extent"] = time, extent
        self.gl.enable_only(moderngl.NOTHING)
        chart.use()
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

    def _depth_writing(self, is_on: bool) -> None:
        self.gl.fbo.depth_mask = is_on

    def texture(self, image: Surface) -> moderngl.Texture:
        texture = self.gl.texture(image.get_size(), 4, pygame.image.tobytes(image, "RGBA"))
        texture.build_mipmaps()
        texture.filter = moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR
        texture.anisotropy = 8.0
        texture.repeat_x = texture.repeat_y = False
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
            self.look(eye, STUDIO, size[0] / size[1])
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
