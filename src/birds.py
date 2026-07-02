"""
小鸟模块
=========
基类 Bird + 各种小鸟子类，体现继承与多态。
每种小鸟有独特的外观、飞行动画和特殊技能。

升级：朝向旋转、挤压拉伸动画、技能就绪光环、更精致的绘制。
"""
import pygame
import math
from . import settings as S
from . import assets_loader as A


class Bird:
    """小鸟基类"""
    NAME = "小鸟"
    COLOR = S.RED
    COLOR_DARK = S.RED_DARK
    RADIUS = 20
    DAMAGE = 1
    SKILL_HINT = ""
    HAS_SKILL = False
    SPRITE_KEY = "red"      # 对应 assets_loader.BIRD_SPRITES 的键

    def __init__(self):
        self.x = S.SLING_X
        self.y = S.SLING_Y
        self.vx = 0
        self.vy = 0
        self.launched = False
        self.stopped = False
        self.skill_used = False
        self.angle = 0             # 朝向角度
        self.spin = 0              # 停下后的翻滚
        self.trail = []            # 飞行拖尾
        self.squash = 1.0          # 挤压拉伸系数 (>1 拉伸, <1 压扁)
        self.blink_timer = 0       # 眨眼动画

    # ---------- 物理更新 ----------
    def update(self, dt=1.0):
        # 待机眨眼
        self.blink_timer += dt
        if not self.launched or self.stopped:
            return
        self.vy += S.GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

        # 朝向 = 速度方向
        speed = math.hypot(self.vx, self.vy)
        if speed > 0.5:
            self.angle = math.degrees(math.atan2(-self.vy, self.vx))
            # 速度越快越拉伸
            self.squash = min(1.4, 1.0 + speed * 0.012)

        # 拖尾
        self.trail.append((self.x, self.y, self.squash))
        if len(self.trail) > 14:
            self.trail.pop(0)

        # 撞地面
        if self.y + self.RADIUS >= S.GROUND_Y:
            self.y = S.GROUND_Y - self.RADIUS
            self.vy *= -S.BOUNCE
            self.vx *= S.FRICTION
            self.squash = 0.7          # 落地压扁
            if abs(self.vy) < 1.2 and abs(self.vx) < 0.6:
                self.stopped = True
        # 挤压恢复
        self.squash += (1.0 - self.squash) * 0.2 * dt
        # 飞出屏幕
        if self.x > S.WIDTH + 60 or self.x < -60:
            self.stopped = True

    def use_skill(self, game=None):
        """特殊技能（子类重写）。返回 True/列表 表示触发成功"""
        return None

    # ---------- 绘制 ----------
    def draw(self, screen):
        # 拖尾（渐隐圆点）
        n = len(self.trail)
        for i, item in enumerate(self.trail):
            tx, ty = item[0], item[1]
            ratio = i / max(1, n)
            size = max(1, int(self.RADIUS * 0.5 * ratio))
            if size > 1:
                surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
                a = int(120 * ratio)
                pygame.draw.circle(surf, (*self.COLOR, a), (size, size), size)
                screen.blit(surf, (int(tx - size), int(ty - size)))

        self._draw_body(screen)

    def _draw_body(self, screen):
        """画身体：优先用素材图，缺失时降级为代码绘制（都带挤压拉伸+旋转）"""
        x, y, r = int(self.x), int(self.y), self.RADIUS

        # 技能就绪光环（未使用技能且在飞行中）
        if self.HAS_SKILL and self.launched and not self.stopped and not self.skill_used:
            pulse = abs(math.sin(self.blink_timer * 0.2)) * 6
            glow = pygame.Surface((r * 3, r * 3), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 255, 200, 90),
                               (int(r * 1.5), int(r * 1.5)), int(r + 4 + pulse), 3)
            screen.blit(glow, (x - int(r * 1.5), y - int(r * 1.5)))

        sprite = A.load_image(A.BIRD_SPRITES.get(self.SPRITE_KEY, ""),
                              size=(r * 2, r * 2))
        if sprite is not None:
            self._draw_sprite(screen, sprite, x, y, r)
        else:
            self._draw_body_vector(screen, x, y, r)
            self._draw_face(screen, x, y, r)

    def _draw_sprite(self, screen, sprite, x, y, r):
        """用素材图绘制（挤压拉伸 + 旋转朝向）"""
        # 挤压拉伸
        sw = max(4, int(r * 2 * self.squash))
        sh = max(4, int(r * 2 / self.squash))
        img = pygame.transform.smoothscale(sprite, (sw, sh))
        # 飞行时随朝向轻微旋转
        if self.launched and not self.stopped:
            img = pygame.transform.rotate(img, self.angle * 0.25)
        rect = img.get_rect(center=(x, y))
        screen.blit(img, rect)

    def _draw_body_vector(self, screen, x, y, r):
        """降级方案：纯代码绘制身体（带挤压拉伸）"""
        rx = int(r * self.squash)
        ry = int(r / self.squash)
        body = pygame.Surface((rx * 2 + 4, ry * 2 + 4), pygame.SRCALPHA)
        cx, cy = rx + 2, ry + 2
        pygame.draw.ellipse(body, self.COLOR, (2, 2, rx * 2, ry * 2))
        pygame.draw.ellipse(body, self.COLOR_DARK, (2, 2, rx * 2, ry * 2), 3)
        belly = tuple(min(255, c + 55) for c in self.COLOR)
        pygame.draw.ellipse(body, belly, (cx - rx + 5, cy - 2, rx * 2 - 10, ry))
        if self.launched and not self.stopped:
            body = pygame.transform.rotate(body, self.angle * 0.3)
        rect = body.get_rect(center=(x, y))
        screen.blit(body, rect)

    def _draw_face(self, screen, x, y, r):
        """画脸（眼睛、眉毛、喙）"""
        # 眨眼
        blinking = (int(self.blink_timer) % 180) < 8
        if blinking and not self.launched:
            pygame.draw.line(screen, S.BLACK, (x + 2, y - 6), (x + 11, y - 6), 2)
            pygame.draw.line(screen, S.BLACK, (x - 8, y - 6), (x - 1, y - 6), 2)
        else:
            pygame.draw.circle(screen, S.WHITE, (x + 6, y - 6), 7)
            pygame.draw.circle(screen, S.WHITE, (x - 5, y - 6), 5)
            pygame.draw.circle(screen, S.BLACK, (x + 8, y - 6), 3)
            pygame.draw.circle(screen, S.BLACK, (x - 4, y - 6), 2)
        # 愤怒眉毛
        pygame.draw.line(screen, S.BLACK, (x + 2, y - 14), (x + 13, y - 9), 3)
        pygame.draw.line(screen, S.BLACK, (x - 9, y - 11), (x - 1, y - 14), 3)
        # 橙色喙
        pygame.draw.polygon(screen, (245, 150, 35), [
            (x + r - 4, y + 1), (x + r + 10, y - 2),
            (x + r + 10, y + 6), (x + r - 4, y + 8),
        ])
        pygame.draw.polygon(screen, (205, 115, 20), [
            (x + r - 4, y + 8), (x + r + 10, y + 6), (x + r + 3, y + 12),
        ])

    def draw_on_sling(self, screen):
        self.draw(screen)


