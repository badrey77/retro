from __future__ import annotations

import pygame
from pygame import Rect, Surface

from ..audio import Cue
from ..garage import CarBuild, CarModel, Stat, Upgrade
from ..money import Money
from ..race import RaceConfig
from ..render.icons import draw_icon, draw_money
from ..render.portraits import draw_badge
from ..render.sprites import CarSprite
from ..render.ui import ACCENT, CARD, DARK, GAIN, INK, LOSS, MUTED, draw_road, draw_stat, draw_text
from ..gamepad import X
from .base import MENU_BUTTONS, MENU_CUES, Scene


class GarageScene(Scene):
    """Buy and sell cars on the left, and fit parts to the highlighted car on the right."""

    ROWS = 6    # visible at a time
    UPGRADES = tuple(Upgrade)
    cues = {key: cue for key, cue in MENU_CUES.items() if cue is not Cue.CONFIRM}    # buying has its own sounds

    def __init__(self, app, config: RaceConfig) -> None:
        super().__init__(app)
        self._config = config
        self._garage, self._wallet = app.profile.garage, app.profile.wallet
        self._model = self._garage.selected.model    # the highlighted car
        self._part = 0
        self._in_parts = False       # which of the two columns the cursor is in
        self._top = 0                # first visible row
        self._confirming: int | None = None    # the key that has to be pressed again
        self._scroll()
        self._note, self._note_color = "", MUTED
        self._portraits = {m: CarSprite(app.profile.paint.rgb, config.car, m).portrait for m in CarModel}

    @property
    def _rows(self) -> list[CarModel | None]:
        """The list on the left: the shop and owned cars, then a heading (None) with the sold ones."""
        sold = [build.model for build in self._garage.sold]
        rows: list[CarModel | None] = [model for model in CarModel if model not in sold]
        return rows + [None, *sold] if sold else rows

    @property
    def _build(self) -> CarBuild:
        return self._garage.build_of(self._model)

    pad_keys = {**MENU_BUTTONS, X: pygame.K_s}

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._act()
            return
        if event.key == pygame.K_s and not self._in_parts:
            self._sell()
            return
        self._confirming, self._note = None, ""
        if event.key == pygame.K_ESCAPE:
            self.app.router.show_modes(self._config)
        elif event.key in (pygame.K_UP, pygame.K_DOWN):
            self._move(1 if event.key == pygame.K_DOWN else -1)
        elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self._in_parts = event.key == pygame.K_RIGHT

    def _move(self, step: int) -> None:
        if self._in_parts:
            self._part = (self._part + step) % len(self.UPGRADES)
        else:
            cars = [model for model in self._rows if model]
            self._model = cars[(cars.index(self._model) + step) % len(cars)]
            self._scroll()

    def _scroll(self) -> None:
        """Keep the highlighted car in view."""
        rows = self._rows
        row = rows.index(self._model)
        first = row - 1 if row and rows[row - 1] is None else row    # show the heading too
        self._top = min(max(row - self.ROWS + 1, min(self._top, first)), len(rows) - self.ROWS)

    def _act(self) -> None:
        self._forget_other_question(pygame.K_RETURN)
        if self._in_parts:
            self._buy_part(self.UPGRADES[self._part])
        elif self._garage.owns(self._model):
            self._garage.select(self._model)
            self._say(f"You now drive the {self._model.label}.", GAIN, Cue.CONFIRM)
            self.app.save()
        elif self._agreed(self._model.label, self._garage.price_of(self._model)):
            self._garage.buy_car(self._model, self._wallet)
            self._scroll()    # a car bought back returns to its old place
            self._say(f"The {self._model.label} is yours, and you now drive it.", GAIN, Cue.BUY)
            self.app.save()

    def _forget_other_question(self, key: int) -> None:
        if self._confirming != key:
            self._confirming = None

    def _sell(self) -> None:
        self._forget_other_question(pygame.K_s)
        model, value = self._model, self._build.resale_value
        if not self._garage.can_sell(model):
            self._say("The Rookie is not for sale." if self._garage.owns(model) else f"You do not own the {model.label}.",
                      LOSS, Cue.REFUSED)
        elif self._confirmed(pygame.K_s, f"Sell the {model.label} and its parts for {value}? {self._again("S", "{X}")}"):
            self._garage.sell_car(model, self._wallet)
            self._scroll()
            self._say(f"{model.label} sold for {value}. You can buy it back for the same price.", GAIN, Cue.SELL)
            self.app.save()

    def _buy_part(self, upgrade: Upgrade) -> None:
        price = self._build.next_price(upgrade)
        if not self._garage.owns(self._model):
            self._say(f"Buy the {self._model.label} first.", LOSS, Cue.REFUSED)
        elif price is None:
            self._say(f"The {upgrade.label.lower()} cannot get any better.", LOSS, Cue.REFUSED)
        elif self._agreed(upgrade.label, price):
            self._garage.buy_upgrade(self._model, upgrade, self._wallet)
            self._say(f"{upgrade.label} fitted.", GAIN, Cue.BUY)
            self.app.save()

    def _agreed(self, label: str, price: Money) -> bool:
        """True the second time in a row, if there is enough money."""
        if not self._wallet.can_afford(price):
            self._confirming = None
            self._say(f"{label} costs {price}. You need {price - self._wallet.balance} more.", LOSS, Cue.REFUSED)
            return False
        return self._confirmed(pygame.K_RETURN, f"Buy {label} for {price}? {self._again("Enter", "{A}")}")

    def _again(self, key: str, button: str) -> str:
        return f"Press {self.app.pads.hint(key, button)} again to confirm."

    def _confirmed(self, key: int, question: str) -> bool:
        if self._confirming == key:
            self._confirming = None
            return True
        self._confirming = key
        self._say(question, INK, Cue.MOVE)
        return False

    def _say(self, note: str, color, cue: Cue) -> None:
        self._note, self._note_color = note, color
        self.app.audio.play(cue)

    def draw(self, target: Surface) -> None:
        target.fill(DARK)
        draw_text(target, "Garage", (56, 44), 54, bold=True)
        draw_text(target, self._note or "Cars, and parts to make them better", (56, 112), 24,
                  self._note_color if self._note else MUTED)
        draw_badge(target, self.app.profile)
        rows = self._rows
        for i, model in enumerate(rows[self._top:self._top + self.ROWS]):
            rect = Rect(40, 166 + i * 80, 380, 70)
            if model:
                self._draw_model(target, model, model is self._model, rect)
            else:
                draw_text(target, "Sold", (rect.x + 16, rect.bottom - 36), 24, INK, "midleft", True)
                draw_text(target, "Buy back as it was", (rect.right - 20, rect.bottom - 36), 19, MUTED, "midright")
                pygame.draw.line(target, CARD, (rect.x, rect.bottom - 8), (rect.right, rect.bottom - 8), 3)
        track = Rect(428, 166, 8, self.ROWS * 80 - 10)
        pygame.draw.rect(target, CARD, track, border_radius=4)
        thumb = Rect(track.x, track.y + track.h * self._top // len(rows), 8, track.h * self.ROWS // len(rows))
        pygame.draw.rect(target, MUTED, thumb, border_radius=4)
        self._draw_build(target, Rect(460, 166, 780, 470))
        draw_text(target, self.app.pads.hint(
            "Up/Down to choose, Left/Right for cars or parts, Enter to buy or drive, S to sell, Esc to go back",
            "Left/Right for cars or parts, {A} to buy or drive, {X} to sell, {B} to go back"),
                  (56, 672), 20, MUTED)

    def _draw_model(self, target: Surface, model: CarModel, selected: bool, rect: Rect) -> None:
        active = selected and not self._in_parts
        ink = DARK if active else INK
        pygame.draw.rect(target, ACCENT if active else CARD, rect, border_radius=14)
        if selected and self._in_parts:
            pygame.draw.rect(target, ACCENT, rect, 3, border_radius=14)
        portrait = self._portraits[model]
        small = pygame.transform.smoothscale(portrait, (90, 90 * portrait.get_height() // portrait.get_width()))
        target.blit(small, small.get_rect(midleft=(rect.x + 14, rect.centery)))
        name = draw_text(target, model.label, (rect.x + 120, rect.centery), 26, ink, "midleft", True)
        if model.perk:
            draw_icon(target, "star", Rect(name.right + 8, rect.centery - 11, 20, 20))
        if self._garage.owns(model):
            in_use = model is self._garage.selected.model
            draw_text(target, "In use" if in_use else "Owned", (rect.right - 20, rect.centery), 20,
                      ink if active else GAIN if in_use else MUTED, "midright")
        else:
            draw_money(target, self._garage.price_of(model), (rect.right - 20, rect.centery), 22, ink)

    def _draw_build(self, target: Surface, rect: Rect) -> None:
        pygame.draw.rect(target, CARD, rect, border_radius=18)
        road = Rect(rect.x, rect.y + 16, rect.w, 128)
        draw_road(target, road)
        portrait = self._portraits[self._model]
        target.blit(portrait, portrait.get_rect(center=road.center))
        build = self._build
        if build.model.perk:
            draw_icon(target, "star", Rect(rect.x + 28, rect.y + 152, 22, 22))
            draw_text(target, build.model.perk.description, (rect.x + 58, rect.y + 164), 19, (255, 208, 70), "midleft")
        for i, stat in enumerate(Stat):
            draw_stat(target, stat, build.stats[stat], self._model.stats[stat],
                      Rect(rect.x + 28, rect.y + 196 + i * 90, 300, 60))
        for i, upgrade in enumerate(self.UPGRADES):
            self._draw_part(target, upgrade, build, self._in_parts and i == self._part,
                            Rect(rect.x + 364, rect.y + 190 + i * 90, 392, 78))

    def _draw_part(self, target: Surface, upgrade: Upgrade, build: CarBuild, selected: bool, rect: Rect) -> None:
        pygame.draw.rect(target, (56, 63, 76), rect, border_radius=14)
        if selected:
            pygame.draw.rect(target, ACCENT, rect, 4, border_radius=14)
        owned = self._garage.owns(build.model)
        draw_icon(target, upgrade.icon, Rect(rect.x + 14, rect.y + 13, 52, 52))
        draw_text(target, upgrade.label, (rect.x + 82, rect.y + 12), 23, INK if owned else MUTED, bold=True)
        for level in range(len(CarBuild.PRICES)):
            pip = Rect(rect.x + 82 + level * 34, rect.y + 48, 28, 12)
            fitted = level < build.level(upgrade)
            pygame.draw.rect(target, GAIN if fitted else (96, 104, 120), pip, 0 if fitted else 2, border_radius=4)
        price = build.next_price(upgrade)
        if price is None:
            draw_text(target, "Best", (rect.right - 20, rect.centery), 22, GAIN, "midright", True)
        else:
            draw_money(target, price, (rect.right - 20, rect.centery), 22, INK if owned else MUTED)
