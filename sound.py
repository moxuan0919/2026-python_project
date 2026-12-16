"""C7 音訊控制。使用獨立的音樂聲道，裝備音效跟著動畫時間播放。"""
from pathlib import Path
import pygame as pg


class Audio:
    def __init__(self):
        self.music = 6
        self.fx = 9
        self.mute = False
        self.ready = False
        self.queue = []
        base = Path(__file__).resolve().parent / "audio_c7"
        try:
            if not pg.mixer.get_init():
                pg.mixer.init()
            names = "click play swap coin clear win lose".split()
            names += ["bonus"+str(i) for i in range(5)]
            self.clips = {n: pg.mixer.Sound(str(base/(n+".wav"))) for n in names}
            pg.mixer.music.load(str(base/"dusk.ogg"))
            self.ready = True
            self.volume()
            pg.mixer.music.play(-1, fade_ms=600)
        except (OSError, pg.error) as error:
            self.ready = False
            print("目前無聲，請檢查 audio_c7 資料夾及音訊裝置。", error)

    def volume(self):
        if self.ready:
            pg.mixer.music.set_volume(0 if self.mute else self.music/10)
            for clip in self.clips.values():
                clip.set_volume(0 if self.mute else self.fx/10)

    def play(self, name):
        if self.ready and not self.mute and self.fx:
            if name in ("clear","win","coin","play","swap"):
                pg.mixer.music.set_volume(self.music/32)
                self.duck_until = pg.time.get_ticks()+480
            self.clips[name].play()

    def recover(self):
        if getattr(self, "duck_until", 0) and pg.time.get_ticks() >= self.duck_until:
            self.duck_until = 0
            self.volume()

    def key(self, key):
        if key == pg.K_m:
            self.mute = not self.mute
        elif key in (pg.K_LEFT, pg.K_RIGHT):
            self.music = max(0,min(10,self.music+(1 if key==pg.K_RIGHT else -1)))
        elif key in (pg.K_DOWN, pg.K_UP):
            self.fx = max(0,min(10,self.fx+(1 if key==pg.K_UP else -1)))
        else:
            return
        self.volume()
        if key in (pg.K_DOWN,pg.K_UP):
            self.play("click")

    def start(self, effect, lost):
        self.play("play" if effect.play else "swap")
        self.queue = [(500+i*110,"bonus"+str(i)) for i in range(len(effect.bonuses))]
        if effect.cleared:
            self.queue.append((effect.duration-710,"win" if effect.won else "clear"))
        elif lost:
            self.queue.append((effect.duration-160,"lose"))

    def tick(self, elapsed):
        while self.queue and elapsed >= self.queue[0][0]:
            self.play(self.queue.pop(0)[1])

    def status(self):
        if not self.ready:
            return "無聲模式"
        if self.mute:
            return "M  解除靜音"
        return f"音樂 {10*self.music}%  ← →     音效 {10*self.fx}%  ↓ ↑     M 靜音"