class RedBird(Bird):
    """红鸟：均衡，无技能"""
    NAME = "红火"
    COLOR = S.RED
    COLOR_DARK = S.RED_DARK
    RADIUS = 20
    DAMAGE = 2
    SKILL_HINT = "无技能"
    HAS_SKILL = False
    SPRITE_KEY = "red"


class YellowBird(Bird):
    """黄鸟：点击后向前加速冲刺"""
    NAME = "闪电黄"
    COLOR = S.YELLOW
    COLOR_DARK = S.YELLOW_DARK
    RADIUS = 18
    DAMAGE = 3
    SKILL_HINT = "点击加速冲刺"
    HAS_SKILL = True
    SPRITE_KEY = "yellow"

    def use_skill(self, game=None):
        if not self.skill_used and self.launched and not self.stopped:
            self.skill_used = True
            speed = math.hypot(self.vx, self.vy)
            boost = 26
            if speed > 0:
                self.vx = self.vx / speed * boost
                self.vy = self.vy / speed * boost
            if game:
                game.effects.add_speed_lines(self.x, self.y, self.vx, self.vy)
                game.effects.add_text(self.x, self.y - 30, "DASH!", (255, 230, 60), size=30)
                game.effects.shake(6)
                game.effects.flash((255, 255, 180), 60)
                game.sound.play("dash")
            return True
        return False

    def _draw_face(self, screen, x, y, r):
        super()._draw_face(screen, x, y, r)
        # 头顶尖毛
        pygame.draw.polygon(screen, self.COLOR_DARK, [
            (x - 9, y - r + 2), (x - 3, y - r - 12), (x + 3, y - r + 2)
        ])


