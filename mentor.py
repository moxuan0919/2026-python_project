"""阿焊的第一張工單。固定開局，其餘出牌、補牌與結算沿用 Game。"""
from collections import Counter
from math import sin
import pygame as pg
from cards import get_card_name
from relics import RELICS

GOLD, GREEN, PALE, DARK = "#ffb553","#72e1b9","#fff1d4","#0d1820"


def portrait(surface,x,y):
    """原創像素技師，護目鏡、工作帽、耳罩、鬍鬚和工作服。"""
    t=pg.time.get_ticks()
    palette=dict(d="#101522",h="#ef8037",l="#ffc35d",s="#a84728",a="#426275",
                 b="#233444",m="#98bac1",g="#63dfcc",w="#fff1c5",f="#e79c68",
                 k="#b05a40",r="#6b3730",p="#eed5aa")
    def rect(i,j,w,h,c):
        surface.fill(palette[c],(x+4*i,y+4*j,4*w,4*h))
    rect(3,4,17,16,'d')
    rect(5,2,12,5,'s')
    rect(7,1,8,2,'l')
    rect(4,4,15,4,'h')
    rect(5,3,11,1,'l')
    rect(11,1,2,6,'s')
    rect(2,7,19,2,'d')
    rect(3,7,18,1,'l')
    rect(5,9,13,8,'k')
    rect(7,9,11,7,'f')
    for i in (2,18):
        rect(i,10,3,6,'b')
        rect(i,11,2,4,'m')
    for i in (5,12):
        rect(i,4,6,4,'d')
        rect(i+1,5,4,2,'g')
        rect(i+1,5,2,1,'w')
    for i in (8,15):
        rect(i-1,10,3,1,'r')
        rect(i,11,1,1 if t%3300<135 else 2,'d')
    rect(11,12,2,2,'k')
    rect(5,14,2,4,'m')
    rect(17,14,2,4,'m')
    rect(7,15,10,5,'p')
    rect(9,14,6,2,'w')
    rect(10,16,4,1+(t//230)%2,'r')
    rect(0,20,22,3,'b')
    rect(4,18,4,4,'a')
    rect(16,18,3,4,'a')
    rect(9,19,6,2,'m')
    for i in (3,17):
        rect(i,19,2,4,'h')
        rect(i,21,2,1,'l')


class Mentor:
    def __init__(self,ui,from_new=False):
        self.from_new=from_new
        self.step=0
        self.hint=""
        g=ui.g
        g.equipment=[RELICS[0]]
        g.job=4
        # 先從原本的 40 張牌抽出指定起手與下一張，避免憑空生牌。
        cards=g.hand+g.deck.draw_pile
        g.hand="gear battery wire gear battery wire gear battery".split()
        for card in g.hand+["chip"]:
            cards.remove(card)
        g.deck.draw_pile=cards+["chip"]

    def wanted(self,ui):
        if self.step==1:
            need=Counter(["gear"])
        elif self.step==2:
            need=Counter(["gear","wire","battery","chip"])
        elif self.step==3:
            need=Counter(["battery","battery"])
        else:
            return Counter()
        need.subtract(ui.g.hand[i] for i in ui.selected)
        return +need

    def accept(self,ui,action):
        kind,i=action
        self.hint=""
        if kind=="lesson_exit":
            ui.audio.queue.clear()
            ui.mentor=None
            ui.reset()
            ui.demo=False
            ui.page="home"
            return
        if kind=="lesson_new":
            ui.mentor=None
            ui.demo=False
            ui.reset()
            ui.page="confirm" if ui.book.data["run"] else "game"
            return
        if kind=="lesson_next":
            self.step=1
            return
        if kind=="lesson_continue":
            ui.mentor=None
            ui.message=""
            return
        if kind=="card":
            if i not in ui.selected and not self.wanted(ui)[ui.g.hand[i]]:
                self.hint="這張先留著，試試有亮框的牌。"
                return
            ui.action(action)
            return
        if kind in ("play","swap"):
            if self.wanted(ui) or kind!=("swap" if self.step==1 else "play"):
                self.hint="這次先照亮框操作，選錯的牌再點一下就能取消。"
                return
            ui.action(action)
            if ui.burst:
                self.step+=1
                if self.step==4:
                    ui.book.data["mentor_done"]=True
                    ui.book.write()

    def paint(self,ui):
        g=ui.g
        canvas=ui.canvas
        n=self.step
        need=self.wanted(ui)
        pulse=int(2+1.5*(1+sin(pg.time.get_ticks()/155)))
        canvas.fill(DARK,(28,176,944,138))
        pg.draw.rect(canvas,"#213643",(38,181,924,126),border_radius=12)
        canvas.fill(GOLD,(38,191,5,106))
        portrait(canvas,58,194)
        ui.label("維修技師  阿焊",171,201,17,GOLD)
        ui.label(f"實習工單    {n+1} / 5",660,201,15,GREEN)
        if n==0:
            lines=("我是阿焊。發電機停了，咱們得在 4 次出牌內湊到 400 分。",
                   "下方是你手上的零件。先找找看，齒輪、電池、電線都有了，還缺什麼？")
        elif n==1:
            lines=("少了晶片！齒輪有三張，挑一張換掉。" if need else "選好了，按右下方的「換牌」。",
                   "換牌不扣出牌次數。這關有 3 次機會，可以把需要的牌留下來。")
        elif n==2:
            lines=("晶片來了！四種各選一張。還差 "+"、".join(get_card_name(k) for k in need) if need
                   else "看左下角，這手能拿 305 分。按「出牌」裝上去！",
                   "四種各一張是「完整機械」。牌面 70 分、組合加 200，磁力扳手再加 35。")
        elif n==3:
            lines=(f"已拿 {g.level_score} 分，還差 {g.level_target-g.level_score} 分。這次只選兩張電池。" if need
                   else "一對電池就夠了！按「出牌」，讓發電機動起來。",
                   "這關的額外委託是「只出一對」，能再拿 120 分。多選一張就不算囉。")
        else:
            lines=(f"發電機動了！兩手共拿 {g.level_score} 分，還剩 {g.plays_left} 次出牌。",
                   "接下來可以選升級、逛商店。省下來的出牌和換牌次數都能換金幣。")
        ui.label(lines[0],171,242,20,PALE)
        ui.label(self.hint or lines[1],171,278,17,GREEN if self.hint else "#cbdae1")
        ui.targets=[(r,a) for r,a in ui.targets if a[0] in ("card","play","swap")]
        for r,(kind,i) in ui.targets:
            if kind=="card":
                if n in (1,2,3) and i not in ui.selected and need[g.hand[i]]:
                    pg.draw.rect(canvas,GOLD,r.inflate(6,6),pulse,8)
                    ui.label("▼",r.centerx,r.y-18,16,GOLD,True)
            elif not need and kind==("swap" if n==1 else "play"):
                pg.draw.rect(canvas,GOLD,r.inflate(12,12),pulse,10)
            else:
                pg.draw.rect(canvas,"#24323b",r,border_radius=8)
                ui.label("出牌" if kind=="play" else "換牌",*r.center,20,"#94a7b2",True)
        if n in (0,4):
            ui.targets=[]
            canvas.fill(DARK,(25,522,950,105))
            if n==0:
                ui.button((326,545,348,60),"跟阿焊一起修",("lesson_next",None),GREEN)
            else:
                for x,title,detail,score,color in (
                    (60,"第一手    完整機械","四種零件各一張，磁力扳手再加 35 分",305,GOLD),
                    (510,"第二手    一對電池","換組合加成 15%，再拿委託獎勵 120 分",g.level_score-305,GREEN)):
                    pg.draw.rect(canvas,"#1d303d",(x,337,430,161),border_radius=12)
                    ui.label(title,x+215,367,20,PALE,True)
                    ui.label(f"+ {score} 分",x+215,414,32,color,True)
                    ui.label(detail,x+215,464,17,"#cbdae1",True)
                ui.button((122,545,365,60),"繼續試玩：選升級",("lesson_continue",None),GREEN)
                ui.button((513,545,365,60),"正式開局（從第一關）",("lesson_new",None))
        elif not ui.selected:
            canvas.fill(DARK,(30,533,940,75))
            ui.label("點選亮框零件    ·    再點一次可取消",500,570,19,PALE,True)
        leaving=self.from_new and n<4
        ui.button((808,186,142,36),"跳過教學" if leaving else "回主選單",
                  ("lesson_new" if leaving else "lesson_exit",None),"#b8ced1")
