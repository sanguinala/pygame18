import math
import random

import pygame

import settings
from enemy import EnemyCar
from items import Coin, Cone, RepairKit
from player import Player
from ui import (
    draw_hud,
    draw_overlay,
    draw_text,
    format_time,
    make_button_column,
)

RULES_LINES = (
    f"Выберите трассу и проедьте {settings.LAPS_TO_WIN} кругов.",
    "Каждый круг — новый уровень: соперники быстрее, конусов больше.",
    f"Конус или удар о машину: −{settings.HIT_DAMAGE} HP. Трава тормозит.",
    "После удара вы на пару секунд становитесь призраком.",
    f"Монета: +{settings.COIN_POINTS} очков.  "
    f"Аптечка: +{settings.REPAIR_HP} HP.",
    "Очки дают пройденный путь, круги и итоговое место.",
    "",
    "Стрелки или WASD — газ, тормоз, руль",
    "Esc или P — пауза      F12 — скриншот",
)


class State:

    def __init__(self, game):
        self.game = game
        self.buttons = []

    def enter(self, **params):
        pass

    def handle_event(self, event):
        self.handle_buttons(event)

    def update(self, dt):
        pass

    def draw(self, surface):
        pass

    def go_to(self, name, **params):
        self.game.sounds.play("click")
        self.game.states.change(name, **params)

    def handle_buttons(self, event):
        for button in self.buttons:
            if button.handle_event(event):
                break

    def draw_buttons(self, surface):
        for button in self.buttons:
            button.draw(surface)


class BackgroundState(State):

    def draw_background(self, surface):
        self.game.menu_track.draw(surface)
        draw_overlay(surface)


class MenuState(BackgroundState):

    def __init__(self, game):
        super().__init__(game)
        self.buttons = make_button_column(
            (
                ("Играть", self._start),
                ("Правила", self._open_rules),
                ("Выход", self.game.quit),
            ),
            game.fonts["normal"],
            settings.MENU_BUTTONS_Y,
        )

    def enter(self, **params):
        self.game.sounds.ensure_music()

    def _start(self):
        self.go_to(settings.STATE_TRACK_SELECT)

    def _open_rules(self):
        self.go_to(settings.STATE_RULES)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._start()
            elif event.key == pygame.K_r:
                self._open_rules()
            elif event.key == pygame.K_ESCAPE:
                self.game.quit()
        self.handle_buttons(event)

    def draw(self, surface):
        fonts = self.game.fonts
        center_x = settings.SCREEN_CENTER_X
        self.draw_background(surface)
        draw_text(surface, "ROAD RUSH", fonts["title"],
                  settings.COLOR_GOLD, center=(center_x, settings.TITLE_Y),
                  shadow=True)
        draw_text(surface, f"Рекорд: {self.game.best_overall()}",
                  fonts["normal"], settings.COLOR_WHITE,
                  center=(center_x, settings.SUBTITLE_Y))
        self.draw_buttons(surface)
        draw_text(surface, "Enter — играть   R — правила   Esc — выход",
                  fonts["small"], settings.COLOR_WHITE,
                  center=(center_x, settings.HINT_Y))


class RulesState(BackgroundState):

    def __init__(self, game):
        super().__init__(game)
        self.buttons = make_button_column(
            (("Назад", self._back),),
            game.fonts["normal"],
            settings.BACK_BUTTON_Y,
        )

    def _back(self):
        self.go_to(settings.STATE_MENU)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (
            pygame.K_ESCAPE, pygame.K_BACKSPACE
        ):
            self._back()
        self.handle_buttons(event)

    def draw(self, surface):
        fonts = self.game.fonts
        center_x = settings.SCREEN_CENTER_X
        self.draw_background(surface)
        draw_text(surface, "ПРАВИЛА", fonts["big"], settings.COLOR_GOLD,
                  center=(center_x, settings.RULES_TITLE_Y), shadow=True)
        for index, line in enumerate(RULES_LINES):
            y = settings.RULES_START_Y + index * settings.RULES_LINE_SPACING
            draw_text(surface, line, fonts["small"], settings.COLOR_WHITE,
                      center=(center_x, y))
        self.draw_buttons(surface)


