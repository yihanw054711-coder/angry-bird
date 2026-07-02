"""
障碍物 / 敌人模块
==================
木箱、石块、玻璃、小猪，各有不同血量和外观。
支持被撞飞、旋转（简易物理）。
"""
import pygame
import math
from . import settings as S
from . import assets_loader as A


class Obstacle:
    """障碍物基类"""
    SCORE = S.SCORE_WOOD

    def __init__(self, x, y, w, h, strength, color, color_dark):
        self.x = float(x)
        self.y = float(y)
        self.w = w
        self.h = h
        self.strength = strength
        self.max_strength = strength
        self.color = color
        self.color_dark = color_dark
        self.destroyed = False
        # 简易物理
        self.vx = 0.0
        self.vy = 0.0
        self.angle = 0.0
        self.angular_vel = 0.0
        self.settled = True     # 是否静止

    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.w, self.h)

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    def hit(self, damage, impact_vx=0, impact_vy=0):
        """被撞击，返回是否被摧毁"""
        self.strength -= damage
        # 被撞飞
        self.vx += impact_vx * 0.3
        self.vy += impact_vy * 0.3 - 2
        self.angular_vel += impact_vx * 0.05
        self.settled = False
        if self.strength <= 0:
            self.destroyed = True
            return True
        return False

    def update(self):
        """简易物理：被撞飞后受重力下落"""
        if self.settled or self.destroyed:
            return
        self.vy += S.GRAVITY
        self.x += self.vx
        self.y += self.vy
        self.angle += self.angular_vel
        self.vx *= 0.98
        self.angular_vel *= 0.96
        # 落地
        if self.y + self.h >= S.GROUND_Y:
            self.y = S.GROUND_Y - self.h
            self.vy *= -0.3
            self.vx *= 0.7
            self.angular_vel *= 0.5
            if abs(self.vy) < 1 and abs(self.vx) < 0.5:
                self.settled = True
                self.vy = 0
                self.vx = 0
                self.angular_vel = 0

    def _damage_ratio(self):
        return self.strength / self.max_strength

    def draw(self, screen):
        if self.destroyed:
            return
        self._draw_body(screen)

    def _draw_body(self, screen):
        """子类实现具体外观"""
        surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        surf.fill(self.color)
        pygame.draw.rect(surf, self.color_dark, surf.get_rect(), 3)
        rotated = pygame.transform.rotate(surf, self.angle)
        rect = rotated.get_rect(center=(int(self.cx), int(self.cy)))
        screen.blit(rotated, rect)


class WoodBox(Obstacle):
    """木箱：低血量"""
    SCORE = S.SCORE_WOOD

    def __init__(self, x, y, size=48):
        super().__init__(x, y, size, size, 3, S.WOOD, S.WOOD_DARK)

    def _draw_body(self, screen):
        surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        surf.fill(self.color)
        pygame.draw.rect(surf, self.color_dark, surf.get_rect(), 3)
        # 木纹
        pygame.draw.line(surf, self.color_dark, (0, self.h // 2), (self.w, self.h // 2), 2)
        pygame.draw.line(surf, self.color_dark, (self.w // 2, 0), (self.w // 2, self.h), 2)
        # 受损裂纹
        if self._damage_ratio() < 0.6:
            pygame.draw.line(surf, S.BLACK, (5, 5), (self.w - 8, self.h - 10), 2)
        rotated = pygame.transform.rotate(surf, self.angle)
        rect = rotated.get_rect(center=(int(self.cx), int(self.cy)))
        screen.blit(rotated, rect)


class StoneBlock(Obstacle):
    """石块：高血量"""
    SCORE = S.SCORE_STONE

    def __init__(self, x, y, size=48):
        super().__init__(x, y, size, size, 6, S.STONE, S.STONE_DARK)

    def _draw_body(self, screen):
        surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        surf.fill(self.color)
        pygame.draw.rect(surf, self.color_dark, surf.get_rect(), 3)
        # 石头质感点
        for px, py in [(10, 12), (30, 20), (18, 35), (38, 38)]:
            if px < self.w and py < self.h:
                pygame.draw.circle(surf, self.color_dark, (px, py), 3)
        if self._damage_ratio() < 0.5:
            pygame.draw.line(surf, S.BLACK, (8, 10), (self.w - 10, self.h - 8), 2)
        rotated = pygame.transform.rotate(surf, self.angle)
        rect = rotated.get_rect(center=(int(self.cx), int(self.cy)))
        screen.blit(rotated, rect)


class GlassBlock(Obstacle):
    """玻璃：极低血量，一撞就碎"""
    SCORE = S.SCORE_GLASS

    def __init__(self, x, y, size=48):
        super().__init__(x, y, size, size, 1, S.GLASS, S.GLASS_DARK)

    def _draw_body(self, screen):
        surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        surf.fill((*self.color, 180))
        pygame.draw.rect(surf, self.color_dark, surf.get_rect(), 3)
        # 高光
        pygame.draw.line(surf, S.WHITE, (8, 8), (18, 8), 2)
        pygame.draw.line(surf, S.WHITE, (8, 8), (8, 18), 2)
        rotated = pygame.transform.rotate(surf, self.angle)
        rect = rotated.get_rect(center=(int(self.cx), int(self.cy)))
        screen.blit(rotated, rect)


class Pig(Obstacle):
    """小猪：目标敌人，全部消灭即通关"""
    SCORE = S.SCORE_PIG

    def __init__(self, x, y, size=42):
        super().__init__(x, y, size, size, 2, S.PIG, S.PIG_DARK)

    def _draw_body(self, screen):
        cx, cy = int(self.cx), int(self.cy)
        r = self.w // 2
        # 优先用素材图
        sprite = A.load_image(A.PIG_SPRITE, size=(self.w, self.h))
        if sprite is not None:
            img = sprite
            if self.angle:
                img = pygame.transform.rotate(sprite, self.angle)
            # 受伤闪红
            if self._damage_ratio() < 0.6:
                img = img.copy()
                overlay = pygame.Surface(img.get_size(), pygame.SRCALPHA)
                overlay.fill((255, 80, 80, 70))
                img.blit(overlay, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
            rect = img.get_rect(center=(cx, cy))
            screen.blit(img, rect)
            return
        # 降级：代码绘制
        color = self.color
        if self._damage_ratio() < 0.6:
            color = (150, 190, 100)
        pygame.draw.circle(screen, color, (cx, cy), r)
        pygame.draw.circle(screen, self.color_dark, (cx, cy), r, 2)
        pygame.draw.circle(screen, color, (cx - r + 4, cy - r + 6), 5)
        pygame.draw.circle(screen, color, (cx + r - 4, cy - r + 6), 5)
        pygame.draw.circle(screen, S.WHITE, (cx - 7, cy - 5), 6)
        pygame.draw.circle(screen, S.WHITE, (cx + 7, cy - 5), 6)
        pygame.draw.circle(screen, S.BLACK, (cx - 6, cy - 5), 3)
        pygame.draw.circle(screen, S.BLACK, (cx + 8, cy - 5), 3)
        pygame.draw.ellipse(screen, self.color_dark, (cx - 9, cy + 3, 18, 12))
        pygame.draw.circle(screen, S.BLACK, (cx - 4, cy + 9), 2)
        pygame.draw.circle(screen, S.BLACK, (cx + 4, cy + 9), 2)


# 障碍物类型映射（用于关卡配置）
OBSTACLE_TYPES = {
    "wood": WoodBox,
    "stone": StoneBlock,
    "glass": GlassBlock,
    "pig": Pig,
}
