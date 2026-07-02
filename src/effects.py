"""
游戏手感系统 (Game Feel / Juice)
=================================
现代游戏的"打击感"核心：
  - 屏幕震动 (screen shake)
  - 命中定格 (hit-stop / freeze frame)
  - 慢动作 (slow-motion)
  - 浮动得分文字 (floating score text)
  - 冲击波环 (shockwave ring)
  - 屏幕闪光 (flash)
"""
import pygame
import math
import random
from . import settings as S


class FloatingText:
    """浮动上升并淡出的文字（如 +5000、COMBO x3）"""
    def __init__(self, x, y, text, color, size=28, vy=-1.5, life=50):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.size = size
        self.vy = vy
        self.life = life
        self.max_life = life

    def update(self):
        self.y += self.vy
        self.vy *= 0.96
        self.life -= 1
        return self.life > 0

    def draw(self, screen, font_cache):
        ratio = self.life / self.max_life
        # 弹出缩放效果
        pop = 1.0
        if ratio > 0.8:
            pop = 1.0 + (ratio - 0.8) * 2.5
        size = max(8, int(self.size * pop))
        font = font_cache(size)
        alpha = int(255 * min(1, ratio * 2))
        surf = font.render(self.text, True, self.color)
        surf.set_alpha(alpha)
        # 描边
        outline = font.render(self.text, True, S.DARK)
        outline.set_alpha(alpha)
        ox = self.x - surf.get_width() // 2
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            screen.blit(outline, (ox + dx, self.y + dy))
        screen.blit(surf, (ox, self.y))


class Shockwave:
    """冲击波扩散环（爆炸/重击）"""
    def __init__(self, x, y, color=(255, 220, 120), max_radius=140, speed=8, width=6):
        self.x = x
        self.y = y
        self.radius = 8
        self.max_radius = max_radius
        self.speed = speed
        self.color = color
        self.width = width

    def update(self):
        self.radius += self.speed
        self.speed *= 0.94
        return self.radius < self.max_radius

    def draw(self, screen):
        ratio = 1 - self.radius / self.max_radius
        w = max(1, int(self.width * ratio))
        alpha = int(200 * ratio)
        # 用带 alpha 的 surface 画环
        size = int(self.radius * 2 + w * 2)
        if size <= 0:
            return
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(surf, (*self.color, alpha), (size // 2, size // 2),
                           int(self.radius), w)
        screen.blit(surf, (self.x - size // 2, self.y - size // 2))


class SpeedLines:
    """速度线（黄鸟冲刺时的动感线条）"""
    def __init__(self, x, y, vx, vy, life=25):
        self.lines = []
        self.life = life
        self.max_life = life
        speed = math.hypot(vx, vy)
        angle = math.atan2(vy, vx)
        for _ in range(8):
            offset = random.uniform(-30, 30)
            length = random.uniform(25, 55)
            perp = angle + math.pi / 2
            sx = x + math.cos(perp) * offset
            sy = y + math.sin(perp) * offset
            self.lines.append((sx, sy, angle, length))
        self.vx = vx
        self.vy = vy

    def update(self):
        self.life -= 1
        return self.life > 0

    def draw(self, screen):
        ratio = self.life / self.max_life
        alpha = int(180 * ratio)
        for sx, sy, angle, length in self.lines:
            ex = sx - math.cos(angle) * length
            ey = sy - math.sin(angle) * length
            surf = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
            pygame.draw.line(surf, (255, 255, 255, alpha),
                             (sx, sy), (ex, ey), 2)
            screen.blit(surf, (0, 0))


class EffectsManager:
    """统一管理所有手感特效 + 屏幕震动/定格/慢动作"""
    def __init__(self):
        self.floating_texts = []
        self.shockwaves = []
        self.speed_lines = []
        self.shake_amount = 0.0
        self.shake_decay = 0.85
        self.hit_stop_frames = 0        # 命中定格剩余帧
        self.slow_mo_frames = 0         # 慢动作剩余帧
        self.slow_mo_factor = 1.0
        self.flash_alpha = 0            # 屏幕闪光
        self.flash_color = (255, 255, 255)
        self._font_cache = {}

    # ---------- 触发接口 ----------
    def add_score_text(self, x, y, amount, color=(255, 220, 60)):
        self.floating_texts.append(FloatingText(x, y, f"+{amount}", color))

    def add_text(self, x, y, text, color, size=32, life=50):
        self.floating_texts.append(FloatingText(x, y, text, color, size=size, life=life))

    def add_shockwave(self, x, y, color=(255, 220, 120), max_radius=140, speed=8, width=6):
        self.shockwaves.append(Shockwave(x, y, color, max_radius, speed, width))

    def add_speed_lines(self, x, y, vx, vy):
        self.speed_lines.append(SpeedLines(x, y, vx, vy))

    def shake(self, amount):
        """触发屏幕震动，取较大值"""
        self.shake_amount = max(self.shake_amount, amount)

    def hit_stop(self, frames):
        """命中定格：短暂冻结画面增强打击感"""
        self.hit_stop_frames = max(self.hit_stop_frames, frames)

    def slow_motion(self, frames, factor=0.3):
        """慢动作"""
        self.slow_mo_frames = max(self.slow_mo_frames, frames)
        self.slow_mo_factor = factor

    def flash(self, color=(255, 255, 255), alpha=120):
        self.flash_color = color
        self.flash_alpha = alpha

    # ---------- 状态查询 ----------
    def is_frozen(self):
        """是否处于命中定格（此时游戏逻辑暂停）"""
        return self.hit_stop_frames > 0

    def time_scale(self):
        """当前时间缩放（慢动作用）"""
        if self.slow_mo_frames > 0:
            return self.slow_mo_factor
        return 1.0

    def get_shake_offset(self):
        """返回本帧的画面偏移量"""
        if self.shake_amount < 0.5:
            return (0, 0)
        return (random.uniform(-self.shake_amount, self.shake_amount),
                random.uniform(-self.shake_amount, self.shake_amount))

    # ---------- 更新 ----------
    def update(self):
        # 定格优先：冻结时只倒计时，不更新其它
        if self.hit_stop_frames > 0:
            self.hit_stop_frames -= 1
            return
        if self.slow_mo_frames > 0:
            self.slow_mo_frames -= 1
        self.shake_amount *= self.shake_decay
        if self.flash_alpha > 0:
            self.flash_alpha = max(0, self.flash_alpha - 15)
        self.floating_texts = [t for t in self.floating_texts if t.update()]
        self.shockwaves = [s for s in self.shockwaves if s.update()]
        self.speed_lines = [s for s in self.speed_lines if s.update()]

    # ---------- 绘制 ----------
    def _get_font(self, size):
        if size not in self._font_cache:
            self._font_cache[size] = pygame.font.SysFont("Arial", size, bold=True)
        return self._font_cache[size]

    def draw_world(self, screen):
        """绘制世界层特效（冲击波、速度线，在实体之上）"""
        for s in self.shockwaves:
            s.draw(screen)
        for s in self.speed_lines:
            s.draw(screen)

    def draw_ui(self, screen):
        """绘制UI层特效（浮动文字、闪光，最上层）"""
        for t in self.floating_texts:
            t.draw(screen, self._get_font)
        if self.flash_alpha > 0:
            flash = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
            flash.fill((*self.flash_color, self.flash_alpha))
            screen.blit(flash, (0, 0))

    def clear(self):
        self.floating_texts.clear()
        self.shockwaves.clear()
        self.speed_lines.clear()
        self.shake_amount = 0
        self.hit_stop_frames = 0
        self.slow_mo_frames = 0
        self.flash_alpha = 0