class TrackSelectState(BackgroundState):

    def __init__(self, game):
        super().__init__(game)
        self.selected = 0
        self.card_rects = self._build_card_rects()
        self.buttons = make_button_column(
            (("Назад", self._back),),
            game.fonts["normal"],
            settings.SELECT_BACK_Y,
        )

    def _build_card_rects(self):
        width, height = settings.CARD_SIZE
        gap_x, gap_y = settings.CARD_GAP
        columns = settings.CARD_COLUMNS
        total = columns * width + (columns - 1) * gap_x
        left = (settings.SCREEN_WIDTH - total) // 2
        rects = []
        for index in range(len(self.game.track_ids)):
            row, column = divmod(index, columns)
            rects.append(pygame.Rect(
                left + column * (width + gap_x),
                settings.CARDS_TOP + row * (height + gap_y),
                width, height))
        return rects

    def _back(self):
        self.go_to(settings.STATE_MENU)

    def _start(self):
        track_id = self.game.track_ids[self.selected]
        self.go_to(settings.STATE_PLAY, restart=True, track_id=track_id)

    def _select_at(self, position):
        for index, rect in enumerate(self.card_rects):
            if rect.collidepoint(position):
                self.selected = index
                return True
        return False

    def _move(self, step):
        self.selected = (self.selected + step) % len(self.card_rects)

    def _handle_key(self, key):
        moves = {
            pygame.K_LEFT: -1, pygame.K_a: -1,
            pygame.K_RIGHT: 1, pygame.K_d: 1,
            pygame.K_UP: -settings.CARD_COLUMNS,
            pygame.K_w: -settings.CARD_COLUMNS,
            pygame.K_DOWN: settings.CARD_COLUMNS,
            pygame.K_s: settings.CARD_COLUMNS,
        }
        if key in moves:
            self._move(moves[key])
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            self._start()
        elif key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self._back()

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self._select_at(event.pos)
        elif event.type == pygame.KEYDOWN:
            self._handle_key(event.key)
        elif (event.type == pygame.MOUSEBUTTONDOWN
              and event.button == settings.LEFT_MOUSE_BUTTON
              and self._select_at(event.pos)):
            self._start()
            return
        self.handle_buttons(event)

    def draw(self, surface):
        fonts = self.game.fonts
        self.draw_background(surface)
        draw_text(surface, "ВЫБОР ТРАССЫ", fonts["big"], settings.COLOR_GOLD,
                  center=(settings.SCREEN_CENTER_X, settings.SELECT_TITLE_Y),
                  shadow=True)
        for index, rect in enumerate(self.card_rects):
            track = self.game.tracks[self.game.track_ids[index]]
            self._draw_card(surface, rect, track, index == self.selected)
        self.draw_buttons(surface)

    def _draw_card(self, surface, rect, track, selected):
        fonts = self.game.fonts
        border = settings.COLOR_GOLD if selected else settings.COLOR_GRAY
        pygame.draw.rect(surface, settings.COLOR_CARD, rect,
                         border_radius=settings.CARD_RADIUS)
        pygame.draw.rect(surface, border, rect,
                         width=settings.CARD_BORDER,
                         border_radius=settings.CARD_RADIUS)
        padding = settings.CARD_PADDING
        thumb_y = rect.top + (rect.height
                              - settings.CARD_THUMB_SIZE[1]) // 2
        surface.blit(track.thumbnail, (rect.left + padding, thumb_y))

        text_x = rect.left + settings.CARD_THUMB_SIZE[0] + padding * 2
        text_y = rect.top + settings.CARD_TEXT_TOP
        lines = (
            (track.name, fonts["normal"],
             settings.COLOR_GOLD if selected else settings.COLOR_WHITE),
            (track.difficulty, fonts["small"],
             settings.DIFFICULTY_COLORS.get(track.difficulty,
                                            settings.COLOR_WHITE)),
            (f"Рекорд: {self.game.high_score(track.track_id)}",
             fonts["small"], settings.COLOR_WHITE),
        )
        for index, (text, font, color) in enumerate(lines):
            draw_text(surface, text, font, color,
                      topleft=(text_x,
                               text_y + index * settings.CARD_LINE_HEIGHT))


