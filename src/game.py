import time

import pygame

import settings
from assets import SoundManager, load_fonts, load_images
from highscore import load_high_scores, save_high_scores
from state_manager import StateManager
from states import (
    MenuState,
    PauseState,
    PlayState,
    ResultState,
    RulesState,
    TrackSelectState,
)
from track import Track
from track_data import build_definitions


class Game:

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode(
            (settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)
        )
        pygame.display.set_caption(settings.TITLE)
        self.clock = pygame.time.Clock()
        self.running = True

        self.fonts = load_fonts()
        self.images = load_images()
        self.sounds = SoundManager()
        self.tracks = {definition.track_id: Track(definition)
                       for definition in build_definitions()}
        self.track_ids = list(self.tracks)
        self.menu_track = self.tracks[self.track_ids[0]]
        self.high_scores = load_high_scores(settings.HIGHSCORE_FILE)

        self.states = StateManager()
        self._register_states()
        self.states.change(settings.STATE_MENU)

    def _register_states(self):
        self.states.add(settings.STATE_MENU, MenuState(self))
        self.states.add(settings.STATE_RULES, RulesState(self))
        self.states.add(settings.STATE_TRACK_SELECT,
                        TrackSelectState(self))
        self.states.add(settings.STATE_PLAY, PlayState(self))
        self.states.add(settings.STATE_PAUSE, PauseState(self))
        self.states.add(settings.STATE_RESULT, ResultState(self))

    def high_score(self, track_id):
        return self.high_scores.get(track_id, 0)

    def best_overall(self):
        return max(self.high_scores.values(), default=0)

    def submit_score(self, track_id, score):
        if score <= self.high_score(track_id):
            return False
        self.high_scores[track_id] = score
        save_high_scores(settings.HIGHSCORE_FILE, self.high_scores)
        return True

    def save_screenshot(self):
        settings.SCREENSHOTS_DIR.mkdir(exist_ok=True)
        name = time.strftime(settings.SCREENSHOT_NAME_FORMAT)
        pygame.image.save(self.screen,
                          str(settings.SCREENSHOTS_DIR / name))

    def quit(self):
        self.running = False

    def run(self):
        while self.running:
            frame_ms = self.clock.tick(settings.FPS)
            dt = min(frame_ms / settings.MS_IN_SECOND,
                     settings.MAX_FRAME_TIME)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit()
                elif (event.type == pygame.KEYDOWN
                      and event.key == pygame.K_F12):
                    self.save_screenshot()
                else:
                    self.states.handle_event(event)

            self.states.update(dt)
            self.states.draw(self.screen)
            pygame.display.flip()

        pygame.quit()
