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
from .light import Light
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
out vec3 color; out vec3 lit; out vec3 place; out float alpha; out vec3 facing; out vec3 plain;
void main() {
    place = i_place + in_position.x * i_forward + in_position.y * i_up + in_position.z * i_right;
    vec3 normal = normalize(in_normal.x * normalize(i_forward) + in_normal.y * normalize(i_up) + in_normal.z * normalize(i_right));
    vec3 base = in_color * mix(vec3(1.0), i_tint.rgb, in_look.x);
    float shade = ambient + 0.07 * normal.y;
    color = base * mix(vec3(shade), vec3(1.0), in_look.y);
    lit = base * (1.06 - ambient) * max(dot(normal, sun), 0.0) * light_color * (1.0 - in_look.y);
    facing = normal;
    plain = base * (1.0 - in_look.y);
    alpha = i_tint.a;
    gl_Position = view * vec4(place, 1.0);
}""", "#version 330\n" + FOG + """
uniform sampler2DShadow shadows; uniform mat4 light; uniform vec3 sun;
in vec3 color; in vec3 lit; in vec3 place; in float alpha; in vec3 facing; in vec3 plain; out vec4 pixel;
uniform vec4 beam_place; uniform vec3 beam_way;            // a lamp that shines where the player aims; w is how bright
uniform vec4 flames[8]; uniform int flame_count;           // small lights all around; w is how far they reach
vec3 lamps() {
    vec3 sum = vec3(0.0);
    if (beam_place.w > 0.0) {
        vec3 to = place - beam_place.xyz; float far = length(to); to /= far;
        float ring = smoothstep(0.955, 0.985, dot(to, beam_way)) + 0.10 * smoothstep(0.80, 0.97, dot(to, beam_way));
        sum += beam_place.w * ring * (0.35 + 0.65 * max(dot(facing, -to), 0.0)) / (1.0 + far * far * 0.0045) * vec3(1.0, 0.92, 0.74);
    }
    for (int i = 0; i < flame_count; i++) {
        vec3 to = flames[i].xyz - place; float far = length(to);
        float near = max(0.0, 1.0 - far / flames[i].w);
        sum += near * near * (0.35 + 0.65 * max(dot(facing, to / far), 0.0)) * vec3(1.15, 0.72, 0.36);
    }
    return sum;
}
float sunny() {
    vec3 at = (light * vec4(place + facing * 0.035 + sun * 0.01, 1.0)).xyz * 0.5 + 0.5;
    if (any(lessThan(at, vec3(0.0))) || any(greaterThan(at, vec3(1.0)))) return 1.0;
    float sum = 0.0;
    for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++)
        sum += texture(shadows, vec3(at.xy + vec2(x, y) / textureSize(shadows, 0) * 0.9, at.z - 0.0004));
    return sum / 9.0;
}
void main() { pixel = vec4(with_fog(color + lit * sunny() + plain * lamps(), place), alpha); }""")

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
uniform vec3 low; uniform vec3 middle; uniform vec3 high; uniform vec3 sun; uniform vec3 light_color; uniform float time;
uniform float clouds; uniform float disc; uniform float stars; uniform float aurora;
in vec3 ray; out vec4 pixel;
float chance(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(chance(i), chance(i + vec2(1, 0)), f.x), mix(chance(i + vec2(0, 1)), chance(i + vec2(1, 1)), f.x), f.y);
}
void main() {
    vec3 way = normalize(ray);
    float t = clamp(max(way.y, 0.0) / 0.62, 0.0, 1.0);
    vec3 color = t < 0.3 ? mix(low, middle, t / 0.3) : mix(middle, high, (t - 0.3) / 0.7);
    float glare = max(dot(way, sun), 0.0);
    color += disc * light_color * (0.30 * pow(glare, 10.0) + smoothstep(0.9968, 0.9974, glare));
    if (stars > 0.0) {
        vec2 s = vec2(atan(way.z, way.x) * 70.0, way.y * 90.0), cell = floor(s);
        float size = 0.10 + 0.10 * chance(cell + 3.0);
        vec2 spot = 0.25 + 0.5 * vec2(chance(cell + 1.0), chance(cell + 2.0));
        color += stars * step(0.80, chance(cell)) * smoothstep(size, 0.0, distance(fract(s), spot)) * (0.6 + 0.4 * sin(time * 2.0 + 40.0 * chance(cell))) * smoothstep(0.05, 0.3, way.y);
    }
    if (aurora > 0.0) {
        float a = atan(way.z, way.x), low_edge = 0.16 + 0.05 * sin(a * 3.0 + time * 0.10) + 0.03 * sin(a * 7.0 - time * 0.16);
        float veil = smoothstep(low_edge, low_edge + 0.03, way.y) * exp(-(way.y - low_edge) * 7.0) * (0.55 + 0.45 * noise(vec2(a * 26.0, time * 0.35)));
        color += aurora * veil * mix(vec3(0.10, 0.85, 0.55), vec3(0.45, 0.25, 0.85), clamp((way.y - low_edge) * 4.0, 0.0, 1.0));
    }
    vec2 p = way.xz / (max(way.y, 0.0) + 0.14) * 1.7 + vec2(time * 0.012, 0.0);
    float cloud = noise(p * vec2(1.0, 2.2)) * 0.6 + noise(p * vec2(2.3, 5.0) + 7.0) * 0.4;
    color = mix(color, low * 1.06 + 0.06, smoothstep(0.56, 0.64, cloud) * clouds * smoothstep(0.02, 0.14, way.y));
    pixel = vec4(color, 1.0);
}""")

