"""廢土零件行 C 版改裝版。執行 python3 gui.py。"""
from routes import CORES, JOBS
from combos import COMBOS
from journal import Journal, MEDALS, restore
from sound import Audio
from effects import Burst, unit
from art import scenery, sprite, plate
import pygame as pg
from game import Game, Phase
from relics import offer_relics
from shop import Shop, PRICES, REFRESH, LIMIT
from cards import get_card_name, get_card_points
from tutorial import Tutorial

INK, PANEL, TEXT, MUTED = "#10191e", "#203039", "#f3efdb", "#adc1c2"
GOLD, MINT = "#ffb553", "#72e1b9"
COLORS = dict(gear=GOLD, wire="#78cbfb", battery=MINT, chip="#c6a3ff")


class Workshop:
    def __init__(self):
        pg.init()
        self.audio = Audio()
        self.screen = pg.display.set_mode((1000, 640))
        pg.display.set_caption("廢土零件行  /  WORKSHOP C10")
        self.fonts = {}
        self.path = pg.font.match_font("pingfangtc,pingfanghk,heititc,microsoftjhenghei,notosanscjktc,wenquanyizenhei")
        if not self.path:
            from pathlib import Path
            for name in ("PingFang.ttc", "STHeiti Light.ttc"):
                p = Path("/System/Library/Fonts") / name
                if p.exists():
                    self.path = str(p)
                    break
        self.book = Journal()
        self.page = "home"
        self.guide = False
        self.reset()

    def reset(self):
        self.burst = None
        self.g = Game()
        self.bench = False
        self.source = None
        self.shop = Shop(self.g)
        self.started = False
        self.pending_sale = None
        self.options = offer_relics()
        self.selected = []
        self.message = ""
        self.gain = 0
        self.when = -1000
        self.lift = [0.0] * 12
        self.tutorial: Tutorial | None = None

    def label(self, s, x, y, size=20, color=TEXT, center=False):
        if size not in self.fonts:
            self.fonts[size] = pg.font.Font(self.path, size)
        image = self.fonts[size].render(str(s), True, color)
        rect = image.get_rect()
        if center:
            rect.center = (x, y)
        else:
            rect.midleft = (x, y)
        self.screen.blit(image, rect)

    def button(self, rect, title, action, color=GOLD):
        r = pg.Rect(rect)
        pg.draw.rect(self.screen, "#060e12", r.move(0,4),0,8)
        pg.draw.rect(self.screen, TEXT if r.collidepoint(self.mouse) else color, r, 0, 8)
        self.label(title, *r.center, 21, INK, True)
        self.targets.append((r, action))

    def show_guide(self):
        self.label("組合手冊",90,133,30,GOLD)
        self.label("出 1～4 張，符合多個組合時只取最高加分。",345,134,19,TEXT)
        for i,(name,need,bonus) in enumerate(COMBOS):
            y = 195+i*42
            if i % 2 == 0:
                pg.draw.rect(self.screen,PANEL,(84,y-19,832,38),border_radius=5)
            parts = "  +  ".join(get_card_name(k)+(f" ×{v}" if v>1 else "") for k,v in need.items())
            self.label(name,104,y,19,TEXT)
            self.label(parts,320,y,18,MUTED)
            self.label(f"+{bonus}",809,y,20,MINT)
        self.label("（牌面合計 ＋ 組合加分 × 組合倍率）× 得分倍率，加裝備分後乘路線倍率，再加委託。",500,539,17,TEXT,True)
        self.button((350,570,300,48),"返回  H / Esc",("guide",None),MINT)

    def menu(self):
        d = self.book.data
        run = d['run']
        if self.page == 'records':
            self.label("最近五局",75,153,26,GOLD)
            self.label(f"已結算 {d['count']} 局    勝利 {d['wins']} 局",75,202,19)
            for i,(date,result,n,points) in enumerate(d['history']):
                self.label(f"{date}    {result}    {n}/9 關    {points} 分",75,258+i*48,18)
            if not d['history']:
                self.label("完成對局後，這裡會留下紀錄。",75,258,18,MUTED)
            self.label(f"成就   {len(d['medals'])} / {len(MEDALS)}",522,153,26,GOLD)
            for i,(title,desc) in enumerate(MEDALS):
                self.label(title,522,211+i*48,19,MINT if i in d['medals'] else MUTED)
                self.label(desc,650,211+i*48,17,TEXT)
                self.label("達成" if i in d['medals'] else "未達成",875,211+i*48,16,MINT if i in d['medals'] else MUTED)
            self.button((330,533,340,55),"回主選單",("home",None))
        elif self.page == 'confirm':
            self.label("開始新局會取代目前的續玩進度",500,220,30,TEXT,True)
            self.label("已解鎖成就與歷史紀錄會保留",500,277,20,MUTED,True)
            self.button((170,365,300,60),"取消",("home",None),MINT)
            self.button((530,365,300,60),"開始新局",("fresh",None))
        else:
            self.label("廢土零件行",500,172,49,TEXT,True)
            self.label(f"最高分  {d['best']}     /     成就  {len(d['medals'])} of 6",500,238,20,GOLD,True)
            if run:
                stage = '商店' if run['market']['is_open'] else '選擇升級' if run['phase']=='upgrade' else '維修中'
                self.button((275,287,450,61),f"繼續遊戲   ·   第 {run['state']['level_index']+1} 關   {stage}",("resume",None),MINT)
            self.button((275,366,450,61),"開始新局",("new",None))
            self.button((275,445,450,61),"遊玩紀錄與成就",("records",None),MUTED)
            self.button((275,524,450,61),"新手教學",("tutorial_menu",None),GOLD)
            self.label("開局選好工具後自動存檔    /    Esc 回主選單",500,591,18,MUTED,True)

    def act(self, action):
        kind,_ = action
        if kind == "guide":
            if not self.burst:
                self.guide = not self.guide
                self.targets = []
            return
        if kind in ('home','records'):
            self.audio.queue.clear()
            self.burst = None
            self.page = kind
            self.targets = []
            return
        if kind == 'new' and self.book.data['run']:
            self.page = 'confirm'
            return
        if kind in ('new','fresh','resume'):
            self.reset()
            self.page = 'game'
            if kind == 'resume':
                self.g,self.shop,self.selected = restore(self.book.data['run'])
                self.started = True
            elif kind in ('new', 'fresh'):
                # 若從未勝利（count == 0）則自動彈出教學
                if self.book.data['count'] == 0:
                    self.tutorial = Tutorial(self)
            return
        if kind == 'tutorial_menu':
            self.reset()
            self.page = 'game'
            self.tutorial = Tutorial(self)
            return
        self.action(action)
        if self.started:
            self.book.update(self)

    def action(self, action):
        kind, value = action
        g = self.g
        if kind == "core":
            g.core=value
            g.recipe=CORES[value][2].copy()
            g.start_level()
        elif kind == "tool":
            g.equipment.append(self.options[value])
            self.started = True
        elif kind == "restart":
            self.reset()
        elif kind == "upgrade":
            self.shop.enter()
            g.choose_upgrade(value)
            self.message = ""
            self.gain = 0
        elif self.shop.is_open:
            try:
                if kind == "bench":
                    self.bench=not self.bench
                    self.message=""
                    self.source=None
                elif kind == "source":
                    if not g.forged:
                        self.source=value
                        self.message="選擇想增加的種類"
                elif kind == "forge":
                    self.shop.forge(self.source,value)
                    self.source=None
                    self.audio.play("coin")
                    self.message="改裝完成，牌組已更新"
                elif kind == "rush" and g.level_index<8:
                    g.rush=not g.rush
                    self.message="已接加急單" if g.rush else "已回復一般訂單"
                elif kind == "next":
                    self.shop.is_open = False
                    self.shop.stock = []
                    self.message = ""
                elif kind == "refresh":
                    self.shop.refresh()
                    self.message = "已更換商品"
                elif kind == "buy":
                    self.shop.buy(value)
                    self.audio.play("coin")
                    self.message = "已裝備 " + value.name
                elif kind == "sell":
                    if self.pending_sale != value:
                        self.pending_sale = value
                        self.message = "再點一次確認出售 " + value.name
                        return
                    self.shop.sell(value)
                    self.audio.play("coin")
                    self.message = "已出售 " + value.name
                self.pending_sale = None
            except ValueError as error:
                self.message = str(error)
        elif kind == "card":
            if value in self.selected:
                self.selected.remove(value)
            elif len(self.selected) < 4:
                self.selected.append(value)
            else:
                self.message = "最多選四張，點已選的牌可取消"
        else:
            try:
                effect = Burst(self, kind == "play")
                if kind == "play":
                    result = g.play(self.selected)
                    effect.cleared = result.cleared
                    effect.won = g.phase == Phase.WON
                    self.gain = result.score
                    self.message = f"{result.combo_name}   +{result.score} 分"
                else:
                    g.swap(self.selected)
                    self.message = f"換了 {len(self.selected)} 張牌"
                    self.gain = 0
            except ValueError as error:
                self.message = str(error)
                return
            self.audio.start(effect, g.phase == Phase.LOST)
            self.burst = effect
            self.selected.clear()
            self.when = pg.time.get_ticks()
            self.lift = [0.0]*12

    def machine(self):
        g=self.g
        self.label("改裝台",45,127,28,GOLD)
        self.label(f"持有 {self.shop.coins} 金幣",735,127,21,MINT)
        self.label(f"{CORES[g.core][0]}   /   {CORES[g.core][1]}",45,175,20)
        self.label(f"下一關委託：{JOBS[g.job][0]}   ·   首次 +120 分",45,216,18,MUTED)
        self.label("花 3 金幣，把三張零件改成另一種，本局持續生效。每站限一次。",45,265,19)
        for i,k in enumerate(g.recipe):
            self.button((45+230*i,300,216,54),f"{get_card_name(k)}  × {g.recipe[k]}",("source",k),GOLD if self.source==k else MUTED)
            if self.source and k!=self.source:
                self.button((45+230*i,374,216,50),"改成"+get_card_name(k),("forge",k),MINT)
        self.label(self.message or ("本站已完成改裝" if g.forged else "先選擇要減少的零件"),500,460,19,GOLD,True)
        if g.level_index < 8:
            self.button((45,495,490,56),("取消加急" if g.rush else "接加急單")+"   目標 +25% / 過關 +6 枚",("rush",None))
        else:
            self.label("最終訂單無加急",45,522,20,MUTED)
        self.label(f"下關目標   {g.level_target} 分",45,590,21,TEXT)
        self.button((660,540,290,62),"返回商店",("bench",None),MINT)

    def draw_shop(self):
        if self.bench:
            self.machine()
            return
        shop = self.shop
        self.label(f"零件商店   /   過關收入 +{shop.reward}",45,120,24)
        self.label(f"持有 {shop.coins} 金幣",750,120,24,GOLD)
        self.label("收入含剩餘次數、委託與加急獎金",45,160,17,MUTED)
        g = self.g
        self.label(f"下關 {g.level_target} 分  {g.rule or g.level_name}",480,160,17,GOLD)
        for i,item in enumerate(shop.stock):
            x = 45+310*i
            plate(self.screen,(x,192,290,172),COLORS[item.icon])
            self.screen.blit(sprite(item.name,COLORS[item.icon],48),(x+22,200))
            self.label(item.name,x+161,223,23,TEXT,True)
            self.label(item.description,x+145,263,18,MUTED,True)
            price = PRICES[item.name]
            self.button((x+15,294,260,52),f"購買   {price} 金幣",("buy",item),
                        GOLD if shop.coins >= price else MUTED)
        if not shop.stock:
            self.label("已售完，刷新可補貨",500,270,20,MUTED,True)
        self.label(f"已裝備 {len(self.g.equipment)}/{LIMIT}    點兩次出售，售價為原價一半取整",45,396,17,MUTED)
        for i,item in enumerate(self.g.equipment):
            x = 45+184*i
            r = pg.Rect(x,422,174,54)
            self.button(r,f"{item.name} +{PRICES[item.name]//2}",("sell",item),
                        GOLD if self.pending_sale == item else MINT)
            if r.collidepoint(self.mouse):
                self.label(item.description,500,496,16,TEXT,True)
        self.label(self.message,500,523,17,GOLD,True)
        self.button((45,553,265,56),f"刷新   {REFRESH} 金幣",("refresh",None),MUTED)
        self.button((325,553,280,56),"改裝台 / 加急",("bench",None),GOLD)
        self.button((620,553,335,56),f"進入第 {self.g.level_index+1} 關",("next",None))

    def draw(self):
        self.targets = []
        self.mouse = pg.mouse.get_pos()
        mode = "shop" if self.shop.is_open else "boss" if self.g.rule else "field"
        self.screen.blit(scenery(mode),(0,0))
        g = self.g
        pg.draw.rect(self.screen, INK, (313,48,374,31),border_radius=6)
        self.label(self.audio.status(),500,63,16,TEXT,True)
        self.label("廢土零件行",44,46,31)
        if self.guide:
            self.show_guide()
            return
        if not self.burst:
            self.button((810,21,170,44),"組合手冊  H",("guide",None),GOLD)

        pg.draw.line(self.screen,PANEL,(44,84),(956,84),2)
        if self.book.warning:
            self.label(self.book.warning,500,626,15,GOLD,True)
        if self.page != 'game':
            self.menu()
            return
        if not self.started:
            self.label("01    選擇工坊路線",45,121,21,GOLD)
            for i,(title,desc,recipe) in enumerate(CORES):
                self.button((45+i*230,150,216,49),("● " if g.core==i else "")+title,("core",i),MINT if g.core==i else MUTED)
            self.label(CORES[g.core][1],46,229,18,TEXT)
            self.label("  ".join(f"{get_card_name(k)} {n}" for k,n in g.recipe.items()),545,229,17,MUTED)
            self.label("02    點擊下方工具開始",45,264,18,GOLD)
            for i,(name,desc,card,_) in enumerate(self.options):
                x = 45+i*310
                plate(self.screen,(x,285,290,236),COLORS[card])
                self.screen.blit(sprite(name,COLORS[card],72),(x+109,306))
                self.label(desc,x+145,399,18,TEXT,True)
                self.button((x+18,440,254,60),name,("tool",i),COLORS[card])
            # 教學覆蓋層
            if self.tutorial:
                self.tutorial.draw(self.screen)
            return
        if self.shop.is_open:
            self.draw_shop()
            return
        ms = pg.time.get_ticks()-self.when
        if self.burst:
            self.audio.tick(ms)
        if self.burst and ms >= self.burst.duration:
            self.burst = None
        t = unit((ms-460)/(450+110*len(self.burst.bonuses))) if self.burst else 1
        score = g.level_score-round(self.gain*(1-t)**3)
        tag = "BOSS" if g.rule else "訂單"
        self.label(f"{tag} {g.level_index+1}/9   {g.level_name}",45,128,24)
        if g.rule:
            self.label(g.rule,372,128,18,GOLD)
        self.label(f"{score} / {g.level_target}",740,128,30,MINT)
        pg.draw.rect(self.screen,PANEL,(45,159,910,10))
        pg.draw.rect(self.screen,MINT,(45,159,int(910*min(1,score/g.level_target)),10))
        self.label(f"金幣 {self.shop.coins}   裝備 {len(g.equipment)}/{LIMIT}",45,204,18,GOLD)
        for i,item in enumerate(g.equipment):
            box = pg.Rect(203+i*99,175,96,45)
            hover = box.collidepoint(self.mouse)
            self.screen.blit(sprite(item.name,COLORS[item.icon],24),(box.x+36,175))
            self.label(item.name,box.centerx,209,15,MINT if hover else TEXT,True)
            if hover and not self.burst:
                self.label(item.description,500,292,17,MINT,True)
        self.label(f"出牌 {g.plays_left} 次     換牌 {g.swaps_left} 次",710,204,19)
        if self.burst:
            self.burst.paint(self,ms)
            return
        if g.phase == Phase.PLAYING:
            info = ["三同 ×1.6","少量 ×2.1",f"連段 {g.chain}/3",f"儲能 {g.charge}"][g.core]
            self.label(CORES[g.core][0]+" · "+info,43,286,15,MINT)
            job = "委託完成" if g.claimed else JOBS[g.job][0]+" +120"
            self.label(job,840,286,15,GOLD,True)
        notice = self.message
        if g.phase == Phase.PLAYING and any(r.name == "串接匯流排" for r in g.equipment):
            if g.last_first and t == 1:
                if not self.selected:
                    notice += f"    下手先點{get_card_name(g.last_first)}可加 95 分"
        self.label(notice,500,264-int(12*t),23,GOLD,True)
        if t == 1 and g.phase == Phase.CHOOSE_UPGRADE:
            self.label("訂單完成！選擇升級後進入商店",500,320,25,TEXT,True)
            for i,u in enumerate(g.upgrade_options):
                self.button((140,365+78*i,720,60),u.name+"     "+u.description,("upgrade",u.key),MINT)
            return
        if t == 1 and g.phase in (Phase.WON,Phase.LOST):
            s = g.summary()
            self.label(f"本局{s['result']}    完成 {s['levels_cleared']} 關    總分 {s['total_score']}",500,345,30,TEXT,True)
            self.label("升級  "+("、".join(s["upgrades"]) or "無"),500,409,16,MUTED,True)
            self.button((350,490,300,64),"再玩一局",("restart",None))
            return
        for i,card in enumerate(g.hand):
            x = 500-len(g.hand)*51+102*i+4
            chosen = i in self.selected
            hover = pg.Rect(x,327,94,174).collidepoint(self.mouse)
            goal = 26 if chosen else 9 if hover else 0
            self.lift[i] += (goal-self.lift[i])*0.25
            y = 353-round(self.lift[i])+int(30*(1-t)**3)
            r = pg.Rect(x,y,94,148)
            c = COLORS[card]
            plate(self.screen,r,c,chosen)
            self.screen.blit(sprite(card,c,60),(x+17,y+11))
            if chosen:
                pg.draw.circle(self.screen,c,(x+9,y+10),11)
                self.label(self.selected.index(i)+1,x+9,y+10,15,INK,True)
            self.label(get_card_name(card),x+47,y+89,21,TEXT,True)
            points = get_card_points(card,g.bonuses)
            self.label(f"{points} 分",x+47,y+121,18,c,True)
            if t == 1:
                self.targets.append((r,("card",i)))
        if self.selected:
            p = g.preview([g.hand[i] for i in self.selected])
            if p["blocked"]:
                self.label("上手已用過此組合，請改選",46,568,21,GOLD)
                self.button((548,537,184,62),"換牌",("swap",None),MUTED)
                return
            self.label(f"{p['combo_name']}  ·  預計 {p['total_score']} 分",46,568,22,MINT)
            self.label(f"裝備 +{p['relic_bonus']}   路線 ×{p['factor']/100:g}   委託 +{120 if p['hit'] else 0}",46,605,17,GOLD)
            self.button((548,537,184,62),"換牌",("swap",None),MUTED)
            self.button((753,537,201,62),"出牌",("play",None))
        elif t == 1:
            self.label("點選 1～4 張牌   /   委託每關限一次，過關另得 3 金幣（末關除外）",500,565,20,MUTED,True)
        # 教學覆蓋層（在最頂層繪製）
        if self.tutorial:
            self.tutorial.draw(self.screen)

    def run(self):
        clock = pg.time.Clock()
        while True:
            self.draw()
            pg.display.flip()
            for event in pg.event.get():
                # 教學層優先攔截滑鼠與鍵盤事件
                if self.tutorial and self.tutorial.handle(event):
                    continue
                if event.type == pg.KEYDOWN and (event.key == pg.K_h or (self.guide and event.key == pg.K_ESCAPE)):
                    self.act(("guide",None))
                    continue
                if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE and self.page != "home":
                    self.act(("home",None))
                    continue
                if event.type == pg.QUIT or (event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE):
                    pg.quit()
                    return
                if event.type == pg.KEYDOWN:
                    self.audio.key(event.key)
                if event.type == pg.KEYDOWN and event.key == pg.K_SPACE:
                    self.audio.queue.clear()
                    self.burst = None
                if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                    for rect,action in self.targets:
                        if rect.collidepoint(event.pos):
                            if action[0] not in ("play","swap"):
                                self.audio.play("click")
                            self.act(action)
                            self.targets = []
                            break
            clock.tick(60)


if __name__ == "__main__":
    Workshop().run()
