"""Choosing, creating and changing drivers."""
from __future__ import annotations

import pygame
from pygame import Rect, Surface

from ..audio import Cue
from ..garage import Paint
from ..profiles import Profile
from ..race import RaceConfig
from ..render.icons import draw_money
from ..render.portraits import AVATARS, PhotoLoader, draw_portrait
from ..render.sprites import CarSprite
from ..render.ui import ACCENT, CARD, DARK, INK, LOSS, MUTED, draw_road, draw_text
from ..gamepad import LB, RB, X, Y
from .base import MENU_BUTTONS, Scene
from .spelling import KEYS, spell


class ProfileSelectScene(Scene):
    """The first screen: every driver, with a closer look at the selected one."""

    RECORDS_SHOWN = 6
    pad_keys = {**MENU_BUTTONS, Y: pygame.K_e, X: pygame.K_DELETE}

    def __init__(self, app, config: RaceConfig) -> None:
        super().__init__(app)
        self._config = config
        self._index = 0
        self._deleting = False    # Delete was pressed once
        self._refresh()

    def _refresh(self) -> None:
        self._profiles = self.app.profiles.profiles
        self._entries = len(self._profiles) + (not self.app.profiles.is_full)    # the last one is "New driver"
        self._index = min(self._index, self._entries - 1)

    @property
    def _selected(self) -> Profile | None:
        return self._profiles[self._index] if self._index < len(self._profiles) else None

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        was_deleting, self._deleting = self._deleting, False
        profile = self._selected
        if event.key == pygame.K_ESCAPE:
            if not was_deleting:
                self.app.router.show_title(self._config)
        elif event.key in (pygame.K_UP, pygame.K_DOWN):
            self._index = (self._index + (1 if event.key == pygame.K_DOWN else -1)) % self._entries
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if profile:
                self.app.router.start_as(self._config, profile)
            else:
                self.app.router.edit_profile(self._config, None)
        elif event.key == pygame.K_e and profile:
            self.app.router.edit_profile(self._config, profile)
        elif event.key == pygame.K_DELETE and profile:
            self._deleting = not was_deleting
            if was_deleting:
                self._delete(profile)

    def _delete(self, profile: Profile) -> None:
        self.app.profiles.delete(profile)
        if self.app.profile is profile:
            self.app.profile = None    # or it would be saved again
        self._refresh()
        if not self._profiles:
            self.app.router.show_profiles(self._config)

    def draw(self, target: Surface) -> None:
        target.fill(DARK)
        draw_text(target, self.app.display.title, (56, 44), 54, bold=True)
        draw_text(target, "Who is driving?", (56, 112), 24, MUTED)
        for i in range(self._entries):
            self._draw_entry(target, i, Rect(40, 166 + i * 78, 400, 68))
        if self._selected:
            self._draw_details(target, self._selected, Rect(480, 166, 760, 480))
        if self._deleting:
            draw_text(target, f"Delete {self._selected.name} with all cars, money and records? " + self.app.pads.hint(
                "Delete again to confirm, any other key to keep", "{X} again to confirm, any other button to keep"), (56, 672), 20, LOSS)
        else:
            draw_text(target, self.app.pads.hint("Up/Down to choose, Enter to continue, E to edit, Delete to remove, Esc to go back",
                                                 "{A} to continue, {Y} to edit, {X} to remove, {B} to go back"),
                      (56, 672), 20, MUTED)

    def _draw_entry(self, target: Surface, index: int, rect: Rect) -> None:
        selected = index == self._index
        ink = DARK if selected else INK
        pygame.draw.rect(target, ACCENT if selected else CARD, rect, border_radius=14)
        if index < len(self._profiles):
            profile = self._profiles[index]
            draw_portrait(target, profile.avatar, profile.photo, Rect(rect.x + 8, rect.y + 8, 52, 52))
            draw_text(target, profile.name, (rect.x + 76, rect.centery), 28, ink, "midleft", True)
        else:
            draw_text(target, "+", (rect.x + 34, rect.centery), 40, ink, "center", True)
            draw_text(target, "New driver", (rect.x + 76, rect.centery), 28, ink, "midleft", True)

    def _draw_details(self, target: Surface, profile: Profile, rect: Rect) -> None:
        pygame.draw.rect(target, CARD, rect, border_radius=18)
        draw_portrait(target, profile.avatar, profile.photo, Rect(rect.x + 28, rect.y + 28, 150, 150))
        draw_text(target, profile.name, (rect.x + 204, rect.y + 28), 40, bold=True)
        draw_money(target, profile.wallet.balance, (rect.x + 204, rect.y + 98), 28, anchor="midleft")
        career, cars = profile.career, len(profile.garage.builds)
        draw_text(target, f"{career.races} race{'' if career.races == 1 else 's'}, "
                          f"{career.wins} win{'' if career.wins == 1 else 's'}", (rect.x + 204, rect.y + 124), 21, MUTED)
        draw_text(target, f"{cars} car{'' if cars == 1 else 's'} owned", (rect.x + 204, rect.y + 152), 21, MUTED)
        model = profile.garage.selected.model
        road = Rect(rect.right - 290, rect.y + 28, 262, 150)
        draw_road(target, road)
        car = CarSprite(profile.paint.rgb, self._config.car, model).portrait
        target.blit(car, car.get_rect(center=road.center))
        draw_text(target, model.label, (road.centerx, road.bottom + 18), 20, MUTED, "center")
        draw_text(target, "Records", (rect.x + 28, rect.y + 206), 26, bold=True)
        records = profile.records.summaries
        if not records:
            draw_text(target, "None yet. Finish a race to set the first one.", (rect.x + 28, rect.y + 248), 21, MUTED)
        for i, (title, result) in enumerate(records[:self.RECORDS_SHOWN]):
            y = rect.y + 248 + i * 32
            draw_text(target, title, (rect.x + 28, y), 21, MUTED)
            draw_text(target, result, (rect.right - 28, y), 21, INK, "topright", True)
        if len(records) > self.RECORDS_SHOWN:
            draw_text(target, f"and {len(records) - self.RECORDS_SHOWN} older", (rect.x + 28, rect.bottom - 34), 18, MUTED)


