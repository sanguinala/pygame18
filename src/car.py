import math

import pygame

import settings
from track import LapTracker


class Car(pygame.sprite.Sprite):

    def __init__(self, image, track, position, heading, max_speed):
        super().__init__()
        self.base_image = image
        self.track = track
        self.position = pygame.Vector2(position)
        self.heading = float(heading)
        self.speed = 0.0
        self.max_speed = max_speed
        self.ghost = False
        self.tracker = LapTracker(track, self.position)
        self._refresh_image()

    @property
    def direction(self):
        radians = math.radians(self.heading)
        return pygame.Vector2(math.sin(radians), -math.cos(radians))

    def drive(self, throttle, steer, dt):
        on_road = self.track.on_road(self.position)
        limit = self.max_speed
        if not on_road:
            limit = min(limit, settings.OFFROAD_MAX_SPEED)
        self._apply_throttle(throttle, limit, dt)
        if self.speed > limit:
            self.speed = max(limit,
                             self.speed - settings.OFFROAD_DRAG * dt)
        self._steer(steer, dt)
        self.position += self.direction * self.speed * dt
        self._clamp_to_screen()
        self.tracker.update(self.position)
        self._refresh_image()

    def bump(self, source, speed_keep):
        away = self.position - source
        if away.length_squared() == 0:
            away = -self.direction
        self.position += away.normalize() * settings.BUMP_DISTANCE
        self.speed *= speed_keep

    def _apply_throttle(self, throttle, limit, dt):
        if throttle > 0:
            if self.speed < limit:
                self.speed = min(
                    limit, self.speed + settings.ACCELERATION * dt)
        elif throttle < 0:
            if self.speed > 0:
                self.speed = max(
                    0.0, self.speed - settings.BRAKE_DECELERATION * dt)
            else:
                self.speed = max(-settings.REVERSE_MAX_SPEED,
                                 self.speed - settings.ACCELERATION * dt)
        else:
            friction = settings.FRICTION * dt
            if abs(self.speed) <= friction:
                self.speed = 0.0
            else:
                self.speed -= math.copysign(friction, self.speed)

    def _steer(self, steer, dt):
        authority = max(-1.0, min(
            1.0, self.speed / settings.STEER_REFERENCE_SPEED))
        turn = steer * settings.STEER_RATE * authority * dt
        self.heading = (self.heading + turn) % settings.FULL_CIRCLE_DEG

    def _clamp_to_screen(self):
        margin = settings.CAR_SCREEN_MARGIN
        self.position.x = max(
            margin, min(self.position.x, settings.SCREEN_WIDTH - margin))
        self.position.y = max(
            margin, min(self.position.y, settings.SCREEN_HEIGHT - margin))

    def _refresh_image(self):
        rotated = pygame.transform.rotate(self.base_image, -self.heading)
        self.mask = pygame.mask.from_surface(rotated)
        if self.ghost:
            rotated.fill((*settings.COLOR_WHITE, settings.GHOST_ALPHA),
                         special_flags=pygame.BLEND_RGBA_MULT)
        self.image = rotated
        self.rect = self.image.get_rect(
            center=(round(self.position.x), round(self.position.y)))
