import bisect
import math
import random

import pygame

import settings


def resample(points, step):
    cleaned = [points[0]]
    for point in points[1:]:
        if point.distance_to(cleaned[-1]) > settings.MIN_SEGMENT_LENGTH:
            cleaned.append(point)
    if cleaned[-1].distance_to(cleaned[0]) <= settings.MIN_SEGMENT_LENGTH:
        cleaned.pop()
    count = len(cleaned)
    lengths = [0.0]
    for i in range(count):
        lengths.append(
            lengths[-1] + cleaned[i].distance_to(cleaned[(i + 1) % count]))
    total = lengths[-1]
    amount = max(settings.MIN_PATH_POINTS, round(total / step))
    spacing = total / amount
    result = []
    for k in range(amount):
        distance = k * spacing
        i = min(bisect.bisect_right(lengths, distance) - 1, count - 1)
        fraction = (distance - lengths[i]) / (lengths[i + 1] - lengths[i])
        start, end = cleaned[i], cleaned[(i + 1) % count]
        result.append(start + (end - start) * fraction)
    return result, spacing


class LapTracker:

    def __init__(self, track, position):
        self.points = track.centerline
        self.count = len(self.points)
        self.index = min(
            range(self.count),
            key=lambda i: position.distance_to(self.points[i]))
        self.progress = self._wrap(self.index) / self.count

    def _wrap(self, delta):
        half = self.count / 2
        return (delta + half) % self.count - half

    def update(self, position):
        best = self.index
        best_distance = position.distance_to(self.points[best])
        for offset in range(-settings.TRACKER_WINDOW,
                            settings.TRACKER_WINDOW + 1):
            index = (self.index + offset) % self.count
            distance = position.distance_to(self.points[index])
            if distance < best_distance:
                best, best_distance = index, distance
        self.progress += self._wrap(best - self.index) / self.count
        self.index = best

    @property
    def laps_done(self):
        return max(0, math.floor(self.progress))


