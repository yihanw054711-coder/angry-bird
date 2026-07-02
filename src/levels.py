"""
关卡配置模块
=============
每个关卡定义：
  - birds: 本关可用小鸟队列（按顺序）
  - layout: 障碍物/小猪布局（类型 + 坐标）

坐标以左下角贴地为基准，y 用距离地面的高度表示，方便堆叠。
"""
from . import settings as S

# 方便定位：地面上方某个高度
G = S.GROUND_Y


def _stack(bx, by_from_ground, items):
    """辅助：从地面往上堆叠一列，返回布局列表
    items: [(type, size), ...] 从下往上
    """
    result = []
    y = G
    for typ, size in items:
        y -= size
        result.append((typ, bx, y, size))
    return result


LEVELS = [
    # ---------- 第1关：入门 ----------
    {
        "name": "Level 1 - 热身",
        "birds": ["red", "red", "yellow"],
        "layout": [
            ("wood", 780, G - 48, 48),
            ("wood", 780, G - 96, 48),
            ("wood", 850, G - 48, 48),
            ("wood", 850, G - 96, 48),
            ("pig", 815, G - 138, 42),
            ("pig", 730, G - 42, 42),
        ],
    },
    # ---------- 第2关：石头堡垒 ----------
    {
        "name": "Level 2 - 石头堡垒",
        "birds": ["red", "yellow", "blue", "yellow"],
        "layout": [
            ("stone", 760, G - 48, 48),
            ("stone", 760, G - 96, 48),
            ("stone", 900, G - 48, 48),
            ("stone", 900, G - 96, 48),
            ("wood", 808, G - 48, 48),
            ("wood", 852, G - 48, 48),
            ("glass", 808, G - 96, 48),
            ("glass", 852, G - 96, 48),
            ("pig", 785, G - 138, 42),
            ("pig", 835, G - 138, 42),
            ("pig", 700, G - 42, 42),
        ],
    },
    # ---------- 第3关：高塔 ----------
    {
        "name": "Level 3 - 摇摇高塔",
        "birds": ["yellow", "blue", "black", "red"],
        "layout": [
            ("stone", 820, G - 48, 48),
            ("stone", 820, G - 96, 48),
            ("wood", 820, G - 144, 48),
            ("wood", 820, G - 192, 48),
            ("glass", 820, G - 240, 48),
            ("pig", 827, G - 285, 42),
            ("pig", 700, G - 42, 42),
            ("pig", 940, G - 42, 42),
            ("wood", 690, G - 48, 48),
            ("wood", 930, G - 48, 48),
        ],
    },
    # ---------- 第4关：炸弹关 ----------
    {
        "name": "Level 4 - 炸弹狂欢",
        "birds": ["black", "blue", "yellow", "black"],
        "layout": [
            ("stone", 720, G - 48, 48),
            ("stone", 768, G - 48, 48),
            ("stone", 816, G - 48, 48),
            ("stone", 864, G - 48, 48),
            ("stone", 912, G - 48, 48),
            ("wood", 720, G - 96, 48),
            ("wood", 912, G - 96, 48),
            ("glass", 768, G - 96, 48),
            ("glass", 816, G - 96, 48),
            ("glass", 864, G - 96, 48),
            ("pig", 743, G - 138, 42),
            ("pig", 815, G - 138, 42),
            ("pig", 887, G - 138, 42),
            ("pig", 660, G - 42, 42),
        ],
    },
]


def get_level(index):
    """获取关卡数据（index 从0开始）"""
    if 0 <= index < len(LEVELS):
        return LEVELS[index]
    return None


def level_count():
    return len(LEVELS)