SHADOW = ("""#version 330
uniform mat4 light; in vec3 in_position; in vec3 i_forward; in vec3 i_up; in vec3 i_right; in vec3 i_place;
void main() { gl_Position = light * vec4(i_place + in_position.x * i_forward + in_position.y * i_up + in_position.z * i_right, 1.0); }""",
          "#version 330\nvoid main() {}")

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

    near: float = 0.15
    far: float = 900.0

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
        zoom = size[1] / 2 / math.tan(math.radians(self.fov) / 2) / (max(0.05, abs(depth)))
        return size[0] / 2 + way.dot(self.right) * zoom, size[1] / 2 - way.dot(self.up) * zoom, depth

    def matrix(self, aspect: float) -> bytes:
        zoom = 1 / math.tan(math.radians(self.fov) / 2)
        r, u, f, e = self.right, self.up, self.forward, self.place
        a, b = (self.far + self.near) / (self.near - self.far), 2 * self.far * self.near / (self.near - self.far)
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
        self._array = self._outline = None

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
            self._outline = self._stage.gl.vertex_array(self._stage.shadow, [
                (self._shape, "3f 32x", "in_position"), (self._buffer, "3f 3f 3f 3f 16x/i", "i_forward", "i_up", "i_right", "i_place")])
        self._buffer.write(instances.tobytes())

    def draw_shadow(self) -> None:
        if self._instances:
            self._outline.render(vertices=self._count, instances=self._instances)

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
    SHADOWS = 3072    # texels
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
        self.arenas: dict = {}      # those that have been built
        self.gl.gc_mode = "auto"    # free meshes together with the race they belong to
        self.solid, self._pictures, self._sky, self._layer, self.shadow = (
            self.gl.program(vertex_shader=v, fragment_shader=f) for v, f in (SOLID, PICTURE, SKY, LAYER, SHADOW))
        square = self.gl.buffer(struct.pack("8f", 0, 0, 1, 0, 0, 1, 1, 1))
        self._picture_quad, self._sky_quad, self._layer_quad = (
            self.gl.vertex_array(program, [(square, "2f", "in_at")]) for program in (self._pictures, self._sky, self._layer))
        self.canvas = Surface(display.size, pygame.SRCALPHA)
        self._canvas_texture = self.gl.texture(display.size, 4)
        self._canvas_texture.swizzle = "BGRA"
        self._shadow_map = self.gl.depth_texture((self.SHADOWS, self.SHADOWS))
        self._shadow_map.compare_func = "<="
        self._shadow_map.repeat_x = self._shadow_map.repeat_y = False
        self._shadow_frame = self.gl.framebuffer(depth_attachment=self._shadow_map)
        self.solid["shadows"] = 1
        self._frame, self._aspect = None, display.size[0] / display.size[1]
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

    def to_canvas(self, position: tuple[float, float]) -> tuple[float, float]:
        """From a place in the window to one on the canvas."""
        x, y, width, height = self._viewport
        return (position[0] - x) * self.size[0] / width, (position[1] - y) * self.size[1] / height

    def snapshot(self) -> Surface:
        """The last frame as a picture."""
        return self._read(self._flat).convert(24)

    def photo(self, draw, size: tuple[int, int], back=(0, 0, 0), part: pygame.Rect | None = None) -> Surface:
        """A picture of the world that does not appear in the window. part: of the canvas, in the proportions of the size."""
        self._frame.use()
        self._depth_writing(True)
        self._frame.clear(*(c / 255 for c in back), 1)
        self.show_in(part)
        draw()
        self.show_in()
        self.gl.copy_framebuffer(self._flat, self._frame)
        image = self._read(self._flat).convert(24)
        if part:
            x, y = image.get_width() / self.size[0], image.get_height() / self.size[1]
            image = image.subsurface((round(part.x * x), round(part.y * y), round(part.w * x), round(part.h * y)))
        return pygame.transform.smoothscale(image, size)

    @staticmethod
    def _read(frame: moderngl.Framebuffer) -> Surface:
        image = pygame.image.frombytes(frame.read(components=4, alignment=1), frame.size, "RGBA", True)
        return image

    # --- the world ---

    def cast_shadows(self, light: Light, draw, centre: Vector3 = Vector3(), reach: float = 17.0) -> None:
        """Draw what throws shadows around a place as the sun sees it. Call it before look()."""
        sun = Vector3(light.sun).normalize()
        right = sun.cross(Vector3(0, 1, 0)).normalize()
        up, r, d = right.cross(-sun), reach, 42.0
        grid = 2 * reach / self.SHADOWS        # in whole texels, so that the edges do not tremble when the camera moves
        x, y = round(right.dot(centre) / grid) * grid, round(up.dot(centre) / grid) * grid
        rows = [*(right / r), -x / r], [*(up / r), -y / r], [*(-sun / d), sun.dot(centre) / d], [0.0, 0.0, 0.0, 1.0]
        matrix = struct.pack("16f", *(rows[row][column] for column in range(4) for row in range(4)))
        self.shadow["light"].write(matrix)
        self.solid["light"].write(matrix)
        self._shadow_frame.use()
        self._shadow_frame.clear(depth=1.0)
        self.opaque()
        draw()
        self._frame.use()

    def show_in(self, part: pygame.Rect | None = None) -> None:
        """Draw the world only in this part of the canvas from now on. Without one, everywhere again."""
        width, height = self._frame.size
        part = part or pygame.Rect(0, 0, *self.size)
        x, y = width / self.size[0], height / self.size[1]
        self._frame.viewport = round(part.x * x), round((self.size[1] - part.bottom) * y), round(part.w * x), round(part.h * y)
        self._aspect = part.w / part.h

    def look(self, eye: Eye, light: Light) -> None:
        """Set the camera and the light for everything that is drawn next."""
        self._eye, view = eye, eye.matrix(self._aspect)
        fog = tuple(c / 255 for c in light.fog)
        for program in (self.solid, self._pictures):
            program["view"].write(view)
            program["eye"] = tuple(eye.place)
            program["fog_color"], program["fog_range"] = fog, light.fog_range
        self.solid["sun"] = tuple(Vector3(light.sun).normalize())
        self.solid["ambient"], self.solid["light_color"] = light.ambient, light.color
        self._shadow_map.use(1)
        self.shine(None, ())
        self.opaque()

    def shine(self, beam: tuple[Vector3, Vector3, float] | None, flames: Iterable[tuple[Vector3, float]]) -> None:
        """Lamps for everything that is drawn next: one that points somewhere, and up to eight flames."""
        self.solid["beam_place"] = (*beam[0], beam[2]) if beam else (0.0, 0.0, 0.0, 0.0)
        self.solid["beam_way"] = tuple(beam[1]) if beam else (0.0, 0.0, -1.0)
        near = [(*place, reach) for place, reach in flames][:8]
        self.solid["flame_count"] = len(near)
        self.solid["flames"] = near + [(0.0, 0.0, 0.0, 1.0)] * (8 - len(near))

    def draw_sky(self, light: Light, time: float) -> None:
        eye, sky = self._eye, self._sky
        height = math.tan(math.radians(eye.fov) / 2)
        sky["forward"], sky["upward"] = tuple(eye.forward), tuple(eye.up * height)
        sky["across"] = tuple(eye.right * height * self._aspect)
        sky["high"], sky["middle"], sky["low"] = (tuple(c / 255 for c in color) for color in light.sky)
        sky["sun"], sky["light_color"], sky["time"] = tuple(Vector3(light.sun).normalize()), light.color, time
        sky["clouds"], sky["disc"], sky["stars"], sky["aurora"] = light.clouds, light.disc, light.stars, light.aurora
        self.gl.enable_only(moderngl.NOTHING)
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


def flatten(instances: Iterable[tuple]) -> array:
    data = array("f")
    for instance in instances:
        data.extend(instance)
    return data
