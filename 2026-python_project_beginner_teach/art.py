"""工坊的像素風景、零件圖案與金屬邊框。只使用獨立亂數，不影響抽牌。"""
import pygame as pg
import random
from functools import lru_cache

DARK = '#0a1119'
GOLD = '#ffb553'


@lru_cache(None)
def scenery(mode):
    rng = random.Random(41)
    bg = pg.Surface((1000,640))
    bg.fill('#101a24')
    for x in range(0,1000,24):
        for y in range(96,640,24):
            bg.fill('#23313c',(x,y,2,2))
    sky = pg.Surface((500,43))
    top,bottom = {'shop':('#175263','#89ecc2'),'boss':('#73283a','#ff794a'),
                  'field':('#643853','#ffad55')}[mode]
    for y in range(43):
        sky.fill(pg.Color(top).lerp(bottom,y/36 if y<36 else 1),(0,y,500,1))
    pg.draw.circle(sky,'#ffe7a3',(313,23),17)
    for _ in range(32):
        sky.fill(bottom,(rng.randrange(500),rng.randrange(28),rng.randrange(3,34),1))
    for layer,col in enumerate(('#875058' if mode!='shop' else '#336271','#422f42','#132130')):
        for x in range(0,500,7):
            y = rng.randrange(17,34)+4*layer
            sky.fill(col,(x,y,11,43))
            if rng.random()<.15:
                sky.fill(col,(x+2,y-10,3,14))
                sky.fill('#ff7544',(x+2,y-11,2,1))
            if layer==2:
                for i in range(3):
                    if rng.random()<.5:sky.fill(GOLD,(x+i*2,y+2,1,1))
    for x in (117,210,366):
        for dx in (-8,8):
            pg.draw.line(sky,DARK,(x,5),(x+dx,42),2)
        for y in (10,16,25):
            sky.fill(DARK,(x-9,y,19,2))
        for i in range(93):
            sky.set_at((x+i,11+int(i*(93-i)/170)),DARK)
    for x in (0,390):
        pg.draw.polygon(sky,DARK,[(x,0),(x+110,0),(x+98,43),(x,43)] if not x else [(x+12,0),(500,0),(500,43),(x,43)])
    bg.blit(pg.transform.scale(sky,(1000,86)),(0,0))
    bg.fill(bottom,(0,85,1000,3))
    for x in (8,978):
        bg.fill('#273544',(x,96,14,532))
        for y in range(100,630,42):
            bg.fill(DARK,(x+4,y,6,6))
        for y in range(478,609,16):
            pg.draw.polygon(bg,bottom,[(x,y),(x+13,y-6),(x+13,y+1),(x,y+7)])
    return bg


def plate(s,r,c,active=False):
    r=pg.Rect(r)
    shade=pg.Color(c)
    pg.draw.rect(s,DARK,r.move(0,5),border_radius=6)
    pg.draw.rect(s,pg.Color('#192532').lerp(shade,.19 if active else .05),r,border_radius=6)
    pg.draw.rect(s,shade if active else '#475765',r,3 if active else 1,6)
    s.fill(c,(r.x+14,r.y,r.w-28,4))
    for x in (r.x+6,r.right-10):
        s.fill('#84929a',(x,r.y+7,4,4))
    if active:
        for x in range(r.x+7,r.right-10,12):
            pg.draw.line(s,c,(x,r.bottom-5),(x+5,r.bottom-10),3)


