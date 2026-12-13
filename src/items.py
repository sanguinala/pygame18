import pygame

import settings


class TrackItem(pygame.sprite.Sprite):

    def __init__(self, image, position):
        super().__init__()
        self.image = image
        self.rect = image.get_rect(
            center=(round(position.x), round(position.y)))
        self.mask = pygame.mask.from_surface(image)


class Coin(TrackItem):

    sound_name = "coin"

    def apply(self, player):
        return settings.COIN_POINTS


class RepairKit(TrackItem):

    sound_name = "repair"

    def apply(self, player):
        player.heal(settings.REPAIR_HP)
        return settings.REPAIR_POINTS


class Cone(TrackItem):
    pass