class PlayState(State):

    def __init__(self, game):
        super().__init__(game)
        self.track_id = game.track_ids[0]
        self.track = game.tracks[self.track_id]
        self._reset()

    def _reset(self):
        images = self.game.images
        track = self.track
        position, heading = track.grid_slot(*settings.PLAYER_GRID)
        self.player = Player(images["player"], track, position, heading)
        self.player_group = pygame.sprite.GroupSingle(self.player)
        self.enemies = pygame.sprite.Group()
        for image, (ahead, lane, factor) in zip(images["enemies"],
                                                settings.ENEMY_GRID):
            offset = lane * track.half_width
            position, heading = track.grid_slot(ahead, offset)
            self.enemies.add(EnemyCar(
                image, track, position, heading, offset, factor))
        self.bonuses = pygame.sprite.Group()
        self.cones = pygame.sprite.Group()

        self.score = 0.0
        self.level = settings.START_LEVEL
        self.completed_laps = 0
        self.best_progress = self.player.tracker.progress
        self.race_time = 0.0
        self.countdown = float(settings.COUNTDOWN_SECONDS)
        self.last_count = settings.COUNTDOWN_SECONDS
        self.go_timer = 0.0
        self._spawn_items()

    def enter(self, restart=False, track_id=None, **params):
        if restart:
            if track_id is not None:
                self.track_id = track_id
                self.track = self.game.tracks[track_id]
            self._reset()
            self.game.sounds.play_music()
            self.game.sounds.play("beep")
        else:
            self.game.sounds.unpause_music()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (
            pygame.K_ESCAPE, pygame.K_p
        ):
            self.go_to(settings.STATE_PAUSE)

    def _spawn_items(self):
        self.bonuses.empty()
        self.cones.empty()
        taken = []
        steps = self.level - settings.START_LEVEL
        cone_count = (settings.CONE_BASE_COUNT
                      + steps * settings.CONE_PER_LEVEL)
        for _ in range(cone_count):
            self._place_item(Cone, "cone", self.cones, taken)
        for _ in range(settings.COIN_COUNT):
            self._place_item(Coin, "coin", self.bonuses, taken)
        damaged = self.player.hp < settings.PLAYER_MAX_HP
        if damaged and random.random() < settings.REPAIR_CHANCE:
            self._place_item(RepairKit, "repair", self.bonuses, taken)

    def _place_item(self, item_class, image_key, group, taken):
        point = self.track.random_road_point(taken)
        if point is None:
            return
        taken.append(point)
        group.add(item_class(self.game.images[image_key], point))

    def update(self, dt):
        self.go_timer = max(0.0, self.go_timer - dt)
        if self.countdown > 0:
            self._update_countdown(dt)
            return

        self.race_time += dt
        self.player_group.update(dt)
        self.enemies.update(dt, self.level, self.player)
        self._handle_collisions()
        if not self.player.is_alive:
            self._finish(won=False)
            return
        self._update_progress()

    def _update_countdown(self, dt):
        self.countdown = max(0.0, self.countdown - dt)
        count = math.ceil(self.countdown)
        if count == self.last_count:
            return
        self.last_count = count
        if count == 0:
            self.go_timer = settings.GO_DISPLAY_SECONDS
            self.game.sounds.play("go")
        else:
            self.game.sounds.play("beep")

    def _hit_player(self):
        if self.player.take_hit():
            self.game.sounds.play("crash")

    def _handle_collisions(self):
        collide = pygame.sprite.collide_mask
        touching = pygame.sprite.spritecollide(
            self.player, self.enemies, False, collide)
        if self.player.is_ghost:
            if touching:
                self.player.hold_ghost()
        else:
            self._collide_with_obstacles(touching, collide)

        for bonus in pygame.sprite.spritecollide(
                self.player, self.bonuses, True, collide):
            self.score += bonus.apply(self.player)
            self.game.sounds.play(bonus.sound_name)

        pygame.sprite.groupcollide(self.enemies, self.cones, False, True,
                                   collide)

    def _collide_with_obstacles(self, touching, collide):
        for enemy in touching:
            self.player.bump(enemy.position,
                             settings.BUMP_SPEED_KEEP_PLAYER)
            enemy.bump(self.player.position,
                       settings.BUMP_SPEED_KEEP_ENEMY)
            self._hit_player()
        for _ in pygame.sprite.spritecollide(
                self.player, self.cones, True, collide):
            self.player.speed *= settings.CONE_SPEED_KEEP
            self._hit_player()

    def _update_progress(self):
        progress = self.player.tracker.progress
        if progress > self.best_progress:
            self.score += ((progress - self.best_progress)
                           * settings.SCORE_PER_LAP_PROGRESS)
            self.best_progress = progress
        laps = self.player.tracker.laps_done
        if laps > self.completed_laps:
            self._complete_lap(laps)

    def _complete_lap(self, laps):
        self.score += settings.LAP_POINTS * self.level
        self.completed_laps = laps
        if laps >= settings.LAPS_TO_WIN:
            self._finish(won=True)
            return
        self.level = laps + settings.START_LEVEL
        self.game.sounds.play("lap")
        self._spawn_items()

    def _place(self):
        mine = self.player.tracker.progress
        ahead = sum(1 for enemy in self.enemies
                    if enemy.tracker.progress > mine)
        return ahead + 1

    def _finish(self, won):
        place = self._place()
        final_score = int(self.score)
        if won:
            final_score += settings.PLACE_POINTS[place - 1]
        is_record = self.game.submit_score(self.track_id, final_score)
        self.game.sounds.stop_music()
        self.game.sounds.play("finish" if won else "game_over")
        self.game.states.change(
            settings.STATE_RESULT, won=won, score=final_score,
            place=place, race_time=self.race_time,
            laps=self.completed_laps, is_record=is_record,
            track_id=self.track_id)

    def draw_scene(self, surface):
        self.track.draw(surface)
        self.bonuses.draw(surface)
        self.cones.draw(surface)
        self.enemies.draw(surface)
        self.player_group.draw(surface)

    def draw(self, surface):
        self.draw_scene(surface)
        score = int(self.score)
        draw_hud(
            surface,
            self.game.fonts,
            self.track.hud_rect,
            score=score,
            best=max(score, self.game.high_score(self.track_id)),
            level=min(self.level, settings.LAPS_TO_WIN),
            place=self._place(),
            race_time=self.race_time,
            hp=self.player.hp,
        )
        self._draw_countdown(surface)

    def _draw_countdown(self, surface):
        if self.countdown > 0:
            text, color = str(math.ceil(self.countdown)), settings.COLOR_GOLD
        elif self.go_timer > 0:
            text, color = "GO!", settings.COLOR_GREEN
        else:
            return
        draw_text(surface, text, self.game.fonts["huge"], color,
                  center=(settings.SCREEN_CENTER_X, settings.COUNTDOWN_Y),
                  shadow=True)