# 低解析度繪製後以整數倍率放大，保留像素邊緣。
@lru_cache(None)
def sprite(kind,color,size):
    a=pg.Surface((24,24),pg.SRCALPHA)
    c=pg.Color(color)
    dark=c.lerp(DARK,.55)
    light=c.lerp('white',.63)
    def box(x,y,w,h,t=c):
        a.fill(t,(x,y,w,h))
    def ring(x,y,r):
        for dy,t in ((2,dark),(0,c)):
            pg.draw.circle(a,t,(x,y+dy),r)
        pg.draw.circle(a,DARK,(x,y),r//2)
        box(x-2,y-r+1,4,1,light)
    if kind=='gear':
        for dy,t in ((2,dark),(0,c)):
            for x,y in [(10,1),(10,17),(2,9),(18,9),(4,3),(16,3),(4,15),(16,15)]:
                box(x,y+dy,4,4,t)
        ring(12,11,8)
        for x,y in [(6,11),(17,11),(11,16)]:box(x,y,2,2,dark)
    elif kind=='battery':
        box(9,1,6,3,light);box(5,4,14,18,dark);box(5,3,13,17)
        box(7,5,9,13,DARK);box(5,3,2,16,light)
        pg.draw.polygon(a,c,[(12,6),(8,12),(11,12),(10,16),(15,10),(12,10)])
    elif kind=='chip':
        for i in range(6,20,3):
            box(i,2,1,20,GOLD);box(2,i,20,1,GOLD)
        box(4,4,16,16,dark);box(4,4,15,14);box(6,6,11,10,DARK)
        box(8,8,7,6,dark);box(8,8,5,4,light);box(4,4,15,1,light)
    elif kind=='wire':
        for dy,t,w in [(2,dark,4),(0,c,3),(-1,light,1)]:
            pg.draw.lines(a,t,False,[(2,6+dy),(15,6+dy),(19,10+dy),(17,15+dy),(9,15+dy),(7,12+dy),(9,10+dy),(13,10+dy),(14,13+dy),(10,19+dy),(3,19+dy)],w)
        for y in (4,17):
            box(1,y,5,5,GOLD);box(1,y,4,1,light)
    elif kind=='磁力扳手':
        pg.draw.line(a,c,(5,19),(16,8),5);ring(5,18,4);ring(16,7,6);box(16,0,7,7,(0,0,0,0))
    elif kind in ('並聯電源','三相轉換器','備用保險絲'):
        n=2 if kind=='並聯電源' else 3 if kind=='三相轉換器' else 1
        for i in range(n):
            x=9+7*i-3*(n-1)
            box(x,4,6,16,dark);box(x+1,6,4,12);box(x+1,3,4,3,light);box(x+1,10,4,3,DARK)
    elif kind in ('鏡像齒輪','回收馬達','雙核主機','四軸車床'):
        if kind=='回收馬達':box(2,5,20,14,dark);ring(12,11,7)
        elif kind=='雙核主機':box(1,5,22,13,dark);box(3,7,8,8);box(13,7,8,8,light)
        elif kind=='四軸車床':
            for x in (7,17):
                for y in (6,16):ring(x,y,4)
        else:ring(7,8,6);ring(17,14,5)
    elif kind in ('雙線探針','超載線圈','串接匯流排'):
        if kind=='雙線探針':
            for x in (6,15):box(x,2,2,18,light);box(x-1,9,5,11);box(x-2,9,7,2,dark)
        elif kind=='超載線圈':
            box(10,1,4,22,light)
            for y in range(4,20,4):box(4,y,16,3,dark);box(4,y,14,2)
        else:
            box(2,10,20,4,light)
            for x in (2,10,18):box(x,5,4,14);box(x,6,3,3,DARK)
    elif kind=='短路開關':
        box(2,15,20,6,dark);pg.draw.line(a,light,(5,14),(16,5),3);ring(17,5,4)
    elif kind=='脈衝啟動器':
        pg.draw.lines(a,c,False,[(1,12),(6,12),(9,3),(13,20),(16,8),(18,12),(22,12)],3)
    elif kind=='末班輸送帶':
        box(1,11,22,9,dark);box(7,4,10,6)
        for x in (5,12,19):ring(x,15,3)
    else:
        pg.draw.polygon(a,c,[(3,9),(10,9),(19,3),(19,20),(10,15),(3,15)])
        box(17,4,2,15,light);box(5,15,3,5,dark)
    return pg.transform.scale(a,(size,size))
