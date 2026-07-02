"""
粒子特效系统
=============
用于爆炸、碎屑、灰尘等视觉效果
"""
import pygame
import random
import math


class Particle:
    """单个粒子"""
    def __init__(self, x, y, color, vx=None, vy=None, size=None, life=None, gravity=0.2):
        self.x = x
        self.y = y
        self.vx = vx if vx is not None else random.uniform(-4, 4)
        self.vy = vy if vy is not None else random.uniform(-6, -1)
        self.color = color
        self.size = size if size is not None else random.randint(3, 7)
        self.life = life if life is not None else random.randint(20, 40)
        self.max_life = self.life
        self.gravity = gravity

    def update(self):
        self.vy += self.gravity
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        return self.life > 0

    def draw(self, screen):
        # 随生命周期淡出、缩小
        ratio = self.life / self.max_life
        size = max(1, int(self.size * ratio))
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), size)


class ParticleSystem:
    """粒子系统管理器"""
    def __init__(self):
        self.particles = []

    def explode(self, x, y, color, count=15, spread=5):
        """在指定位置产生一团爆炸粒子"""
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(1, spread)
            self.particles.append(Particle(
                x, y, color,
                vx=math.cos(angle) * speed,
                vy=math.sin(angle) * speed - 2,
            ))

    def dust(self, x, y, count=6):
        """产生灰尘（落地效果）"""
        for _ in range(count):
            self.particles.append(Particle(
                x, y, (200, 190, 170),
                vx=random.uniform(-2, 2),
                vy=random.uniform(-3, -0.5),
                size=random.randint(2, 4),
                life=random.randint(15, 25),
                gravity=0.1,
            ))

    def star_burst(self, x, y, color=(255, 200, 40), count=20):
        """星星爆发（胜利/得分效果）"""
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(2, 7)
            self.particles.append(Particle(
                x, y, color,
                vx=math.cos(angle) * speed,
                vy=math.sin(angle) * speed,
                size=random.randint(3, 6),
                life=random.randint(25, 45),
                gravity=0.05,
            ))

    def update(self):
        self.particles = [p for p in self.particles if p.update()]

    def draw(self, screen):
        for p in self.particles:
            p.draw(screen)

    def clear(self):
        self.particles = []
