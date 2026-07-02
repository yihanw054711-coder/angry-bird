"""
UI 模块
========
按钮、文字、面板、星级评分等界面元素
"""
import pygame
from . import settings as S


class Button:
    """可点击按钮"""
    def __init__(self, x, y, w, h, text, color=(240, 180, 50), text_color=S.WHITE):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.color = color
        self.text_color = text_color
        self.hovered = False

    def draw(self, screen, font):
        # 悬停变亮
        c = tuple(min(255, x + 25) for x in self.color) if self.hovered else self.color
        shadow = pygame.Rect(self.rect.x, self.rect.y + 4, self.rect.w, self.rect.h)
        pygame.draw.rect(screen, (0, 0, 0, 80), shadow, border_radius=12)
        pygame.draw.rect(screen, c, self.rect, border_radius=12)
        pygame.draw.rect(screen, S.WHITE, self.rect, 3, border_radius=12)
        label = font.render(self.text, True, self.text_color)
        screen.blit(label, (self.rect.centerx - label.get_width() // 2,
                            self.rect.centery - label.get_height() // 2))

    def update_hover(self, pos):
        self.hovered = self.rect.collidepoint(pos)

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)


def draw_text(screen, text, font, color, x, y, center=False, shadow=True):
    """绘制文字（带阴影）"""
    if shadow:
        sh = font.render(text, True, S.DARK)
        if center:
            screen.blit(sh, (x - sh.get_width() // 2 + 2, y + 2))
        else:
            screen.blit(sh, (x + 2, y + 2))
    label = font.render(text, True, color)
    if center:
        screen.blit(label, (x - label.get_width() // 2, y))
    else:
        screen.blit(label, (x, y))
    return label.get_width()


def draw_stars(screen, cx, cy, earned, total=3, size=30):
    """画星级评分"""
    spacing = size * 2.2
    start_x = cx - (total - 1) * spacing / 2
    for i in range(total):
        x = start_x + i * spacing
        filled = i < earned
        _draw_star(screen, x, cy, size, filled)


def _draw_star(screen, cx, cy, size, filled):
    """画一颗五角星"""
    import math
    points = []
    for i in range(10):
        angle = math.pi / 2 + i * math.pi / 5
        r = size if i % 2 == 0 else size * 0.45
        px = cx + r * math.cos(angle)
        py = cy - r * math.sin(angle)
        points.append((px, py))
    if filled:
        pygame.draw.polygon(screen, S.GOLD, points)
        pygame.draw.polygon(screen, (200, 150, 20), points, 3)
    else:
        pygame.draw.polygon(screen, (180, 180, 180), points)
        pygame.draw.polygon(screen, (120, 120, 120), points, 2)


def draw_panel(screen, x, y, w, h, alpha=220):
    """半透明面板"""
    panel = pygame.Surface((w, h), pygame.SRCALPHA)
    panel.fill((250, 245, 230, alpha))
    screen.blit(panel, (x, y))
    pygame.draw.rect(screen, (150, 110, 60), (x, y, w, h), 4, border_radius=16)


def draw_bird_icon(screen, x, y, color, color_dark, r=14):
    """画一个小鸟图标（用于队列显示）"""
    pygame.draw.circle(screen, color, (int(x), int(y)), r)
    pygame.draw.circle(screen, color_dark, (int(x), int(y)), r, 2)
    pygame.draw.circle(screen, S.WHITE, (int(x + 4), int(y - 4)), 4)
    pygame.draw.circle(screen, S.BLACK, (int(x + 5), int(y - 4)), 2)