class ProfileEditScene(Scene):
    """Name, picture and color of a new or existing driver."""

    FIELDS = ("Name", "Picture", "Car color")
    pad_keys = {**MENU_BUTTONS, LB: pygame.K_PAGEUP, RB: pygame.K_PAGEDOWN, X: pygame.K_INSERT, Y: pygame.K_BACKSPACE}

    def __init__(self, app, config: RaceConfig, profile: Profile | None) -> None:
        super().__init__(app)
        self._config = config
        self._profile = profile
        draft = profile or Profile("")
        self._name, self._avatar, self._photo, self._paint = draft.name, draft.avatar, draft.photo, draft.paint
        self._uses_photo = draft.photo is not None
        self._field = 0
        self._problem = ""

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.DROPFILE:
            self._take_photo(event.file)
        elif event.type == pygame.KEYDOWN:
            self._problem = ""
            if event.key == pygame.K_ESCAPE:
                self._cancel()
            elif event.key in (pygame.K_UP, pygame.K_DOWN):
                self._field = (self._field + (1 if event.key == pygame.K_DOWN else -1)) % len(self.FIELDS)
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self._change(1 if event.key == pygame.K_RIGHT else -1)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._finish()
            else:
                self._type(event)

    def _take_photo(self, path: str) -> None:
        photo = PhotoLoader.load(path)
        if photo:
            self._photo, self._uses_photo, self._field, self._problem = photo, True, 1, ""
            self.app.audio.play(Cue.CONFIRM)
        else:
            self._problem = "That file is not a picture I can read. Try a PNG or JPG."
            self.app.audio.play(Cue.REFUSED)

    def _type(self, event: pygame.event.Event) -> None:
        if event.key in KEYS:
            self._name, self._field = spell(self._name, event.key, Profile.NAME_LENGTH, " "), 0
        elif event.key == pygame.K_BACKSPACE:
            self._name, self._field = self._name[:-1], 0
        elif event.unicode and event.unicode.isprintable() and len(self._name) < Profile.NAME_LENGTH:
            self._name, self._field = self._name + event.unicode, 0

    def _change(self, step: int) -> None:
        if self._field == 1:
            count = len(AVATARS) + (self._photo is not None)    # the photo comes after the drawn ones
            now = (len(AVATARS) if self._uses_photo else self._avatar) + step
            self._uses_photo = now % count == len(AVATARS)
            if not self._uses_photo:
                self._avatar = now % count
        elif self._field == 2:
            paints = list(Paint)
            self._paint = paints[(paints.index(self._paint) + step) % len(paints)]

    def _cancel(self) -> None:
        if self.app.profiles.profiles:
            self.app.router.show_profiles(self._config)
        else:
            self.app.router.show_title(self._config)

    def _finish(self) -> None:
        name = self._name.strip()
        if not name:
            self._problem, self._field = "Type a name first.", 0
            self.app.audio.play(Cue.REFUSED)
            return
        profile = self._profile or Profile(name)
        profile.name, profile.avatar, profile.paint = name, self._avatar, self._paint
        profile.photo = self._photo if self._uses_photo else None
        if self._profile:
            self.app.profiles.save(profile)
            self.app.router.show_profiles(self._config)
        else:
            self.app.profiles.add(profile)
            self.app.router.start_as(self._config, profile)

    def draw(self, target: Surface) -> None:
        target.fill(DARK)
        draw_text(target, "Edit driver" if self._profile else "New driver", (56, 44), 54, bold=True)
        draw_text(target, self._problem or "Type a name, then pick a picture and a color", (56, 112), 24,
                  LOSS if self._problem else MUTED)
        picture = "Photo" if self._uses_photo else f"{self._avatar + 1} of {len(AVATARS)}"
        for i, (label, value) in enumerate(zip(self.FIELDS, (self._name, picture, self._paint.label))):
            rect = Rect(40, 178 + i * 72, 480, 60)
            selected = i == self._field
            ink = DARK if selected else INK
            pygame.draw.rect(target, ACCENT if selected else CARD, rect, border_radius=14)
            draw_text(target, label, (rect.x + 20, rect.centery), 24, ink, "midleft")
            if i == 0 and selected:
                value += "_"
            draw_text(target, value, (rect.right - 20, rect.centery), 26, ink, "midright", True)
        draw_text(target, "For your own picture, drag an image file", (56, 416), 21, MUTED)
        draw_text(target, "from a folder onto this window.", (56, 444), 21, MUTED)
        panel = Rect(560, 178, 680, 440)
        pygame.draw.rect(target, CARD, panel, border_radius=18)
        portrait = Rect(0, 0, 220, 220)
        portrait.midtop = (panel.centerx, panel.y + 24)
        draw_portrait(target, self._avatar, self._photo if self._uses_photo else None, portrait)
        road = Rect(panel.x, panel.bottom - 166, panel.w, 142)
        draw_road(target, road)
        model = (self._profile or Profile("")).garage.selected.model
        car = CarSprite(self._paint.rgb, self._config.car, model).portrait
        target.blit(car, car.get_rect(center=road.center))
        draw_text(target, self.app.pads.hint(
            "Up/Down to select, Left/Right to change, Enter to save, Esc to go back",
            "Name: {LB}/{RB} change letter, {X} add, {Y} erase.  {A} to save, {B} to go back"), (56, 672), 20, MUTED)