class BlueBird(Bird):
    """蓝鸟：点击后分裂成三只"""
    NAME = "分裂蓝"
    COLOR = S.BLUE
    COLOR_DARK = S.BLUE_DARK
    RADIUS = 15
    DAMAGE = 1
    SKILL_HINT = "点击分裂成三只"
    HAS_SKILL = True
    SPRITE_KEY = "blue"

    def use_skill(self, game=None):
        if not self.skill_used and self.launched and not self.stopped:
            self.skill_used = True
            clones = []
            for angle_offset in (-0.4, 0.4):
                clone = BlueBird()
                clone.x = self.x
                clone.y = self.y
                clone.launched = True
                clone.skill_used = True
                speed = math.hypot(self.vx, self.vy)
                cur_angle = math.atan2(self.vy, self.vx)
                new_angle = cur_angle + angle_offset
                clone.vx = math.cos(new_angle) * speed
                clone.vy = math.sin(new_angle) * speed
                clones.append(clone)
            if game:
                game.effects.add_shockwave(self.x, self.y, (150, 210, 255), max_radius=70, speed=6, width=4)
                game.effects.add_text(self.x, self.y - 30, "SPLIT!", (120, 200, 255), size=30)
                game.effects.flash((180, 220, 255), 50)
                game.sound.play("split")
            return clones
        return None


class BlackBird(Bird):
    """黑鸟：点击后引爆，大范围伤害"""
    NAME = "炸弹黑"
    COLOR = S.BLACK_BIRD
    COLOR_DARK = S.BLACK_BIRD_DARK
    RADIUS = 22
    DAMAGE = 3
    SKILL_HINT = "点击引爆"
    HAS_SKILL = True
    SPRITE_KEY = "black"

    def __init__(self):
        super().__init__()
        self.exploding = False
        self.explode_x = 0
        self.explode_y = 0
        self.fuse = 0

    def use_skill(self, game=None):
        if not self.skill_used and self.launched and not self.stopped:
            self.skill_used = True
            self.exploding = True
            self.explode_x = self.x
            self.explode_y = self.y
            self.stopped = True
            return True
        return False

    def _draw_face(self, screen, x, y, r):
        # 红眼睛
        pygame.draw.circle(screen, S.WHITE, (x + 5, y - 6), 6)
        pygame.draw.circle(screen, S.WHITE, (x - 5, y - 6), 5)
        pygame.draw.circle(screen, (220, 60, 50), (x + 6, y - 6), 3)
        pygame.draw.circle(screen, (220, 60, 50), (x - 4, y - 6), 2)
        pygame.draw.line(screen, (255, 200, 200), (x + 2, y - 14), (x + 12, y - 10), 2)
        # 引线火花
        pygame.draw.line(screen, (150, 120, 90), (x, y - r), (x + 4, y - r - 9), 2)
        spark = abs(math.sin(self.blink_timer * 0.4))
        pygame.draw.circle(screen, (255, int(160 + spark * 60), 40), (x + 4, y - r - 9), 3 + int(spark * 2))


BIRD_TYPES = {
    "red": RedBird,
    "yellow": YellowBird,
    "blue": BlueBird,
    "black": BlackBird,
}