class PauseState(State):

    def __init__(self, game):
        super().__init__(game)
        self.buttons = make_button_column(
            (
                ("Продолжить", self._resume),
                ("Заново", self._restart),
                ("В меню", self._to_menu),
            ),
            game.fonts["normal"],
            settings.PAUSE_BUTTONS_Y,
        )

    def enter(self, **params):
        self.game.sounds.pause_music()

    def _resume(self):
        self.go_to(settings.STATE_PLAY)

    def _restart(self):
        self.go_to(settings.STATE_PLAY, restart=True)

    def _to_menu(self):
        self.go_to(settings.STATE_MENU)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (
            pygame.K_ESCAPE, pygame.K_p
        ):
            self._resume()
        self.handle_buttons(event)

    def draw(self, surface):
        self.game.states.get(settings.STATE_PLAY).draw_scene(surface)
        draw_overlay(surface)
        draw_text(surface, "ПАУЗА", self.game.fonts["title"],
                  settings.COLOR_GOLD,
                  center=(settings.SCREEN_CENTER_X, settings.PAUSE_TITLE_Y),
                  shadow=True)
        self.draw_buttons(surface)


class ResultState(State):

    def __init__(self, game):
        super().__init__(game)
        self.won = False
        self.track_name = ""
        self.lines = []
        self.is_record = False
        self.buttons = make_button_column(
            (
                ("Заново", self._restart),
                ("Выбор трассы", self._choose_track),
                ("В меню", self._to_menu),
            ),
            game.fonts["normal"],
            settings.RESULT_BUTTONS_Y,
        )

    def enter(self, won=False, score=0, place=0, race_time=0.0, laps=0,
              is_record=False, track_id=None, **params):
        self.won = won
        self.is_record = is_record
        self.track_name = self.game.tracks[track_id].name
        if won:
            self.lines = [
                f"Место: {place} из {settings.CAR_COUNT}",
                f"Время: {format_time(race_time)}",
            ]
        else:
            self.lines = [
                f"Пройдено кругов: {laps} из {settings.LAPS_TO_WIN}",
            ]
        self.lines.append(f"Счёт: {score}")
        self.lines.append(f"Рекорд: {self.game.high_score(track_id)}")

    def _restart(self):
        self.go_to(settings.STATE_PLAY, restart=True)

    def _choose_track(self):
        self.go_to(settings.STATE_TRACK_SELECT)

    def _to_menu(self):
        self.go_to(settings.STATE_MENU)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_r):
                self._restart()
            elif event.key == pygame.K_ESCAPE:
                self._to_menu()
        self.handle_buttons(event)

    def draw(self, surface):
        fonts = self.game.fonts
        center_x = settings.SCREEN_CENTER_X
        self.game.states.get(settings.STATE_PLAY).draw_scene(surface)
        draw_overlay(surface)
        title, color = (("ФИНИШ!", settings.COLOR_GOLD) if self.won
                        else ("АВАРИЯ!", settings.COLOR_RED))
        draw_text(surface, title, fonts["title"], color,
                  center=(center_x, settings.RESULT_TITLE_Y), shadow=True)
        draw_text(surface, f"Трасса: {self.track_name}", fonts["small"],
                  settings.COLOR_WHITE,
                  center=(center_x, settings.RESULT_SUBTITLE_Y))
        for index, line in enumerate(self.lines):
            y = settings.RESULT_START_Y + index * settings.RESULT_LINE_SPACING
            draw_text(surface, line, fonts["normal"], settings.COLOR_WHITE,
                      center=(center_x, y))
        if self.is_record:
            y = (settings.RESULT_START_Y
                 + len(self.lines) * settings.RESULT_LINE_SPACING)
            draw_text(surface, "Новый рекорд!", fonts["normal"],
                      settings.COLOR_GOLD, center=(center_x, y))
        self.draw_buttons(surface)
