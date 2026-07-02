"""
音效模块
=========
用 numpy 程序化生成音效，无需音频文件。
如果 numpy 不可用，自动降级为静音（不影响游戏）。
"""
import pygame

try:
    import numpy as np
    _HAS_NUMPY = True
except ImportError:
    _HAS_NUMPY = False

SAMPLE_RATE = 22050


def _make_sound(wave):
    """把 numpy 波形数组转成 pygame Sound（立体声）"""
    wave = np.clip(wave, -1, 1)
    audio = (wave * 32767).astype(np.int16)
    stereo = np.column_stack((audio, audio))
    return pygame.sndarray.make_sound(np.ascontiguousarray(stereo))


def _tone(freq, duration, volume=0.5, decay=True):
    """生成一个带衰减的音调"""
    n = int(SAMPLE_RATE * duration)
    t = np.linspace(0, duration, n, False)
    wave = np.sin(2 * np.pi * freq * t)
    # 加一点谐波让声音更丰满
    wave += 0.3 * np.sin(2 * np.pi * freq * 2 * t)
    if decay:
        envelope = np.exp(-3 * t / duration)
        wave *= envelope
    return wave * volume


def _noise(duration, volume=0.5):
    """生成白噪声（用于撞击、爆炸）"""
    n = int(SAMPLE_RATE * duration)
    t = np.linspace(0, duration, n, False)
    wave = np.random.uniform(-1, 1, n)
    envelope = np.exp(-8 * t / duration)
    return wave * envelope * volume


def _mix(*waves):
    """把多个不同长度的波形混合（对齐到最长的，短的补零）"""
    length = max(len(w) for w in waves)
    out = np.zeros(length)
    for w in waves:
        out[:len(w)] += w
    return out


