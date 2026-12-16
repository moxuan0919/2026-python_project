"""開局裝備。每件由名稱、說明、圖示和觸發條件組成。"""
from random import sample
from typing import NamedTuple, Callable


class Relic(NamedTuple):
    name: str
    description: str
    icon: str
    bonus: Callable


# c 是本次出牌，g 是出牌前的遊戲狀態。預覽時不能修改狀態。
RELICS = [
    Relic("磁力扳手", "每張齒輪 +35 分", "gear", lambda c,g: 35*c.count("gear")),
    Relic("並聯電源", "每張電池 +30 分", "battery", lambda c,g: 30*c.count("battery")),
    Relic("雙線探針", "電線、晶片各 +15 分", "wire", lambda c,g: 15*(c.count("wire")+c.count("chip"))),
    Relic("超載線圈", "至少三張電池 +240 分", "battery", lambda c,g: 240 if c.count("battery")>=3 else 0),
    Relic("短路開關", "只出兩張電線 +180 分", "wire", lambda c,g: 180 if len(c)==c.count("wire")==2 else 0),
    Relic("雙核主機", "至少兩張晶片 +120 分", "chip", lambda c,g: 120 if c.count("chip")>=2 else 0),
    Relic("四軸車床", "四張同種 +360 分", "gear", lambda c,g: 360 if len(c)==4 and len(set(c))==1 else 0),
    Relic("鏡像齒輪", "兩組不同對子 +180 分", "gear", lambda c,g: 180 if len(c)==4 and len(set(c))==2 and c.count(c[0])==2 else 0),
    Relic("脈衝啟動器", "每關首次出牌 +160 分", "battery", lambda c,g: 160 if g.plays_left==g.stats.plays_per_level else 0),
    Relic("末班輸送帶", "每關最後一次機會 +300 分", "wire", lambda c,g: 300 if g.plays_left==1 else 0),
    Relic("回收馬達", "本關每換過一次牌 +25 分", "gear", lambda c,g: 25*(g.stats.swaps_per_level-g.swaps_left)),
    Relic("備用保險絲", "每剩一次換牌 +20 分", "wire", lambda c,g: 20*g.swaps_left),
    Relic("單晶放大器", "單出一張晶片 +210 分", "chip", lambda c,g: 210 if len(c)==1 and c[0]=="chip" else 0),
    Relic("三相轉換器", "只出三張且不同種 +145 分", "battery", lambda c,g: 145 if len(c)==len(set(c))==3 else 0),
    Relic("串接匯流排", "首張與上次同種類 +95 分", "chip", lambda c,g: 95 if c[0]==g.last_first else 0),
    Relic("學習晶片","本關每出過一手 +35 分","chip",lambda c,g:35*len(g.used)),
    Relic("逆向接頭","首尾不同且出四張 +65 分","wire",lambda c,g:65 if len(c)==4 and c[0]!=c[-1] else 0),
    Relic("冷卻泵","換牌後下一手 +100 分","battery",lambda c,g:100 if g.charge else 0),
    Relic("回聲輪","首尾同種且至少三張 +95","gear",lambda c,g:95 if len(c)>=3 and c[0]==c[-1] else 0),
    Relic("試作台","本關每用過一種牌型 +30","gear",lambda c,g:30*len(set(g.used))),
    Relic("加急電表","一般 +20，加急 +100","battery",lambda c,g:100 if g.rush else 20),
    Relic("分流器","兩張不同種 +145 分","wire",lambda c,g:145 if len(c)==len(set(c))==2 else 0),
    Relic("驗收章","完成委託後每手 +85 分","chip",lambda c,g:85 if g.claimed else 0),
    Relic("庫存探針","手中每留一張晶片 +32","chip",lambda c,g:32*max(0,g.hand.count("chip")-c.count("chip"))),
]


def offer_relics():
    return sample(RELICS, 3)
