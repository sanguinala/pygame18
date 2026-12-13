import pygame

import settings


def draw_text(surface, text, font, color, center=None, topleft=None,
              shadow=False):
    rendered = font.render(text, True, color)
    rect = rendered.get_rect()
    if center is not None:
        rect.center = center
    elif topleft is not None:
        rect.topleft = topleft
    if shadow:
        shade = font.render(text, True, settings.COLOR_BLACK)
        surface.blit(shade, rect.move(settings.SHADOW_OFFSET,
                                      settings.SHADOW_OFFSET))
    surface.blit(rendered, rect)
    return rect


def draw_overlay(surface, alpha=settings.OVERLAY_ALPHA):
    overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    overlay.fill((*settings.COLOR_BLACK, alpha))
    surface.blit(overlay, (0, 0))


def format_time(seconds):
    minutes = int(seconds // settings.SECONDS_IN_MINUTE)
    rest = seconds - minutes * settings.SECONDS_IN_MINUTE
    return f"{minutes:02d}:{rest:04.1f}"


class Button:

    def __init__(self, text, center, font, callback):
        self.text = text
        self.font = font
        self.callback = callback
        self.rect = pygame.Rect((0, 0), settings.BUTTON_SIZE)
        self.rect.center = center

    def handle_event(self, event):
        clicked = (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == settings.LEFT_MOUSE_BUTTON
            and self.rect.collidepoint(event.pos)
        )
        if clicked:
            self.callback()
        return clicked

    def draw(self, surface):
        hovered = self.rect.collidepoint(pygame.mouse.get_pos())
        color = (settings.COLOR_BUTTON_HOVER if hovered
                 else settings.COLOR_BUTTON)
        pygame.draw.rect(surface, color, self.rect,
                         border_radius=settings.BUTTON_RADIUS)
        pygame.draw.rect(surface, settings.COLOR_WHITE, self.rect,
                         width=settings.BUTTON_BORDER,
                         border_radius=settings.BUTTON_RADIUS)
        draw_text(surface, self.text, self.font, settings.COLOR_WHITE,
                  center=self.rect.center)


def make_button_column(entries, font, start_y):
    step = settings.BUTTON_SIZE[1] + settings.BUTTON_SPACING
    return [
        Button(text, (settings.SCREEN_CENTER_X, start_y + index * step),
               font, callback)
        for index, (text, callback) in enumerate(entries)
    ]


def draw_hud(surface, fonts, bar_rect, score, best, level, place,
             race_time, hp):
    bar = pygame.Surface(bar_rect.size, pygame.SRCALPHA)
    bar.fill((*settings.COLOR_BLACK, settings.HUD_PANEL_ALPHA))
    surface.blit(bar, bar_rect.topleft)

    items = (
        f"Очки: {score}",
        f"Рекорд: {best}",
        f"Уровень: {level}/{settings.LAPS_TO_WIN}",
        f"Место: {place}/{settings.CAR_COUNT}",
        f"Время: {format_time(race_time)}",
    )
    for index, text in enumerate(items):
        center_x = (bar_rect.left + settings.HUD_PADDING
                    + settings.HUD_COLUMN_WIDTH * (index + 0.5))
        draw_text(surface, text, fonts["small"], settings.COLOR_WHITE,
                  center=(center_x, bar_rect.centery))
    step = settings.HP_ICON_SIZE + settings.HP_ICON_SPACING
    icons_width = settings.PLAYER_MAX_HP * step - settings.HP_ICON_SPACING
    _draw_hp(surface, hp, bar_rect.right - settings.HUD_PADDING - icons_width,
             bar_rect.centery - settings.HP_ICON_SIZE // 2)


def _draw_hp(surface, hp, left, top):
    step = settings.HP_ICON_SIZE + settings.HP_ICON_SPACING
    for index in range(settings.PLAYER_MAX_HP):
        rect = pygame.Rect(left + index * step, top,
                           settings.HP_ICON_SIZE, settings.HP_ICON_SIZE)
        color = settings.COLOR_RED if index < hp else settings.COLOR_GRAY
        pygame.draw.rect(surface, color, rect,
                         border_radius=settings.HP_ICON_RADIUS)
        pygame.draw.rect(surface, settings.COLOR_WHITE, rect,
                         width=settings.HP_ICON_BORDER,
                         border_radius=settings.HP_ICON_RADIUS)
