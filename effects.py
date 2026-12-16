"""單次操作的動畫。保存出牌前的圖案與加分，不再執行遊戲操作。"""
from math import sin, cos, pi
import pygame as pg

GOLD = "#ffb553"
MINT = "#72e1b9"


def unit(x):
    return max(0, min(1, x))


def sparks(screen, center, t, count):
    if not 0 < t < 1:
        return
    for j in range(count):
        angle = j * 2.4
        speed = 80 + (j * 71 % 192)
        x = center[0] + cos(angle)*speed*t
        y = center[1] + sin(angle)*speed*t + 145*t*t - 82*t
        color = (MINT, GOLD, "#ff8456", "#fff2c0")[j % 4]
        pg.draw.line(screen, color, (x, y),
                     (x + cos(angle)*9*(1-t), y + sin(angle)*9*(1-t)), max(1,round(4*(1-t))))


class Burst:
    def __init__(self, ui, play):
        self.play = play
        self.frames = []
        g = ui.g
        cards = [g.hand[i] for i in ui.selected]
        self.bonuses = []
        if play:
            for index, item in enumerate(g.equipment):
                amount = item.bonus(cards, g)
                if amount:
                    self.bonuses.append((index, item.name, amount))
        for i in ui.selected:
            x = 500-len(g.hand)*51+102*i+4
            y = 353-round(ui.lift[i])
            self.frames.append((ui.screen.subsurface((x,y,94,148)).copy(), x+47, y+74))
        self.cleared = False
        self.won = False

    @property
    def duration(self):
        return (1080 + 110*len(self.bonuses) + 660*self.cleared) if self.play else 425

    def paint(self, ui, ms):
        screen = ui.screen
        n = len(self.frames)
        for i,(face,x,y) in enumerate(self.frames):
            u = unit((ms-i*26)/310)
            if not self.play:
                x += (1100-x)*u*u
                y -= 62*sin(pi*u)
                zoom = 1-.5*u
            else:
                v = 1-(1-u)**3
                x += (500+(i-(n-1)/2)*104-x)*v
                y += (355-y)*v-62*sin(pi*u)
                zoom = 1+.09*sin(pi*u)-unit((ms-460)/190)
            if zoom > .02:
                img = pg.transform.rotozoom(face, (i-(n-1)/2)*9*sin(pi*u), zoom)
                screen.blit(img,img.get_rect(center=(round(x),round(y))))
        if self.play:
            sparks(screen,(500,345),(ms-460)/580,46)
            if ms >= 470:
                pulse = sin(pi*unit((ms-470)/290))
                ui.label(ui.message,500,340,32+round(9*pulse),GOLD,True)
            for j,(slot,name,amount) in enumerate(self.bonuses):
                u = unit((ms-500-j*110)/180)
                if u:
                    pg.draw.rect(screen,MINT,(202+99*slot,173,98,51),2,7)
                    x = 500+round((j-(len(self.bonuses)-1)/2)*181)
                    ui.label(f"{name} +{amount}",x,435-round(14*u),17,MINT,True)
            if self.cleared:
                u = unit((ms-self.duration+710)/710)
                if u:
                    for x in (235,765):
                        sparks(screen,(x,512),u,42)
                    ui.label("九關全破！" if self.won else "訂單完成！",500,508,
                             36+round(9*sin(pi*u)),MINT,True)
        ui.label("空白鍵跳過",500,598,16,"#adc1c2",True)
