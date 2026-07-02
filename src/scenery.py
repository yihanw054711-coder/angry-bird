"""
场景绘制模块
=============
渐变天空、云朵、远山、草地等背景元素
"""
import pygame
import math
from . import settings as S


class Background:
    """游戏背景（预渲染天空渐变以提升性能）"""
    def __init__(self):
        self.sky = self._make_gradient_sky()
        self.clouds = [
            {"x": 150, "y": 90, "scale": 1.0, "speed": 0.15},
            {"x": 450, "y": 140, "scale": 0.7, "speed": 0.1},
            {"x": 750, "y": 70, "scale": 1.2, "speed": 0.2},
            {"x": 950, "y": 160, "scale": 0.8, "speed": 0.12},
        ]

    def _make_gradient_sky(self):
        """预渲染天空渐变到一个 Surface"""
        sky = pygame.Surface((S.WIDTH, S.GROUND_Y))
        for y in range(S.GROUND_Y):
            ratio = y / S.GROUND_Y
            r = int(S.SKY_TOP[0] + (S.SKY_BOTTOM[0] - S.SKY_TOP[0]) * ratio)
            g = int(S.SKY_TOP[1] + (S.SKY_BOTTOM[1] - S.SKY_TOP[1]) * ratio)
            b = int(S.SKY_TOP[2] + (S.SKY_BOTTOM[2] - S.SKY_TOP[2]) * ratio)
            pygame.draw.line(sky, (r, g, b), (0, y), (S.WIDTH, y))
        return sky

    def update(self):
        """云朵缓慢飘动"""
        for c in self.clouds:
            c["x"] += c["speed"]
            if c["x"] > S.WIDTH + 80:
                c["x"] = -80

    def _draw_cloud(self, screen, x, y, scale):
        x, y = int(x), int(y)
        s = scale
        pygame.draw.circle(screen, S.CLOUD, (x, y), int(25 * s))
        pygame.draw.circle(screen, S.CLOUD, (x + int(25 * s), y + int(5 * s)), int(20 * s))
        pygame.draw.circle(screen, S.CLOUD, (x - int(25 * s), y + int(5 * s)), int(18 * s))
        pygame.draw.circle(screen, S.CLOUD, (x + int(5 * s), y - int(12 * s)), int(18 * s))
        pygame.draw.ellipse(screen, S.CLOUD,
                            (x - int(35 * s), y, int(70 * s), int(20 * s)))

    def _draw_hills(self, screen):
        """远山"""
        hill_color = (150, 205, 130)
        pygame.draw.ellipse(screen, hill_color, (-100, S.GROUND_Y - 120, 500, 240))
        pygame.draw.ellipse(screen, (140, 195, 120), (500, S.GROUND_Y - 90, 500, 180))
        pygame.draw.ellipse(screen, hill_color, (750, S.GROUND_Y - 140, 550, 280))

    def draw(self, screen):
        # 天空
        screen.blit(self.sky, (0, 0))
        # 远山
        self._draw_hills(screen)
        # 云朵
        for c in self.clouds:
            self._draw_cloud(screen, c["x"], c["y"], c["scale"])
        # 地面
        pygame.draw.rect(screen, S.DIRT, (0, S.GROUND_Y, S.WIDTH, S.HEIGHT - S.GROUND_Y))
        pygame.draw.rect(screen, S.GRASS, (0, S.GROUND_Y, S.WIDTH, 14))
        pygame.draw.rect(screen, S.GROUND_DARK, (0, S.GROUND_Y + 14, S.WIDTH, 4))
        # 草叶点缀
        for gx in range(0, S.WIDTH, 24):
            pygame.draw.line(screen, S.GROUND, (gx, S.GROUND_Y), (gx - 3, S.GROUND_Y - 6), 2)
            pygame.draw.line(screen, S.GROUND, (gx + 6, S.GROUND_Y), (gx + 9, S.GROUND_Y - 5), 2)


def draw_slingshot(screen, bird=None, dragging=False):
    """画弹弓（Y字形木叉）"""
    base_x = S.SLING_X
    # 后叉（在鸟后面画）
    pygame.draw.line(screen, S.WOOD_DARK, (base_x - 12, S.SLING_Y),
                     (base_x - 18, S.GROUND_Y), 12)
    # 橡皮筋后半段
    if dragging and bird is not None:
        pygame.draw.line(screen, (90, 55, 35), (base_x + 14, S.SLING_Y - 8),
                         (int(bird.x), int(bird.y)), 6)


def draw_slingshot_front(screen, bird=None, dragging=False):
    """画弹弓前叉和前橡皮筋（在鸟前面画）"""
    base_x = S.SLING_X
    if dragging and bird is not None:
        pygame.draw.line(screen, (110, 70, 45), (base_x - 12, S.SLING_Y - 8),
                         (int(bird.x), int(bird.y)), 6)
    # 前叉
    pygame.draw.line(screen, S.WOOD, (base_x + 12, S.SLING_Y),
                     (base_x + 8, S.GROUND_Y), 12)
    pygame.draw.line(screen, S.WOOD, (base_x - 12, S.SLING_Y),
                     (base_x - 14, S.SLING_Y - 20), 10)
    pygame.draw.line(screen, S.WOOD, (base_x + 12, S.SLING_Y),
                     (base_x + 14, S.SLING_Y - 20), 10)
