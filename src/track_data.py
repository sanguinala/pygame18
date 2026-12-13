from collections import namedtuple

import pygame

import settings

TrackDefinition = namedtuple(
    "TrackDefinition", "track_id name difficulty width points features",
    defaults=((),))


def spline(control_points):
    points = [pygame.Vector2(point) for point in control_points]
    count = len(points)
    path = []
    for i in range(count):
        p0, p1 = points[i - 1], points[i]
        p2, p3 = points[(i + 1) % count], points[(i + 2) % count]
        for k in range(settings.SPLINE_SAMPLES):
            t = k / settings.SPLINE_SAMPLES
            path.append(0.5 * (
                2 * p1
                + (p2 - p0) * t
                + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return path


GRAND_PRIX_POINTS = (
    (500, 185), (760, 185), (990, 185), (1066, 216), (1097, 292),
    (1066, 368), (990, 400), (930, 398), (868, 418), (838, 470),
    (835, 540), (809, 604), (745, 630), (640, 630), (610, 630),
    (546, 604), (520, 540), (520, 440), (495, 380), (435, 355),
    (375, 380), (350, 440), (335, 500), (285, 540), (215, 548),
    (150, 520), (118, 440), (118, 320), (150, 240), (215, 195),
    (330, 185),
)
GRAND_PRIX_FEATURES = (
    ("pit", 440, 52, 330, 46),
    ("pond", 40, 628, 170, 74),
    ("stands", 242, 296, 100, 40),
    ("stands", 990, 545, 150, 44),
    ("parking", 1040, 632, 120, 60),
)

WINDING_POINTS = (
    (600, 630), (900, 630), (1040, 595), (1085, 500), (1092, 370),
    (1080, 250), (1040, 160), (950, 130), (860, 135), (780, 175),
    (745, 240), (735, 300), (695, 375), (592, 408), (490, 375),
    (450, 300), (440, 235), (410, 170), (330, 138), (220, 148),
    (130, 240), (112, 420), (150, 565), (290, 622),
)
WINDING_FEATURES = (
    ("pond", 880, 280, 90, 150),
    ("stands", 190, 300, 110, 40),
)

AUTODROME_POINTS = (
    (450, 632), (620, 634), (720, 630), (790, 604), (860, 618),
    (940, 634), (1040, 604), (1105, 520), (1105, 415), (1040, 340),
    (950, 310), (908, 252), (888, 192), (830, 148), (740, 130),
    (650, 128), (520, 138), (420, 172), (320, 215), (230, 290),
    (185, 385), (170, 470), (205, 565), (290, 622), (370, 634),
)
AUTODROME_FEATURES = (
    ("pond", 300, 350, 170, 100),
    ("stands", 640, 420, 150, 44),
    ("parking", 700, 300, 120, 60),
)


def build_definitions():
    return (
        TrackDefinition("grand_prix", "Гран-при", "Лёгкая", 130,
                        spline(GRAND_PRIX_POINTS), GRAND_PRIX_FEATURES),
        TrackDefinition("winding", "Извилистая", "Средняя", 115,
                        spline(WINDING_POINTS), WINDING_FEATURES),
        TrackDefinition("autodrome", "Автодром", "Сложная", 110,
                        spline(AUTODROME_POINTS), AUTODROME_FEATURES),
    )
