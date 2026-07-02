"""
游戏核心逻辑
=============
管理游戏状态、关卡流程、输入处理、碰撞、渲染
集成：手感特效、连击系统、技能视觉反馈、BGM、屏幕震动、慢动作
"""
import pygame
import math
import sys

from . import settings as S
from . import birds as B
from . import obstacles as O
from . import levels as L
from .scenery import Background, draw_slingshot, draw_slingshot_front
from .particles import ParticleSystem
from .sounds import SoundManager
from .effects import EffectsManager
from . import ui


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((S.WIDTH, S.HEIGHT))
        pygame.display.set_caption(S.TITLE)
        self.clock = pygame.time.Clock()

        # 字体
        self.font_s = pygame.font.SysFont("Arial", 22, bold=True)
        self.font_m = pygame.font.SysFont("Arial", 32, bold=True)
        self.font_l = pygame.font.SysFont("Arial", 56, bold=True)
        self.font_xl = pygame.font.SysFont("Arial", 80, bold=True)

        # 系统
        self.bg = Background()
        self.particles = ParticleSystem()
        self.sound = SoundManager()
        self.effects = EffectsManager()

        # 用于震动的世界渲染层
        self.world = pygame.Surface((S.WIDTH, S.HEIGHT))

        # 状态
        self.state = S.STATE_MENU
        self.level_index = 0
        self.score = 0
        self.total_score = 0

        # 运行时对象
        self.birds_queue = []
        self.active_birds = []
        self.current_bird = None
        self.obstacles = []
        self.dragging = False
        self.shots_used = 0

        # 连击系统
        self.combo = 0
        self.combo_timer = 0          # 连击窗口计时
        self.combo_window = 90        # 1.5秒内连续命中算连击

        self._init_buttons()

    def _init_buttons(self):
        cx = S.WIDTH // 2
        self.btn_start = ui.Button(cx - 110, 400, 220, 65, "START", (90, 200, 90))
        self.btn_next = ui.Button(cx - 110, 430, 220, 60, "NEXT LEVEL", (90, 200, 90))
        self.btn_retry = ui.Button(cx - 110, 430, 220, 60, "RETRY", (240, 160, 50))
        self.btn_menu = ui.Button(cx - 110, 500, 220, 55, "MENU", (120, 160, 220))

    # ============================================================
    # 关卡加载
    # ============================================================
    def load_level(self, index):
        data = L.get_level(index)
        if data is None:
            self.state = S.STATE_WIN_ALL
            self.sound.stop_bgm()
            return
        self.level_index = index
        self.score = 0
        self.shots_used = 0
        self.dragging = False
        self.combo = 0
        self.combo_timer = 0
        self.particles.clear()
        self.effects.clear()

        self.birds_queue = [B.BIRD_TYPES[name]() for name in data["birds"]]
        self.active_birds = []
        self._load_next_bird()

        self.obstacles = []
        for typ, x, y, size in data["layout"]:
            self.obstacles.append(O.OBSTACLE_TYPES[typ](x, y, size))

        self.state = S.STATE_PLAYING
        self.sound.play_bgm("game")

    def _load_next_bird(self):
        if self.birds_queue:
            self.current_bird = self.birds_queue.pop(0)
            self.current_bird.x = S.SLING_X
            self.current_bird.y = S.SLING_Y
            self.active_birds = [self.current_bird]
        else:
            self.current_bird = None

    # ============================================================
    # 事件处理
    # ============================================================
    def handle_events(self):
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == S.STATE_PLAYING:
                        self.state = S.STATE_MENU
                        self.sound.play_bgm("menu")
                if event.key == pygame.K_r and self.state == S.STATE_PLAYING:
                    self.load_level(self.level_index)

            if self.state == S.STATE_MENU:
                self._handle_menu(event, mouse_pos)
            elif self.state == S.STATE_PLAYING:
                self._handle_playing(event, mouse_pos)
            elif self.state in (S.STATE_LEVEL_CLEAR, S.STATE_GAME_OVER, S.STATE_WIN_ALL):
                self._handle_result(event, mouse_pos)

    def _handle_menu(self, event, pos):
        self.btn_start.update_hover(pos)
        if event.type == pygame.MOUSEBUTTONDOWN and self.btn_start.is_clicked(pos):
            self.sound.play("click")
            self.total_score = 0
            self.load_level(0)

    def _handle_playing(self, event, pos):
        if event.type == pygame.MOUSEBUTTONDOWN:
            flying = [b for b in self.active_birds if b.launched and not b.stopped]
            if flying:
                self._trigger_skills()
            elif self.current_bird and not self.current_bird.launched:
                dist = math.hypot(pos[0] - self.current_bird.x, pos[1] - self.current_bird.y)
                if dist < 60:
                    self.dragging = True

        if event.type == pygame.MOUSEBUTTONUP and self.dragging:
            self.dragging = False
            self._launch()

    def _handle_result(self, event, pos):
        if self.state == S.STATE_LEVEL_CLEAR:
            self.btn_next.update_hover(pos)
            self.btn_menu.update_hover(pos)
            if event.type == pygame.MOUSEBUTTONDOWN:
                if self.btn_next.is_clicked(pos):
                    self.sound.play("click")
                    self.total_score += self.score
                    self.load_level(self.level_index + 1)
                elif self.btn_menu.is_clicked(pos):
                    self.sound.play("click")
                    self.state = S.STATE_MENU
                    self.sound.play_bgm("menu")
        elif self.state == S.STATE_GAME_OVER:
            self.btn_retry.update_hover(pos)
            self.btn_menu.update_hover(pos)
            if event.type == pygame.MOUSEBUTTONDOWN:
                if self.btn_retry.is_clicked(pos):
                    self.sound.play("click")
                    self.load_level(self.level_index)
                elif self.btn_menu.is_clicked(pos):
                    self.sound.play("click")
                    self.state = S.STATE_MENU
                    self.sound.play_bgm("menu")
        elif self.state == S.STATE_WIN_ALL:
            self.btn_menu.update_hover(pos)
            if event.type == pygame.MOUSEBUTTONDOWN and self.btn_menu.is_clicked(pos):
                self.sound.play("click")
                self.state = S.STATE_MENU
                self.sound.play_bgm("menu")

    def _trigger_skills(self):
        """触发所有飞行中鸟的技能（传入 self 让技能能产生特效）"""
        new_birds = []
        for bird in self.active_birds:
            if bird.launched and not bird.stopped and not bird.skill_used:
                result = bird.use_skill(self)
                if result:
                    if isinstance(result, list):
                        new_birds.extend(result)
                    if isinstance(bird, B.BlackBird) and bird.exploding:
                        self._black_bird_explode(bird)
        self.active_birds.extend(new_birds)

    def _black_bird_explode(self, bird):
        """黑鸟爆炸：范围伤害 + 强烈手感特效"""
        ex, ey = bird.explode_x, bird.explode_y
        # 视觉爆炸
        self.particles.explode(ex, ey, (255, 150, 40), count=50, spread=11)
        self.particles.explode(ex, ey, (255, 230, 90), count=30, spread=7)
        self.effects.add_shockwave(ex, ey, (255, 200, 100), max_radius=160, speed=11, width=8)
        self.effects.add_shockwave(ex, ey, (255, 255, 200), max_radius=110, speed=9, width=5)
        self.effects.add_text(ex, ey - 40, "BOOM!", (255, 120, 40), size=42)
        self.effects.shake(18)
        self.effects.flash((255, 200, 100), 130)
        self.effects.hit_stop(6)
        self.sound.play("explode")

        radius = 130
        for obs in self.obstacles:
            if obs.destroyed:
                continue
            dist = math.hypot(obs.cx - ex, obs.cy - ey)
            if dist < radius:
                dmg = 6
                impact = (radius - dist) / radius * 18
                dx = (obs.cx - ex) / (dist + 1)
                dy = (obs.cy - ey) / (dist + 1)
                destroyed = obs.hit(dmg, dx * impact, dy * impact)
                if destroyed:
                    self._on_destroy(obs)

    def _launch(self):
        mx, my = pygame.mouse.get_pos()
        dx = S.SLING_X - self.current_bird.x
        dy = S.SLING_Y - self.current_bird.y
        self.current_bird.vx = dx * S.LAUNCH_POWER * 5
        self.current_bird.vy = dy * S.LAUNCH_POWER * 5
        self.current_bird.launched = True
        self.shots_used += 1
        self.sound.play("launch")
        # 新一发重置连击
        self.combo = 0

    # ============================================================
    # 更新逻辑
    # ============================================================
    def update(self):
        self.bg.update()
        self.effects.update()

        # 命中定格：冻结世界，只更新特效倒计时
        if self.effects.is_frozen():
            return

        self.particles.update()

        if self.state != S.STATE_PLAYING:
            return

        # 连击窗口衰减
        if self.combo_timer > 0:
            self.combo_timer -= 1
            if self.combo_timer == 0:
                self.combo = 0

        # 时间缩放（慢动作）
        dt = self.effects.time_scale()

        if self.dragging and self.current_bird:
            mx, my = pygame.mouse.get_pos()
            dx, dy = mx - S.SLING_X, my - S.SLING_Y
            dist = math.hypot(dx, dy)
            if dist > S.MAX_DRAG:
                dx = dx / dist * S.MAX_DRAG
                dy = dy / dist * S.MAX_DRAG
            self.current_bird.x = S.SLING_X + dx
            self.current_bird.y = S.SLING_Y + dy

        for bird in self.active_birds:
            if bird.launched:
                bird.update(dt)
                self._check_bird_collision(bird)
            else:
                bird.update(dt)   # 待机动画（眨眼）

        for obs in self.obstacles:
            obs.update()

        self._check_round_state()

    def _check_bird_collision(self, bird):
        if not bird.launched or bird.stopped:
            return
        for obs in self.obstacles:
            if obs.destroyed:
                continue
            closest_x = max(obs.x, min(bird.x, obs.x + obs.w))
            closest_y = max(obs.y, min(bird.y, obs.y + obs.h))
            dist = math.hypot(bird.x - closest_x, bird.y - closest_y)
            if dist < bird.RADIUS:
                speed = math.hypot(bird.vx, bird.vy)
                # 撞击音效
                if isinstance(obs, O.WoodBox):
                    self.sound.play("hit_wood")
                elif isinstance(obs, O.StoneBlock):
                    self.sound.play("hit_stone")
                elif isinstance(obs, O.GlassBlock):
                    self.sound.play("hit_glass")

                destroyed = obs.hit(bird.DAMAGE, bird.vx, bird.vy)
                self.particles.dust(bird.x, bird.y, count=6)
                # 撞击手感：速度越快震动越强
                if speed > 6:
                    self.effects.shake(min(8, speed * 0.4))
                if destroyed:
                    self._on_destroy(obs)
                bird.vx *= -0.25
                bird.vy *= 0.4

    def _on_destroy(self, obs):
        """障碍物被摧毁：连击 + 得分 + 特效"""
        # 连击递增
        self.combo += 1
        self.combo_timer = self.combo_window
        multiplier = min(self.combo, 8)
        gained = obs.SCORE * multiplier
        self.score += gained

        color = S.PIG if isinstance(obs, O.Pig) else obs.color
        self.particles.explode(obs.cx, obs.cy, color, count=20, spread=6)
        self.effects.add_shockwave(obs.cx, obs.cy, color, max_radius=50, speed=6, width=3)

        # 浮动得分
        self.effects.add_score_text(obs.cx, obs.cy - 10, gained)

        if isinstance(obs, O.Pig):
            self.sound.play("pig_pop")
            self.particles.star_burst(obs.cx, obs.cy, count=16)
            self.effects.shake(7)
            self.effects.hit_stop(3)         # 击杀猪有轻微定格
            # 连击音效升调
            ci = min(self.combo, 8)
            self.sound.play(f"combo{ci}")
            # 连击提示
            if self.combo >= 2:
                self.effects.add_text(obs.cx, obs.cy - 45, f"COMBO x{self.combo}!",
                                      (255, 180, 40), size=30 + min(self.combo * 2, 16))

    def _check_round_state(self):
        pigs = [o for o in self.obstacles if isinstance(o, O.Pig) and not o.destroyed]
        if not pigs:
            if self.state == S.STATE_PLAYING:
                self._level_cleared()
            return

        all_stopped = all((b.stopped or not b.launched) for b in self.active_birds)
        any_launched = any(b.launched for b in self.active_birds)
        if all_stopped and any_launched:
            if self.birds_queue:
                self._load_next_bird()
            else:
                self.state = S.STATE_GAME_OVER
                self.sound.stop_bgm()
                self.sound.play("lose")

    def _level_cleared(self):
        self.state = S.STATE_LEVEL_CLEAR
        self.score += len(self.birds_queue) * S.SCORE_BIRD_LEFT
        self.sound.stop_bgm()
        self.sound.play("win")
        self.effects.flash((255, 255, 200), 100)
        for i in range(3):
            self.particles.star_burst(S.WIDTH // 2 + (i - 1) * 100, 250, count=25)

    def _stars_earned(self):
        remaining = len(self.birds_queue)
        if remaining >= 2:
            return 3
        elif remaining == 1:
            return 2
        return 1

    # ============================================================
    # 渲染
    # ============================================================
    def draw(self):
        if self.state == S.STATE_MENU:
            self.bg.draw(self.screen)
            self._draw_menu()
            self.effects.draw_ui(self.screen)
            pygame.display.flip()
            return

        # 世界层画到独立 surface（用于屏幕震动偏移）
        self.bg.draw(self.world)
        self._draw_game_world(self.world)

        # 应用屏幕震动
        ox, oy = self.effects.get_shake_offset()
        self.screen.fill((0, 0, 0))
        self.screen.blit(self.world, (ox, oy))

        # UI 层（不受震动影响）
        self._draw_hud(self.screen)
        self.effects.draw_ui(self.screen)

        if self.state == S.STATE_LEVEL_CLEAR:
            self._draw_level_clear()
        elif self.state == S.STATE_GAME_OVER:
            self._draw_game_over()
        elif self.state == S.STATE_WIN_ALL:
            self._draw_win_all()

        pygame.display.flip()

    def _draw_game_world(self, surf):
        show_bird = self.current_bird and not self.current_bird.launched
        draw_slingshot(surf, self.current_bird if show_bird else None, self.dragging)

        if self.dragging and self.current_bird:
            self._draw_trajectory(surf)

        for obs in self.obstacles:
            obs.draw(surf)

        for bird in self.active_birds:
            bird.draw(surf)

        draw_slingshot_front(surf, self.current_bird if show_bird else None, self.dragging)

        # 世界层特效（冲击波、速度线）
        self.effects.draw_world(surf)
        self.particles.draw(surf)

    def _draw_trajectory(self, surf):
        mx, my = pygame.mouse.get_pos()
        dx = S.SLING_X - self.current_bird.x
        dy = S.SLING_Y - self.current_bird.y
        vx = dx * S.LAUNCH_POWER * 5
        vy = dy * S.LAUNCH_POWER * 5
        x, y = self.current_bird.x, self.current_bird.y
        power = math.hypot(dx, dy) / S.MAX_DRAG   # 0~1
        for i in range(40):
            x += vx
            y += vy
            vy += S.GRAVITY
            if y > S.GROUND_Y:
                break
            if i % 2 == 0:
                r = max(2, 6 - i // 8)
                # 力度越大越红
                col = (255, int(220 - power * 120), int(120 - power * 100))
                pygame.draw.circle(surf, col, (int(x), int(y)), r)

    def _draw_hud(self, surf):
        ui.draw_text(surf, f"Score: {self.score}", self.font_m, S.WHITE, 25, 20)
        data = L.get_level(self.level_index)
        if data:
            ui.draw_text(surf, data["name"], self.font_s, S.WHITE, 25, 60)
        pigs = sum(1 for o in self.obstacles if isinstance(o, O.Pig) and not o.destroyed)
        ui.draw_text(surf, f"Pigs: {pigs}", self.font_m, S.WHITE, S.WIDTH - 160, 20)

        # 连击显示
        if self.combo >= 2 and self.combo_timer > 0:
            scale = 1 + min(self.combo, 8) * 0.08
            csize = int(28 * scale)
            cfont = pygame.font.SysFont("Arial", csize, bold=True)
            ratio = self.combo_timer / self.combo_window
            ui.draw_text(surf, f"COMBO x{self.combo}", cfont, (255, 180, 40),
                         S.WIDTH - 200, 65)
            # 连击计时条
            pygame.draw.rect(surf, (80, 80, 80), (S.WIDTH - 200, 100, 160, 8))
            pygame.draw.rect(surf, (255, 180, 40), (S.WIDTH - 200, 100, int(160 * ratio), 8))

        # 小鸟队列
        y = S.GROUND_Y + 45
        for i, bird in enumerate(self.birds_queue):
            ui.draw_bird_icon(surf, 40 + i * 38, y, bird.COLOR, bird.COLOR_DARK)

        # 技能提示
        flying = [b for b in self.active_birds if b.launched and not b.stopped and not b.skill_used and b.HAS_SKILL]
        if flying:
            pulse = abs(math.sin(pygame.time.get_ticks() * 0.006))
            col = (255, int(200 + pulse * 55), 40)
            ui.draw_text(surf, f"CLICK: {flying[0].SKILL_HINT}!",
                         self.font_m, col, S.WIDTH // 2 - 130, 20)

        ui.draw_text(surf, "Drag & release to shoot  |  Click in-air = skill  |  R: restart  |  ESC: menu",
                     self.font_s, (240, 240, 240), 25, S.HEIGHT - 30)

    # ---------- 菜单 ----------
    def _draw_menu(self):
        # 标题带阴影跳动
        bounce = math.sin(pygame.time.get_ticks() * 0.002) * 8
        ui.draw_text(self.screen, "ANGRY BIRD", self.font_xl, S.RED,
                     S.WIDTH // 2, 120 + bounce, center=True)
        ui.draw_text(self.screen, "愤怒的小鸟", self.font_m, S.DARK, S.WIDTH // 2, 220, center=True)

        for cls, x in [(B.RedBird, -165), (B.YellowBird, -55),
                       (B.BlueBird, 55), (B.BlackBird, 165)]:
            bird = cls()
            bird.x = S.WIDTH // 2 + x
            bird.y = 320 + math.sin(pygame.time.get_ticks() * 0.003 + x) * 6
            bird.blink_timer = pygame.time.get_ticks() * 0.05 + x
            bird.draw(self.screen)

        self.btn_start.draw(self.screen, self.font_m)
        ui.draw_text(self.screen, "Yellow=Dash  Blue=Split  Black=Bomb  (click while flying!)",
                     self.font_s, S.DARK, S.WIDTH // 2, 490, center=True)

    # ---------- 结算 ----------
    def _draw_level_clear(self):
        self._dim()
        px, py, pw, ph = S.WIDTH // 2 - 220, 120, 440, 400
        ui.draw_panel(self.screen, px, py, pw, ph)
        ui.draw_text(self.screen, "LEVEL CLEAR!", self.font_l, (90, 180, 70),
                     S.WIDTH // 2, py + 30, center=True)
        ui.draw_stars(self.screen, S.WIDTH // 2, py + 130, self._stars_earned())
        ui.draw_text(self.screen, f"Score: {self.score}", self.font_m, S.DARK,
                     S.WIDTH // 2, py + 180, center=True)
        ui.draw_text(self.screen, f"Total: {self.total_score + self.score}", self.font_s, S.GRAY,
                     S.WIDTH // 2, py + 225, center=True)
        self.btn_next.draw(self.screen, self.font_m)
        self.btn_menu.draw(self.screen, self.font_s)

    def _draw_game_over(self):
        self._dim()
        px, py, pw, ph = S.WIDTH // 2 - 220, 150, 440, 340
        ui.draw_panel(self.screen, px, py, pw, ph)
        ui.draw_text(self.screen, "GAME OVER", self.font_l, S.RED,
                     S.WIDTH // 2, py + 40, center=True)
        ui.draw_text(self.screen, "Out of birds!", self.font_m, S.DARK,
                     S.WIDTH // 2, py + 120, center=True)
        ui.draw_text(self.screen, f"Score: {self.score}", self.font_m, S.DARK,
                     S.WIDTH // 2, py + 165, center=True)
        self.btn_retry.draw(self.screen, self.font_m)
        self.btn_menu.draw(self.screen, self.font_s)

    def _draw_win_all(self):
        self._dim()
        px, py, pw, ph = S.WIDTH // 2 - 240, 120, 480, 400
        ui.draw_panel(self.screen, px, py, pw, ph)
        ui.draw_text(self.screen, "YOU WIN!", self.font_xl, S.GOLD,
                     S.WIDTH // 2, py + 30, center=True)
        ui.draw_text(self.screen, "All levels cleared!", self.font_m, S.DARK,
                     S.WIDTH // 2, py + 140, center=True)
        ui.draw_text(self.screen, f"Final Score: {self.total_score}", self.font_m, (90, 180, 70),
                     S.WIDTH // 2, py + 200, center=True)
        ui.draw_stars(self.screen, S.WIDTH // 2, py + 280, 3, size=36)
        self.btn_menu.draw(self.screen, self.font_s)

    def _dim(self):
        overlay = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        self.screen.blit(overlay, (0, 0))

    # ============================================================
    def run(self):
        self.sound.play_bgm("menu")
        while True:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(S.FPS)
