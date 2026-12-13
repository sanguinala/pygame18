import math
import random

import pygame

import settings
from car import Car


def _turn_angle(first, second):
    cross = first.x * second.y - first.y * second.x
    return math.atan2(cross, first.dot(second))


class EnemyCar(Car):

    def __init__(self, image, track, position, heading, lane_offset,
                 speed_factor):
        super().__init__(image, track, position, heading,
                         settings.ENEMY_BASE_SPEED)
        self.path = track.lane_path(lane_offset)
        self.speed_factor = speed_factor
        self.path_index = self._nearest_index()
        self.wobble_phase = random.uniform(0.0, math.tau)
        self.age = 0.0

    def update(self, dt, level, player):
        self.age += dt
        self.max_speed = self._speed_for_level(level)
        self._advance_path_index()
        steer = self._steer_toward(self._target_point())
        self.drive(self._throttle(player), steer, dt)

    def _speed_for_level(self, level):
        steps = level - settings.START_LEVEL
        speed = min(settings.ENEMY_BASE_SPEED
                    + steps * settings.ENEMY_SPEED_STEP,
                    settings.ENEMY_MAX_SPEED)
        return speed * self.speed_factor

    def _is_blocked_by(self, car):
        if car.is_ghost:
            return False
        offset = car.position - self.position
        ahead = offset.dot(self.direction)
        side = abs(offset.dot(
            pygame.Vector2(-self.direction.y, self.direction.x)))
        return (0 < ahead < settings.ENEMY_FOLLOW_DISTANCE
                and side < settings.ENEMY_FOLLOW_WIDTH)

    def _throttle(self, player):
        target = min(self.max_speed, self._corner_speed_limit())
        if self._is_blocked_by(player):
            target = min(target, max(player.speed, settings.ENEMY_MIN_SPEED))
        if self.speed < target:
            return settings.FULL_THROTTLE
        if self.speed > target + settings.ENEMY_BRAKE_MARGIN:
            return -settings.FULL_THROTTLE
        return 0.0

    def _direction_at(self, index):
        count = len(self.path)
        return self.path[(index + 1) % count] - self.path[index % count]

    def _corner_speed_limit(self):
        here = self._direction_at(self.path_index)
        ahead = self._direction_at(
            self.path_index + settings.ENEMY_LOOKAHEAD_POINTS)
        turn = max(abs(_turn_angle(here, ahead)), settings.MIN_TURN_ANGLE)
        radius = settings.ENEMY_LOOKAHEAD_DISTANCE / turn
        limit = (math.radians(settings.STEER_RATE) * radius
                 * settings.ENEMY_CORNER_GRIP)
        return max(limit, settings.ENEMY_MIN_SPEED)

    def _nearest_index(self):
        return min(range(len(self.path)),
                   key=lambda i: self.position.distance_to(self.path[i]))

    def _advance_path_index(self):
        for _ in range(settings.ENEMY_PATH_SEARCH_WINDOW):
            following = (self.path_index + 1) % len(self.path)
            if (self.position.distance_to(self.path[following])
                    < self.position.distance_to(self.path[self.path_index])):
                self.path_index = following
            else:
                break

    def _target_point(self):
        count = len(self.path)
        index = (self.path_index + settings.ENEMY_LOOKAHEAD_POINTS) % count
        target = self.path[index]
        tangent = self.path[(index + 1) % count] - target
        normal = pygame.Vector2(-tangent.y, tangent.x).normalize()
        wobble = math.sin(self.age * settings.ENEMY_WOBBLE_FREQUENCY
                          + self.wobble_phase)
        return target + normal * wobble * settings.ENEMY_WOBBLE_AMPLITUDE

    def _steer_toward(self, target):
        to_target = target - self.position
        desired = math.degrees(math.atan2(to_target.x, -to_target.y))
        half = settings.HALF_CIRCLE_DEG
        diff = (desired - self.heading + half) % settings.FULL_CIRCLE_DEG
        diff -= half
        return max(-1.0, min(1.0, diff / settings.ENEMY_STEER_SOFT_ANGLE))
