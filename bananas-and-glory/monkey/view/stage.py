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

LAMPS = 8

NOISE = """
float chance(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }     // no sine: it is too coarse far from the start
float noise(vec3 p) {
    vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(chance(i), chance(i + vec3(1,0,0)), f.x), mix(chance(i + vec3(0,1,0)), chance(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(chance(i + vec3(0,0,1)), chance(i + vec3(1,0,1)), f.x), mix(chance(i + vec3(0,1,1)), chance(i + vec3(1,1,1)), f.x), f.y), f.z);
}"""

# look: how far it takes the tint, how far it glows, and shine; no shine at all is rough, 2 is liquid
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
""" + NOISE + """
uniform vec3 eye; uniform vec3 above; uniform vec3 below; uniform vec3 haze; uniform vec2 haze_range;
uniform vec3 sun; uniform vec3 sun_color; uniform mat4 light; uniform sampler2DShadow shadows; uniform float time; uniform int deep;
uniform vec4 lamps[%d]; uniform vec3 lamp_colors[%d];
in vec3 place; in vec3 facing; in vec3 base; in vec3 look; in float alpha; out vec4 pixel;
float sunny(vec3 n) {
    vec3 at = (light * vec4(place + n * 0.05, 1.0)).xyz * 0.5 + 0.5;
    if (any(lessThan(at, vec3(0.0))) || any(greaterThan(at, vec3(1.0)))) return 1.0;
    float sum = 0.0;
    for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) sum += texture(shadows, vec3(at.xy + vec2(x, y) / textureSize(shadows, 0), at.z - 0.0012));
    return sum / 9.0;
}
void main() {
    vec3 to_eye = normalize(eye - place), n = normalize(facing), c = base; float glow = look.y;
    if (dot(n, to_eye) < 0.0) n = -n;
    if (look.z < 0.001 && glow < 0.5) {
        float rough = noise(place * 1.7) * 0.6 + noise(place * 6.5) * 0.4;
        c *= 0.80 + 0.40 * rough;
    } else if (look.z > 1.9) {
        float now = deep == 2 ? 0.0 : time;                   // sand lies still
        float w = noise(vec3(place.xz * 0.35, now * 0.35)) * 0.6 + noise(vec3(place.xz * 1.1 + now * 0.25, now * 0.6)) * 0.4;
        if (deep == 2) c *= 0.88 + 0.24 * w;
        else if (deep == 1) { c = mix(c * 0.22, vec3(2.6, 0.9, 0.18), smoothstep(0.42, 0.72, w)); glow = 1.0; }
        else { c *= 0.75 + 0.5 * w; c += vec3(0.55) * smoothstep(0.70, 0.78, w); n = normalize(vec3(w - 0.5, 1.6, 0.5 - w)); }
    }
    float day = max(dot(n, sun), 0.0);
    if (day > 0.0) day *= sunny(n);
    vec3 soft = mix(below, above, 0.5 + 0.5 * n.y) + sun_color * day, hard = sun_color * day * pow(max(dot(n, normalize(sun + to_eye)), 0.0), 40.0);
    for (int i = 0; i < %d; i++) {
        vec3 to = lamps[i].xyz - place; float far = length(to); to /= far;
        float near = max(0.0, 1.0 - far / (lamps[i].w * 3.0)); near *= near;
        soft += lamp_colors[i] * near * (0.25 + 0.75 * max(dot(n, to), 0.0));
        hard += lamp_colors[i] * near * pow(max(dot(n, normalize(to + to_eye)), 0.0), 40.0);
    }
    vec3 lit = c * soft + hard * (look.z > 1.9 && deep == 2 ? 0.0 : min(look.z, 1.2));
    vec3 color = mix(lit, c, glow);
    float t = clamp((distance(place, eye) - haze_range.x) / (haze_range.y - haze_range.x), 0.0, 1.0);
    pixel = vec4(mix(color, haze, t * t * (3.0 - 2.0 * t) * (1.0 - 0.5 * look.y * step(look.z, 1.9))), alpha);
}""" % (LAMPS, LAMPS, LAMPS))

SHADOW = ("""#version 330
uniform mat4 light; in vec3 in_position; in vec3 i_forward; in vec3 i_up; in vec3 i_right; in vec3 i_place;
void main() { gl_Position = light * vec4(i_place + in_position.x * i_forward + in_position.y * i_up + in_position.z * i_right, 1.0); }""",
          "#version 330\nvoid main() {}")

SKY = """#version 330
""" + NOISE + """
uniform vec3 forward; uniform vec3 across; uniform vec3 upward; uniform vec3 low; uniform vec3 middle; uniform vec3 high;
uniform vec3 sun; uniform vec3 sun_color; uniform float time; uniform float clouds; uniform float stars; uniform float aurora;
in vec2 at; out vec4 pixel;
void main() {
    vec2 p = at * 2.0 - 1.0; vec3 way = normalize(forward + p.x * across + p.y * upward);
    float t = clamp(way.y / 0.6, 0.0, 1.0);
    vec3 c = t < 0.35 ? mix(low, middle, t / 0.35) : mix(middle, high, (t - 0.35) / 0.65);
    float glare = max(dot(way, sun), 0.0);
    c += sun_color * (0.22 * pow(glare, 12.0) + 1.6 * smoothstep(0.9975, 0.9982, glare)) * step(0.02, clouds + stars);
    if (stars > 0.0) {
        vec3 s = way * 90.0; float k = chance(floor(s));
        c += stars * step(0.985, k) * smoothstep(0.45, 0.1, distance(fract(s), vec3(0.5))) * (0.6 + 0.4 * sin(time * 2.0 + 60.0 * k));
    }
    if (aurora > 0.0) {
        float a = atan(way.x, -way.z);
        for (int i = 0; i < 2; i++) {
            float edge = 0.13 + 0.13 * float(i) + 0.05 * sin(a * 3.0 + time * 0.14 + float(i) * 2.0) + 0.02 * sin(a * 9.0 - time * 0.2);
            float veil = smoothstep(edge, edge + 0.03, way.y) * exp(-(way.y - edge) * 7.0) * (0.45 + 0.55 * noise(vec3(a * 22.0, time * 0.4, float(i))));
            c += aurora * veil * mix(vec3(0.08, 0.95, 0.55), vec3(0.55, 0.25, 0.95), clamp((way.y - edge) * 4.0, 0.0, 1.0));
        }
    }
    vec2 q = way.xz / (max(way.y, 0.0) + 0.16) * 1.5 + vec2(time * 0.012, 0.0);
    float cloud = noise(vec3(q, 1.0)) * 0.6 + noise(vec3(q * 2.7, 4.0)) * 0.4;
    c = mix(c, vec3(1.05), smoothstep(0.55, 0.75, cloud) * clouds * smoothstep(0.02, 0.2, way.y));
    pixel = vec4(c, 1.0);
}"""

FLAT = """#version 330
in vec2 in_at; out vec2 at;
void main() { at = in_at; gl_Position = vec4(in_at * 2.0 - 1.0, 0.0, 1.0); }"""

BRIGHT = """#version 330
uniform sampler2D picture; in vec2 at; out vec4 pixel;
void main() {
    vec3 c = min(texture(picture, at).rgb, vec3(4.0));
    pixel = vec4(c * smoothstep(1.05, 1.9, max(c.r, max(c.g, c.b))), 1.0);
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
    vec3 c = texture(picture, at).rgb + 0.35 * texture(near, at).rgb + 0.45 * texture(wide, at).rgb;
    c = c * (1.0 + 0.6 * flash) * dim;
    c = c * (1.0 + c * 0.10) / (1.0 + c * 0.26);
    vec2 p = at - 0.5;
    pixel = vec4(c * (1.0 - 0.35 * dot(p, p)), 1.0);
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

    NEAR, FAR = 0.2, 260.0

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
        self._room = self._instances = 0
        self._array = self._outline = None

    def fill(self, instances) -> None:
        """16 numbers for each copy, as made by placed()."""
        data = np.asarray(instances, "f4").reshape(-1, self.INSTANCE)
        self._instances = len(data)
        if not len(data):
            return
        if len(data) > self._room:
            self._room = max(len(data), self._room * 2)
            gl, solid, shadow = self._stage.gl, self._stage.solid, self._stage.shadow
            self._buffer = gl.buffer(reserve=self._room * self.INSTANCE * 4, dynamic=True)
            self._array = gl.vertex_array(solid, [
                (self._shape, "3f 3f 3f 3f", "in_position", "in_normal", "in_color", "in_look"),
                (self._buffer, "3f 3f 3f 3f 4f/i", "i_forward", "i_up", "i_right", "i_place", "i_tint")])
            self._outline = gl.vertex_array(shadow, [
                (self._shape, "3f 36x", "in_position"), (self._buffer, "3f 3f 3f 3f 16x/i", "i_forward", "i_up", "i_right", "i_place")])
        self._buffer.write(data.tobytes())

    def show(self) -> None:
        if self._instances:
            self._array.render(vertices=self._count, instances=self._instances)

    def show_shadow(self) -> None:
        if self._instances:
            self._outline.render(vertices=self._count, instances=self._instances)

    def draw(self, instances) -> None:
        self.fill(instances)
        self.show()


def placed(place, size=1.0, color=(255, 255, 255), opacity: float = 1.0) -> tuple:
    """Upright. size: one number, or one for each axis."""
    x, y, z = size if isinstance(size, tuple) else (size, size, size)
    return (x, 0, 0, 0, y, 0, 0, 0, z, *place, color[0] / 255, color[1] / 255, color[2] / 255, opacity)


def spun(place, heading: float, size=1.0, color=(255, 255, 255), opacity: float = 1.0) -> tuple:
    """Upright, and turned around: its x axis to the right, z to the back, as seen by somebody with this heading."""
    x, y, z = size if isinstance(size, tuple) else (size, size, size)
    s, c = math.sin(heading), math.cos(heading)
    return (c * x, 0, s * x, 0, y, 0, -s * z, 0, c * z, *place, color[0] / 255, color[1] / 255, color[2] / 255, opacity)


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
    SHADOWS = 2048    # texels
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
        self.shadow = self.gl.program(vertex_shader=SHADOW[0], fragment_shader=SHADOW[1])
        self._shadow_map = self.gl.depth_texture((self.SHADOWS, self.SHADOWS))
        self._shadow_map.compare_func = "<="
        self._shadow_map.repeat_x = self._shadow_map.repeat_y = False
        self._shadow_frame = self.gl.framebuffer(depth_attachment=self._shadow_map)
        self.solid["shadows"] = 3
        square = self.gl.buffer(np.array((0, 0, 1, 0, 0, 1, 1, 1), "f4").tobytes())
        self._passes = {}
        for name, shader in (("bright", BRIGHT), ("blur", BLUR), ("finish", FINISH), ("layer", LAYER), ("copy", COPY), ("wipe", WIPE), ("sky", SKY)):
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

    def cast_shadows(self, sun, centre, draw, reach: float = 20.0) -> None:
        """Draw what throws shadows as the sun sees it. Call it before look()."""
        sun = unit(sun)
        right = unit(np.cross(sun, (0, 1, 0)))
        up, deep, centre = np.cross(right, -sun), 45.0, np.asarray(centre, float)
        grid = 2 * reach / self.SHADOWS        # in whole texels, so that the edges do not tremble
        x, y = round(float(right @ centre) / grid) * grid, round(float(up @ centre) / grid) * grid
        matrix = np.array([[*(right / reach), -x / reach], [*(up / reach), -y / reach], [*(-sun / deep), sun @ centre / deep], [0, 0, 0, 1]]).T.astype("f4").tobytes()
        self.shadow["light"].write(matrix)
        self.solid["light"].write(matrix)
        self._shadow_frame.use()
        self._shadow_frame.depth_mask = True
        self._shadow_frame.clear(depth=1.0)
        self.gl.enable_only(moderngl.DEPTH_TEST)
        self.gl.depth_func = "<="
        draw()
        self._frame.use()

    def look(self, eye: Eye, air, time: float, lamps: Iterable[tuple]) -> None:
        """Set the camera and the light for everything that is drawn next. lamps: place, reach, colour (1 is bright)."""
        self._eye, self._view = eye, eye.matrix(self.size[0] / self.size[1])
        solid = self.solid
        solid["view"].write(self._view.T.astype("f4").tobytes())
        solid["eye"], solid["above"], solid["below"] = tuple(eye.place), air.above, air.below
        solid["haze"], solid["haze_range"], solid["time"], solid["deep"] = air.haze, air.haze_range, time % 1000, air.floor
        solid["sun"], solid["sun_color"] = tuple(unit(air.sun)), air.sun_color
        lamps = list(lamps)[:LAMPS]
        spare = LAMPS - len(lamps)
        solid["lamps"] = [(*place, reach) for place, reach, _ in lamps] + [(0.0, 0.0, 0.0, 0.01)] * spare
        solid["lamp_colors"] = [tuple(color) for _, _, color in lamps] + [(0.0, 0.0, 0.0)] * spare
        self._shadow_map.use(3)
        self.draw_sky(air, time)
        self.opaque()

    def draw_sky(self, air, time: float) -> None:
        sky, quad = self._passes["sky"]
        forward, right, up = self._eye.axes()
        high = math.tan(math.radians(self._eye.fov) / 2)
        sky["forward"], sky["across"], sky["upward"] = tuple(forward), tuple(right * high * self.size[0] / self.size[1]), tuple(up * high)
        sky["low"], sky["middle"], sky["high"] = air.sky
        sky["sun"], sky["sun_color"], sky["time"] = tuple(unit(air.sun)), air.sun_color, time % 1000
        sky["clouds"], sky["stars"], sky["aurora"] = air.clouds, air.stars, air.aurora
        self.gl.enable_only(moderngl.NOTHING)
        quad.render(moderngl.TRIANGLE_STRIP)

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
