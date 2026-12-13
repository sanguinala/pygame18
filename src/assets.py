import pygame

import settings


def load_font(size):
    if settings.FONT_FILE.exists():
        return pygame.font.Font(str(settings.FONT_FILE), size)
    return pygame.font.SysFont(settings.FALLBACK_FONT, size)


def load_fonts():
    return {name: load_font(size)
            for name, size in settings.FONT_SIZES.items()}


def _fallback_car(color):
    width = settings.CAR_WIDTH
    height = round(width * settings.FALLBACK_CAR_RATIO)
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    pygame.draw.rect(surface, color, surface.get_rect(),
                     border_radius=settings.FALLBACK_CAR_RADIUS)
    pygame.draw.rect(surface, settings.COLOR_BLACK, surface.get_rect(),
                     width=settings.FALLBACK_CAR_BORDER,
                     border_radius=settings.FALLBACK_CAR_RADIUS)
    return surface


def _fallback_disc(color):
    size = settings.ITEM_SIZE
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(surface, color, surface.get_rect().center,
                       size // 2)
    return surface


def _fallback_square(color):
    size = settings.ITEM_SIZE
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.rect(surface, color, surface.get_rect(),
                     border_radius=settings.FALLBACK_REPAIR_RADIUS)
    return surface


def _load_sprite(path, width, fallback):
    if not path.exists():
        return fallback()
    image = pygame.image.load(str(path)).convert_alpha()
    image = image.subsurface(image.get_bounding_rect()).copy()
    height = round(image.get_height() * width / image.get_width())
    return pygame.transform.smoothscale(image, (width, height))


def load_images():
    enemies = [
        _load_sprite(path, settings.CAR_WIDTH,
                     lambda color=color: _fallback_car(color))
        for path, color in settings.ENEMY_STYLES
    ]
    return {
        "player": _load_sprite(
            settings.PLAYER_IMAGE, settings.CAR_WIDTH,
            lambda: _fallback_car(settings.COLOR_BLUE)),
        "enemies": enemies,
        "coin": _load_sprite(
            settings.COIN_IMAGE, settings.ITEM_SIZE,
            lambda: _fallback_disc(settings.COLOR_GOLD)),
        "repair": _load_sprite(
            settings.REPAIR_IMAGE, settings.ITEM_SIZE,
            lambda: _fallback_square(settings.COLOR_GREEN)),
        "cone": _load_sprite(
            settings.CONE_IMAGE, settings.ITEM_SIZE,
            lambda: _fallback_disc(settings.COLOR_ORANGE)),
    }


class SoundManager:

    def __init__(self):
        self.enabled = self._init_mixer()
        self._sounds = {}
        self._music_started = False
        self._music_paused = False
        if self.enabled:
            self._load_sounds()

    @staticmethod
    def _init_mixer():
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except pygame.error:
            return False
        return True

    def _load_sounds(self):
        for name, path in settings.SOUND_FILES.items():
            if not path.exists():
                continue
            sound = pygame.mixer.Sound(str(path))
            sound.set_volume(settings.SFX_VOLUME)
            self._sounds[name] = sound

    def play(self, name):
        sound = self._sounds.get(name)
        if sound is not None:
            sound.play()

    def play_music(self):
        if not self.enabled or not settings.MUSIC_FILE.exists():
            return
        pygame.mixer.music.load(str(settings.MUSIC_FILE))
        pygame.mixer.music.set_volume(settings.MUSIC_VOLUME)
        pygame.mixer.music.play(settings.MUSIC_LOOP_FOREVER)
        self._music_started = True
        self._music_paused = False

    def ensure_music(self):
        if self._music_paused:
            self.unpause_music()
        elif not self._music_started:
            self.play_music()

    def pause_music(self):
        if self.enabled and self._music_started and not self._music_paused:
            pygame.mixer.music.pause()
            self._music_paused = True

    def unpause_music(self):
        if self.enabled and self._music_paused:
            pygame.mixer.music.unpause()
            self._music_paused = False

    def stop_music(self):
        if self.enabled:
            pygame.mixer.music.stop()
        self._music_started = False
        self._music_paused = False