class Track:

    def __init__(self, definition):
        self.track_id = definition.track_id
        self.name = definition.name
        self.difficulty = definition.difficulty
        self.width = definition.width
        self.features = definition.features
        self.half_width = definition.width / 2
        self.centerline, self.step = resample(
            definition.points, settings.PATH_STEP)
        self.tangents, self.normals = self._build_frames()
        self.start_point = self.centerline[0]
        self._road_mask = self._build_mask(self.half_width)
        self.hud_rect = pygame.Rect(
            0, 0, settings.SCREEN_WIDTH, settings.HUD_BAR_HEIGHT)
        self.surface = self._render()
        self.thumbnail = pygame.transform.smoothscale(
            self.surface, settings.CARD_THUMB_SIZE)

    def _build_frames(self):
        count = len(self.centerline)
        tangents, normals = [], []
        for i in range(count):
            tangent = (self.centerline[(i + 1) % count]
                       - self.centerline[i - 1]).normalize()
            tangents.append(tangent)
            normals.append(pygame.Vector2(-tangent.y, tangent.x))
        return tangents, normals

    def lane_path(self, offset):
        return [point + normal * offset
                for point, normal in zip(self.centerline, self.normals)]

    def grid_slot(self, ahead, lane_offset):
        index = round(ahead / self.step) % len(self.centerline)
        tangent = self.tangents[index]
        position = (self.centerline[index]
                    + self.normals[index] * lane_offset)
        heading = math.degrees(math.atan2(tangent.x, -tangent.y))
        return position, heading % settings.FULL_CIRCLE_DEG

    def on_road(self, position):
        x, y = int(position.x), int(position.y)
        if not (0 <= x < settings.SCREEN_WIDTH
                and 0 <= y < settings.SCREEN_HEIGHT):
            return False
        return bool(self._road_mask.get_at((x, y)))

    def random_road_point(self, avoid=()):
        count = len(self.centerline)
        for _ in range(settings.ITEM_PLACE_ATTEMPTS):
            index = random.randrange(count)
            limit = settings.ITEM_LATERAL_FRACTION * self.half_width
            shift = random.uniform(-limit, limit)
            point = self.centerline[index] + self.normals[index] * shift
            if point.distance_to(self.start_point) < (
                settings.ITEM_START_CLEARANCE
            ):
                continue
            if any(point.distance_to(other) < settings.ITEM_MIN_DISTANCE
                   for other in avoid):
                continue
            return point
        return None

    def draw(self, surface):
        surface.blit(self.surface, (0, 0))

    def _build_mask(self, radius):
        layer = pygame.Surface(
            (settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT),
            pygame.SRCALPHA)
        for point in self.centerline:
            pygame.draw.circle(layer, settings.MASK_FILL, point, radius)
        return pygame.mask.from_surface(layer)

    def _render(self):
        surface = pygame.Surface(
            (settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT))
        surface.fill(settings.COLOR_GRASS)
        self._draw_grass_dots(surface)
        shoulder = (self.half_width + settings.CURB_WIDTH // 2
                    + settings.SHOULDER_WIDTH)
        for point in self.centerline:
            pygame.draw.circle(surface, settings.COLOR_SAND, point, shoulder)
        for point in self.centerline:
            pygame.draw.circle(surface, settings.COLOR_ASPHALT, point,
                               self.half_width)
        self._draw_curb(surface, self.half_width)
        self._draw_curb(surface, -self.half_width)
        self._draw_center_dashes(surface)
        self._draw_start_line(surface)
        self._draw_decor(surface, shoulder)
        return surface

    def _draw_decor(self, surface, shoulder):
        rng = random.Random(f"{settings.GRASS_DOT_SEED}{self.track_id}")
        free = self._build_mask(shoulder + settings.TREE_ROAD_MARGIN)
        placed = []
        for kind, *box in self.features:
            rect = pygame.Rect(box)
            placed.append(rect.inflate(settings.TREE_ROAD_MARGIN,
                                       settings.TREE_ROAD_MARGIN))
            self._draw_feature(surface, kind, rect)
        for _ in range(settings.BUILDING_COUNT):
            self._draw_building(surface, rng, free, placed)
        for _ in range(settings.TREE_COUNT):
            self._draw_tree(surface, rng, free, placed)

    def _draw_feature(self, surface, kind, rect):
        if kind == "pond":
            border = rect.inflate(settings.POND_BORDER * 2,
                                  settings.POND_BORDER * 2)
            pygame.draw.ellipse(surface, settings.COLOR_POND_EDGE, border)
            pygame.draw.ellipse(surface, settings.COLOR_POND, rect)
        elif kind == "pit":
            pygame.draw.rect(surface, settings.COLOR_PIT_WALL, rect)
            roof = pygame.Rect(rect.left, rect.top, rect.width,
                               rect.height - settings.PIT_STRIPE_HEIGHT)
            pygame.draw.rect(surface, settings.COLOR_ROOF, roof)
            pygame.draw.rect(surface, settings.COLOR_ROOF_DARK, roof,
                             width=settings.DASH_WIDTH // 2)
        elif kind == "parking":
            pygame.draw.rect(surface, settings.COLOR_PARKING, rect)
        elif kind == "stands":
            pygame.draw.rect(surface, settings.COLOR_STAND, rect)
            pad = settings.STAND_PADDING
            step = settings.SEAT_SIZE + settings.SEAT_GAP
            for x in range(rect.left + pad, rect.right - pad - 1, step):
                for y in range(rect.top + pad, rect.bottom - pad - 1, step):
                    pygame.draw.rect(
                        surface, settings.COLOR_SEAT,
                        (x, y, settings.SEAT_SIZE, settings.SEAT_SIZE))

    def _is_free(self, free, rect):
        if (rect.left < 0 or rect.top < 0
                or rect.right > settings.SCREEN_WIDTH
                or rect.bottom > settings.SCREEN_HEIGHT
                or rect.colliderect(self.hud_rect)):
            return False
        right, bottom = rect.right - 1, rect.bottom - 1
        corners = ((rect.left, rect.top), (right, rect.top),
                   (rect.left, bottom), (right, bottom), rect.center)
        return not any(free.get_at(corner) for corner in corners)

    def _draw_tree(self, surface, rng, free, placed):
        for _ in range(settings.DECOR_ATTEMPTS):
            radius = rng.randint(*settings.TREE_RADIUS_RANGE)
            center = (rng.randrange(settings.SCREEN_WIDTH),
                      rng.randrange(settings.SCREEN_HEIGHT))
            rect = pygame.Rect(0, 0, radius * 2, radius * 2)
            rect.center = center
            if (self._is_free(free, rect)
                    and not any(rect.colliderect(o) for o in placed)):
                placed.append(rect)
                pygame.draw.circle(surface, settings.COLOR_TREE, center,
                                   radius)
                pygame.draw.circle(
                    surface, settings.COLOR_TREE_LIGHT,
                    (center[0] - radius // 3, center[1] - radius // 3),
                    radius // 2)
                return

    def _draw_building(self, surface, rng, free, placed):
        for _ in range(settings.DECOR_ATTEMPTS):
            width = rng.randint(*settings.BUILDING_SIZE_RANGE[0])
            height = rng.randint(*settings.BUILDING_SIZE_RANGE[1])
            rect = pygame.Rect(
                rng.randrange(settings.SCREEN_WIDTH - width),
                rng.randrange(settings.SCREEN_HEIGHT - height),
                width, height)
            if (self._is_free(free, rect)
                    and not any(rect.colliderect(o) for o in placed)):
                placed.append(rect)
                pygame.draw.rect(surface, settings.COLOR_ROOF, rect)
                half = pygame.Rect(rect.left, rect.top, rect.width // 2,
                                   rect.height)
                pygame.draw.rect(surface, settings.COLOR_ROOF_DARK, half)
                return

    def _draw_grass_dots(self, surface):
        rng = random.Random(settings.GRASS_DOT_SEED)
        for _ in range(settings.GRASS_DOT_COUNT):
            point = (rng.randrange(settings.SCREEN_WIDTH),
                     rng.randrange(settings.SCREEN_HEIGHT))
            pygame.draw.circle(surface, settings.COLOR_GRASS_DARK, point,
                               settings.GRASS_DOT_RADIUS)

    def _draw_curb(self, surface, offset):
        points = self.lane_path(offset)
        count = len(points)
        for i, start in enumerate(points):
            stripe = (i // settings.CURB_STRIPE_POINTS) % 2
            color = (settings.COLOR_CURB_RED if stripe == 0
                     else settings.COLOR_CURB_WHITE)
            pygame.draw.line(surface, color, start,
                             points[(i + 1) % count], settings.CURB_WIDTH)

    def _draw_center_dashes(self, surface):
        points = self.centerline
        count = len(points)
        for i, start in enumerate(points):
            if (i // settings.DASH_POINTS) % 2 == 0:
                pygame.draw.line(surface, settings.COLOR_CENTER_LINE,
                                 start, points[(i + 1) % count],
                                 settings.DASH_WIDTH)

    def _draw_start_line(self, surface):
        cell = settings.START_LINE_CELL
        columns = settings.START_LINE_COLUMNS
        rows = max(2, round(self.width / cell))
        row_size = self.width / rows
        origin = self.centerline[0]
        tangent, normal = self.tangents[0], self.normals[0]
        for row in range(rows):
            for column in range(columns):
                along = (column - columns / 2) * cell
                across = -self.half_width + row * row_size
                corners = [
                    origin + tangent * (along + da * cell)
                    + normal * (across + db * row_size)
                    for da, db in ((0, 0), (1, 0), (1, 1), (0, 1))
                ]
                dark = (row + column) % 2 == 0
                color = settings.COLOR_BLACK if dark else settings.COLOR_WHITE
                pygame.draw.polygon(surface, color, corners)
