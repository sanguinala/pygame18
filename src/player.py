import pygame

import settings
from car import Car


class Player(Car):

    def __init__(self, image, track, position, heading):
        super().__init__(image, track, position, heading,
                         settings.PLAYER_MAX_SPEED)
        self.hp = settings.PLAYER_MAX_HP
        self.ghost_ms = 0.0

    @property
    def is_alive(self):
        return self.hp > 0

    @property
    def is_ghost(self):
        return self.ghost_ms > 0

    def update(self, dt):
        self.ghost_ms = max(0.0, self.ghost_ms - dt * settings.MS_IN_SECOND)
        self.ghost = self.is_ghost
        keys = pygame.key.get_pressed()
        forward = keys[pygame.K_UP] or keys[pygame.K_w]
        backward = keys[pygame.K_DOWN] or keys[pygame.K_s]
        right = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        left = keys[pygame.K_LEFT] or keys[pygame.K_a]
        self.drive(int(forward) - int(backward), int(right) - int(left), dt)

    def take_hit(self):
        if self.is_ghost:
            return False
        self.hp -= settings.HIT_DAMAGE
        self.ghost_ms = settings.GHOST_MS
        return True

    def hold_ghost(self):
        self.ghost_ms = max(self.ghost_ms, settings.GHOST_HOLD_MS)

    def heal(self, amount):
        self.hp = min(self.hp + amount, settings.PLAYER_MAX_HP)
