"""
游戏全局配置
================
所有可调参数集中在这里，方便统一修改
"""

# ---------------- 窗口 ----------------
WIDTH, HEIGHT = 1100, 650
FPS = 60
TITLE = "愤怒的小鸟 - Angry Bird"

# ---------------- 物理 ----------------
GRAVITY = 0.30             # 重力（降低，飞行更从容，留出技能反应时间）
GROUND_Y = 550
LAUNCH_POWER = 0.038       # 发射力度系数（大幅降低，速度适中，够时间触发技能）
MAX_DRAG = 130             # 最大拖拽距离（拉得更开，手感更好）
FRICTION = 0.72            # 地面摩擦
BOUNCE = 0.45              # 反弹系数
VELOCITY_SCALE = 5         # 发射速度倍率（launch与轨迹共用）

# ---------------- 弹弓 ----------------
SLING_X, SLING_Y = 170, 400

# ---------------- 颜色 ----------------
# 天空渐变
SKY_TOP = (98, 181, 229)
SKY_BOTTOM = (188, 230, 245)
# 地面
GROUND = (126, 200, 80)
GROUND_DARK = (96, 165, 60)
GRASS = (110, 190, 70)
DIRT = (155, 118, 83)
DIRT_DARK = (125, 92, 62)
# 小鸟
RED = (222, 66, 55)
RED_DARK = (180, 45, 38)
YELLOW = (248, 205, 55)
YELLOW_DARK = (215, 165, 30)
BLUE = (85, 165, 230)
BLUE_DARK = (55, 125, 195)
BLACK_BIRD = (60, 60, 68)
BLACK_BIRD_DARK = (35, 35, 42)
# 物体
WOOD = (178, 130, 76)
WOOD_DARK = (135, 92, 50)
STONE = (150, 150, 158)
STONE_DARK = (110, 110, 120)
GLASS = (150, 210, 225)
GLASS_DARK = (110, 175, 195)
PIG = (128, 205, 92)
PIG_DARK = (95, 165, 65)
# 通用
WHITE = (255, 255, 255)
BLACK = (35, 35, 40)
GRAY = (130, 130, 138)
DARK = (50, 50, 58)
GOLD = (255, 200, 40)
CLOUD = (255, 255, 255)

# ---------------- 游戏状态 ----------------
STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_LEVEL_CLEAR = "level_clear"
STATE_GAME_OVER = "game_over"
STATE_WIN_ALL = "win_all"

# ---------------- 得分 ----------------
SCORE_PIG = 5000
SCORE_WOOD = 500
SCORE_STONE = 800
SCORE_GLASS = 300
SCORE_BIRD_LEFT = 10000    # 每剩一只鸟的奖励