class SoundManager:
    """音效管理器"""
    def __init__(self):
        global SAMPLE_RATE
        self.enabled = False
        self.sounds = {}
        self.bgm_menu = None
        self.bgm_game = None
        self._bgm_channel = None
        self._current_bgm = None
        if not _HAS_NUMPY:
            return
        try:
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2)
            # 用 mixer 实际协商的采样率，避免数组长度不匹配
            got = pygame.mixer.get_init()
            if got:
                SAMPLE_RATE = got[0]
            pygame.mixer.set_num_channels(16)   # 足够多的通道，BGM+SFX不互相打断
            self._generate()
            self.enabled = True
        except Exception as e:
            print(f"[音效] 初始化失败，静音运行: {e}")
            self.enabled = False

    def _generate(self):
        """生成所有音效"""
        # 发射：向上滑音 "咻"
        n = int(SAMPLE_RATE * 0.3)
        t = np.linspace(0, 0.3, n, False)
        freq = np.linspace(200, 600, n)
        launch = np.sin(2 * np.pi * freq * t) * np.exp(-2 * t / 0.3) * 0.4
        self.sounds["launch"] = _make_sound(launch)

        # 木头撞击："咚"
        self.sounds["hit_wood"] = _make_sound(_mix(_tone(150, 0.15, 0.5), _noise(0.15, 0.3)))
        # 石头撞击："铛"
        self.sounds["hit_stone"] = _make_sound(_mix(_tone(400, 0.12, 0.4), _noise(0.1, 0.2)))
        # 玻璃碎："叮"
        self.sounds["hit_glass"] = _make_sound(_mix(_tone(900, 0.2, 0.35), _noise(0.15, 0.25)))
        # 猪被消灭："噗"（下滑音）
        n2 = int(SAMPLE_RATE * 0.35)
        t2 = np.linspace(0, 0.35, n2, False)
        freq2 = np.linspace(500, 150, n2)
        pop = np.sin(2 * np.pi * freq2 * t2) * np.exp(-3 * t2 / 0.35) * 0.5
        self.sounds["pig_pop"] = _make_sound(pop)

        # 技能触发："嗖"
        self.sounds["skill"] = _make_sound(_mix(_tone(700, 0.2, 0.4), _tone(1000, 0.15, 0.3)))
        # 黄鸟冲刺：快速上升啸叫
        nd = int(SAMPLE_RATE * 0.25)
        td = np.linspace(0, 0.25, nd, False)
        fd = np.linspace(400, 1400, nd)
        dash = np.sin(2 * np.pi * fd * td) * np.exp(-3 * td / 0.25) * 0.4
        self.sounds["dash"] = _make_sound(dash)
        # 蓝鸟分裂：三连清脆音
        split = np.concatenate([_tone(f, 0.08, 0.35) for f in [800, 1000, 1250]])
        self.sounds["split"] = _make_sound(split)
        # 黑鸟爆炸：低频轰鸣 + 噪声
        boom = _mix(_tone(80, 0.5, 0.6), _tone(120, 0.4, 0.4), _noise(0.5, 0.5))
        self.sounds["explode"] = _make_sound(boom)
        # 连击：升调叮
        for i in range(1, 9):
            freq = 500 + i * 120
            self.sounds[f"combo{i}"] = _make_sound(_tone(freq, 0.1, 0.35))
        # 胜利：上升琶音
        win = np.concatenate([_tone(f, 0.15, 0.4) for f in [523, 659, 784, 1047]])
        self.sounds["win"] = _make_sound(win)
        # 失败：下降音
        lose = np.concatenate([_tone(f, 0.2, 0.4) for f in [400, 330, 260]])
        self.sounds["lose"] = _make_sound(lose)
        # 点击
        self.sounds["click"] = _make_sound(_tone(600, 0.06, 0.3))
        # 拉弹弓：橡皮筋绷紧
        self.sounds["stretch"] = _make_sound(_tone(220, 0.1, 0.2))

        # 生成背景音乐
        self._generate_bgm()

    def _generate_bgm(self):
        """程序化生成循环背景音乐（旋律 + 低音和声，明快悦耳）"""
        # 音名到频率
        N = {
            'C3': 130.81, 'D3': 146.83, 'E3': 164.81, 'F3': 174.61, 'G3': 196.00,
            'A3': 220.00, 'B3': 246.94,
            'C4': 261.63, 'D4': 293.66, 'E4': 329.63, 'F4': 349.23, 'G4': 392.00,
            'A4': 440.00, 'B4': 493.88, 'C5': 523.25, 'D5': 587.33, 'E5': 659.25,
        }
        # 菜单曲：C大调，轻快民谣感（旋律 + 根音低音）
        menu_melody = ['E4', 'G4', 'C5', 'G4', 'E4', 'G4', 'A4', 'G4',
                       'F4', 'A4', 'C5', 'A4', 'F4', 'D4', 'E4', 'C4']
        menu_bass = ['C3', 'C3', 'C3', 'C3', 'A3', 'A3', 'A3', 'A3',
                     'F3', 'F3', 'F3', 'F3', 'G3', 'G3', 'C3', 'C3']
        self.bgm_menu = _make_sound(
            self._song([N[n] for n in menu_melody], [N[n] for n in menu_bass],
                       beat=0.34, mel_vol=0.16, bass_vol=0.10))

        # 游戏曲：G大调，稍活泼有推进感
        game_melody = ['G4', 'B4', 'D5', 'B4', 'G4', 'A4', 'B4', 'A4',
                       'C5', 'B4', 'A4', 'G4', 'E4', 'G4', 'D4', 'G4']
        game_bass = ['G3', 'G3', 'G3', 'G3', 'E3', 'E3', 'E3', 'E3',
                     'C3', 'C3', 'C3', 'C3', 'D3', 'D3', 'G3', 'G3']
        self.bgm_game = _make_sound(
            self._song([N[n] for n in game_melody], [N[n] for n in game_bass],
                       beat=0.30, mel_vol=0.14, bass_vol=0.09))

    def _soft_note(self, freq, dur, volume):
        """柔和音符：基频+泛音，钟琴般音色，平滑包络"""
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0, dur, n, False)
        wave = (np.sin(2 * np.pi * freq * t)
                + 0.4 * np.sin(2 * np.pi * freq * 2 * t)
                + 0.15 * np.sin(2 * np.pi * freq * 3 * t))
        # 平滑 attack + 指数 release，避免爆音
        env = np.exp(-2.2 * t / dur)
        fade = max(1, int(n * 0.04))
        env[:fade] *= np.linspace(0, 1, fade)
        return wave * env * volume

    def _song(self, melody, bass, beat=0.3, mel_vol=0.15, bass_vol=0.09):
        """把旋律+低音合成为一段可无缝循环的音乐"""
        total = int(SAMPLE_RATE * beat * len(melody))
        track = np.zeros(total)
        for i, freq in enumerate(melody):
            note = self._soft_note(freq, beat * 1.05, mel_vol)  # 略长做连奏
            start = int(SAMPLE_RATE * beat * i)
            end = min(start + len(note), total)
            track[start:end] += note[:end - start]
        # 低音每两拍换一次，铺底
        for i, freq in enumerate(bass):
            note = self._soft_note(freq, beat * 1.1, bass_vol)
            start = int(SAMPLE_RATE * beat * i)
            end = min(start + len(note), total)
            track[start:end] += note[:end - start]
        # 整体淡入淡出边缘，保证循环接缝平滑
        edge = int(SAMPLE_RATE * 0.02)
        track[:edge] *= np.linspace(0, 1, edge)
        track[-edge:] *= np.linspace(1, 0, edge)
        return track

    def play(self, name):
        """播放音效"""
        if self.enabled and name in self.sounds:
            self.sounds[name].play()

    def play_bgm(self, which="game"):
        """循环播放背景音乐"""
        if not self.enabled:
            return
        try:
            bgm = self.bgm_menu if which == "menu" else self.bgm_game
            if self._current_bgm is not bgm:
                if self._bgm_channel:
                    self._bgm_channel.stop()
                self._bgm_channel = bgm.play(loops=-1)
                self._current_bgm = bgm
        except Exception:
            pass

    def stop_bgm(self):
        if self._bgm_channel:
            self._bgm_channel.stop()
            self._bgm_channel = None
            self._current_bgm = None
