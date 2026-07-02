"""
资源加载模块
=============
加载 assets/ 目录下的图片素材（Kenney Shape Characters, CC0）。
若素材缺失则返回 None，游戏自动降级为代码绘制。
"""
import os
import pygame

_ASSET_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
_cache = {}


def load_image(name, size=None):
    """加载图片并可选缩放。失败返回 None（触发降级绘制）"""
    key = (name, size)
    if key in _cache:
        return _cache[key]
    path = os.path.join(_ASSET_DIR, name)
    if not os.path.exists(path):
        _cache[key] = None
        return None
    try:
        img = pygame.image.load(path).convert_alpha()
        if size:
            img = pygame.transform.smoothscale(img, size)
        _cache[key] = img
        return img
    except Exception:
        _cache[key] = None
        return None


# 小鸟类型 -> 素材文件名
BIRD_SPRITES = {
    "red": "bird_red.png",
    "yellow": "bird_yellow.png",
    "blue": "bird_blue.png",
    "black": "bird_black.png",
}
PIG_SPRITE = "pig.png"
