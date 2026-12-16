"""工坊路線與臨時委託。預覽只讀，確認出牌才結算。"""
from collections import Counter
from random import choice
from cards import CARD_NAMES

CORES = [
    ("量產線","三張以上同種 ×1.6", {"gear":16,"battery":12,"wire":6,"chip":6}),
    ("微型工坊","只出 1～2 張 ×2.1", {"gear":6,"battery":6,"wire":14,"chip":14}),
    ("變速箱","換組合每連一手 +15%，上限 +45%",dict.fromkeys(CARD_NAMES,10)),
    ("蓄能爐","換牌儲能，逐次 +30%，出牌耗盡",{"gear":8,"battery":14,"wire":10,"chip":8}),
]
JOBS = [
    ("只出一張晶片",lambda c: list(c)==['chip']),
    ("出三張不同種類",lambda c: len(c)==len(set(c))==3),
    ("出兩組不同對子",lambda c: sorted(Counter(c).values())==[2,2]),
    ("至少三張同種",lambda c: max(Counter(c).values())>=3),
    ("只出一對",lambda c: len(c)==2 and len(set(c))==1),
    ("電池開頭、齒輪收尾",lambda c: c[0]=='battery' and c[-1]=='gear'),
    ("電線開頭、晶片收尾",lambda c: c[0]=='wire' and c[-1]=='chip'),
    ("只出齒輪和電池各一張",lambda c: len(c)==2 and set(c)=={'gear','battery'}),
]
TARGETS=[400,850,1350,1775,2200,2450,2900,3350,3650]


def new_order(g):
    g.job=choice([i for i in range(len(JOBS)) if i!=getattr(g,'job',None)])
    g.claimed=False
    g.chain=g.charge=0
    g.rush=g.forged=False
    g.used=[]


def apply(g,c,result):
    name=result['combo_name']
    chain=0
    if g.last_combo and name not in ('無組合',g.last_combo):
        chain=min(3,g.chain+1)
    hit=not g.claimed and JOBS[g.job][1](c)
    factor=[160 if max(Counter(c).values())>=3 else 100,
            210 if len(c)<=2 else 100,100+15*chain,100+30*g.charge][g.core]
    result.update(chain=chain,hit=hit,factor=factor)
    result['total_score']=(result['total_score']*factor+50)//100+(120 if hit else 0)
    return result
