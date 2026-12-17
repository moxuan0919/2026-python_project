"""廢土零件行 C 版改裝版。執行 python3 gui.py。"""
from mentor import Mentor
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

INK, PANEL, TEXT, MUTED = "#10191e", "#203039", "#f3efdb", "#adc1c2"
GOLD, MINT = "#ffb553", "#72e1b9"
COLORS = dict(gear=GOLD, wire="#78cbfb", battery=MINT, chip="#c6a3ff")


EVENTS = {
    "廢棄發電站": [("先鋒","第一手 +220 分"),("尾盤","最後一次出牌機會 +340 分")],
    "流浪商隊": [("補給","每剩一次換牌多加 35 分"),("拆解","少兩次換牌，每手多加 110 分")],
    "地下工坊": [("精工","每手出 1～2 張 +95 分"),("重工","每手出滿四張 +65 分")],
}


class Workshop:
    def __init__(self):
        pg.init()
        self.audio = Audio()
        self.screen = pg.display.set_mode((1000, 640), pg.RESIZABLE | pg.SCALED)
        pg.display.set_caption("廢土零件行  /  WORKSHOP C12")
        self.canvas = self.screen
        self.fullscreen = False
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
        self.panel=None
        self.demo=False
        self.fast=False
        self.lb_sort = 'score'   # 排行榜預設排序方式
        a=self.audio
        a.music,a.fx,a.mute,self.fast=self.book.data.get("settings",[6,9,False,False])
        a.volume()
        self.page = "home"
        self.guide = False
        self.reset()

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        pg.display.toggle_fullscreen()
        self.canvas = self.screen

    def reset(self):
        self.mentor=None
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

    def label(self, s, x, y, size=20, color=TEXT, center=False):
        if size not in self.fonts:
            self.fonts[size] = pg.font.Font(self.path, size)
        image = self.fonts[size].render(str(s), True, color)
        rect = image.get_rect()
        if center:
            rect.center = (x, y)
        else:
            rect.midleft = (x, y)
        self.canvas.blit(image, rect)

    def button(self, rect, title, action, color=GOLD):
        r = pg.Rect(rect)
        pg.draw.rect(self.canvas, "#060e12", r.move(0,4),0,8)
        pg.draw.rect(self.canvas, TEXT if r.collidepoint(self.mouse) else color, r, 0, 8)
        self.label(title, *r.center, 21, INK, True)
        self.targets.append((r, action))

    def show_guide(self):
        self.label("組合手冊",90,133,30,GOLD)
        self.label("出 1～4 張，符合多個組合時只取最高加分。",345,134,19,TEXT)
        for i,(name,need,bonus) in enumerate(COMBOS):
            y = 195+i*42
            if i % 2 == 0:
                pg.draw.rect(self.canvas,PANEL,(84,y-19,832,38),border_radius=5)
            parts = "  +  ".join(get_card_name(k)+(f" ×{v}" if v>1 else "") for k,v in need.items())
            self.label(name,104,y,19,TEXT)
            self.label(parts,320,y,18,MUTED)
            self.label(f"+{bonus}",809,y,20,MINT)
        self.label("（牌面合計 ＋ 組合加分 × 組合倍率）× 得分倍率，加裝備分後乘路線倍率，再加委託。",500,539,17,TEXT,True)
        self.button((350,570,300,48),"返回  H / Esc",("guide",None),MINT)

    def save_settings(self):
        a=self.audio
        self.book.data["settings"]=[a.music,a.fx,a.mute,self.fast]
        self.book.write()

    def overlay(self):
        a=self.audio
        if self.panel=="settings":
            self.label("遊戲設定",80,130,32,GOLD)
            for i,(title,v) in enumerate([("背景音樂",a.music),("操作音效",a.fx)]):
                y=202+80*i
                self.label(title,84,y,22)
                self.button((270,y-23,56,46),"−",("volume",(i,-1)),MUTED)
                for k in range(10):
                    self.canvas.fill(MINT if k<v else PANEL,(350+34*k,y-11,28,22))
                self.button((707,y-23,56,46),"+",("volume",(i,1)),MINT)
                self.label(f"{v*10}%",808,y,21,TEXT)
            self.button((80,337,250,54),"解除靜音" if a.mute else "全部靜音",("mute",None))
            self.button((370,337,250,54),"試聽過關音效",("listen",None),MINT)
            self.button((660,337,250,54),"動畫：快速" if self.fast else "動畫：一般",("speed",None),MUTED)
            self.label("設定自動保留。左右調音樂，上下調音效，M 靜音。" if a.ready else "無聲模式，請確認 audio_c7 資料夾和音訊裝置。",500,440,18,TEXT,True)
            self.label("正式進度與試玩分開。Esc 只會返回，關閉視窗才離開。",500,491,18,MUTED,True)
        elif self.panel=="shophelp":
            self.label("金幣要花在哪裡？",75,144,30,GOLD)
            for i,(title,body) in enumerate([
                ("買工具","看上方三件商品，點價格就會裝備。最多五件，效果能疊加。"),
                ("換商品","刷新花 2 枚。下方是已裝備的工具，連點同一件兩次可半價出售。"),
                ("改裝台","想多抽齒輪？先點要減少的電線，再按「改成齒輪」。"),
                ("改牌成本","花 3 枚把三張電線換成齒輪，本局後續都生效。每站一次，原種類至少留兩張。"),
                ("接加急","下關目標提高約 25%，成功多拿 6 枚。離開前可取消，最終關不開放。"),
                ("保留金幣","不買也可以。點右下角進下一關，剩下的錢下次再用。")]):
                self.label(title,75,210+54*i,20,MINT)
                self.label(body,201,210+54*i,17)
        elif self.panel=="tools":
            self.label("應急工具  /  每關只能選一次",500,148,28,GOLD,True)
            for i,(key,title,info) in enumerate([
                ("copy","仿製","先選兩張不同的牌，把最後一張改成第一張的種類，限本關。"),
                ("draw","留牌重抽","保留選中的牌，其他全部重抽。沒選就全換，不扣換牌次數。"),
                ("boost","強制增壓","下一次出牌額外加 180 分。換牌不會消耗這次加分。")]):
                y=233+96*i
                self.button((65,y-25,178,50),title,("use",key),MINT)
                self.label(info,270,y,18,TEXT)
            self.label(self.tip,500,508,18,GOLD,True)
        elif self.panel=="leave":
            self.label("離開試玩？本局不會存檔。",500,230,29,TEXT,True)
            self.button((320,320,360,58),"結束試玩，回主選單",("home",None))
        self.button((358,553,284,55),"返回   Esc",("close",None),MUTED)

    def event_screen(self):
        self.label(f"第 {self.g.level_index+1} 關前  /  {self.g.event}",500,180,31,GOLD,True)
        self.label("只能挑一項支援，效果限本關。",500,246,21,TEXT,True)
        for i,(key,desc) in enumerate(EVENTS[self.g.event]):
            self.button((170,308+i*92,660,66),key+"   ·   "+desc,("perk",key),MINT if i==0 else GOLD)
        self.label("首領限制  /  "+self.g.rule,500,540,20,MUTED,True)

    def escape(self):
        self.targets=[]
        if self.mentor and not self.panel and not self.guide:
            self.act(("lesson_exit",None))
            return
        if self.panel:
            self.panel=None
        elif self.guide:
            self.guide=False
        elif self.page=="home":
            return
        elif self.page=="game" and self.bench:
            self.bench=False
            self.source=None
            self.message=""
        elif self.page=="game" and self.demo and self.started and self.g.phase not in (Phase.WON,Phase.LOST):
            self.panel="leave"
        else:
            self.act(("home",None))

    def menu(self):
        d = self.book.data
        run = d['run']
        if self.page == 'leaderboard':
            self.draw_leaderboard()
            return
        if self.page == 'records':
            self.label("最近紀錄",75,153,26,GOLD)
            self.label(f"已結算 {d['count']} 局    勝利 {d['wins']} 局",75,202,19)
            history = d.get('history', [])
            for i, row in enumerate(history[:8]):
                date, result, n, score = row[0], row[1], row[2], row[3]
                sec = row[4] if len(row) > 4 else 0
                dur = Journal.fmt_duration(sec) if sec else "--:--"
                self.label(f"{date}    {result}    {n}/9 關    {score} 分    {dur}", 75, 258+i*40, 17)
            if not history:
                self.label("完成對局後，這裡會留下紀錄。",75,258,18,MUTED)
            self.label(f"成就   {len(d['medals'])} / {len(MEDALS)}",522,153,26,GOLD)
            for i,(title,desc) in enumerate(MEDALS):
                self.label(title,522,211+i*48,19,MINT if i in d['medals'] else MUTED)
                self.label(desc,650,211+i*48,17,TEXT)
                self.label("達成" if i in d['medals'] else "未達成",875,211+i*48,16,MINT if i in d['medals'] else MUTED)
            self.button((160,533,290,55),"排行榜",("leaderboard",None),MINT)
            self.button((470,533,340,55),"回主選單",("home",None))
        elif self.page == 'confirm':
            self.label("選好開局工具後，將取代目前的續玩進度",500,220,30,TEXT,True)
            self.label("已解鎖成就與歷史紀錄會保留",500,277,20,MUTED,True)
            self.button((170,365,300,60),"取消",("home",None),MINT)
            self.button((530,365,300,60),"開始新局",("fresh",None))
        else:
            # ── 標題區 ──────────────────────────────────────────
            # 半透明底板讓標題更突出
            title_bg = pg.Surface((1000, 110), pg.SRCALPHA)
            title_bg.fill((10, 25, 36, 180))
            self.canvas.blit(title_bg, (0, 86))
            self.label("廢土零件行", 500, 136, 52, TEXT, True)
            self.label("WASTELAND  WORKSHOP  C12", 500, 180, 15, MUTED, True)

            # ── 主要按鈕 ────────────────────────────────────────
            if run:
                stage = '商店' if run['market']['is_open'] else '選擇升級' if run['phase']=='upgrade' else '維修中'
                self.button((200, 220, 600, 62),
                            f"▶  繼續遊戲   第 {run['state']['level_index']+1} 關  ·  {stage}",
                            ("resume", None), MINT)
            else:
                self.button((200, 220, 600, 62),
                            "跟維修技師阿焊實習第一關",
                            ("lesson", None), MINT)

            self.button((200, 298, 600, 62), "開始新局", ("new", None), GOLD)

            # ── 次要按鈕（兩欄） ────────────────────────────────
            self.button((200, 376, 290, 52), "遊玩紀錄與成就", ("records", None), MUTED)
            self.button((510, 376, 290, 52), "排行榜", ("leaderboard", None), MUTED)
            self.button((200, 442, 290, 52), "免存檔試玩", ("demo", None), MUTED)
            if run:
                self.button((510, 442, 290, 52), "技師帶玩第一關", ("lesson", None), MINT)
            else:
                self.button((510, 442, 290, 52), "組合手冊 H", ("guide", None), MUTED)

            # ── 分隔線 + 離開 ───────────────────────────────────
            pg.draw.line(self.canvas, PANEL, (200, 510), (800, 510))
            self.button((350, 520, 300, 44), "離開遊戲", ("quit", None), MUTED)

            self.label("F11 全螢幕   ·   正式局選好工具後自動存檔",
                       500, 625, 15, MUTED, True)

    def act(self, action):
        kind, value = action
        if kind=="lesson" or (kind=="new" and not self.book.data["run"] and
                              not self.book.data.get("mentor_done") and not self.book.data["count"]):
            self.reset()
            self.page="game"
            self.started=self.demo=True
            self.mentor=Mentor(self,kind=="new")
            return
        if self.mentor and kind in ("card","play","swap","lesson_exit","lesson_next","lesson_new","lesson_continue"):
            self.mentor.accept(self,action)
            return
        if kind in ("settings","shophelp","tools"):
            self.panel=kind
            self.tip=""
            return
        if kind=="close":
            self.panel=None
            return
        if kind in ("volume","mute","speed","listen"):
            if kind=="volume":
                i,delta=action[1]
                self.audio.key(((pg.K_LEFT,pg.K_RIGHT),(pg.K_DOWN,pg.K_UP))[i][int(delta>0)])
            elif kind=="mute":
                self.audio.key(pg.K_m)
            elif kind=="speed":
                self.fast=not self.fast
            else:
                self.audio.play("clear")
            self.save_settings()
            return
        if kind=="use":
            try:
                self.g.activate(action[1],self.selected)
            except ValueError as error:
                self.tip=str(error)
                return
            if action[1]=="draw":
                self.selected.clear()
                self.lift=[0.0]*12
            self.panel=None
            self.message={"draw":"已免費重抽","boost":"下一手 +180 分","copy":"已仿製第一張零件"}[action[1]]
            self.audio.play("coin")
            if not self.demo:
                self.book.update(self)
            return
        if kind=="perk":
            key=action[1]
            if key not in dict(EVENTS.get(self.g.event,())):
                return
            self.g.perk=key
            if key=="拆解":
                self.g.swaps_left=max(0,self.g.swaps_left-2)
            self.g.event=""
            self.message=key+" 支援已啟動"
            if not self.demo:
                self.book.update(self)
            return

        if kind == "guide":
            if not self.burst:
                self.guide = not self.guide
                self.targets = []
            return
        if kind in ('home','records','leaderboard'):
            self.audio.queue.clear()
            self.burst = None
            self.panel=None
            self.demo=False
            self.page = kind
            self.targets = []
            return
        if kind == 'quit':
            pg.quit()
            raise SystemExit
        if kind == 'lb_sort':
            self.lb_sort = value   # 'score' 或 'time'
            return
        if kind == 'new' and self.book.data['run']:
            self.page = 'confirm'
            return
        if kind in ('new','fresh','resume','demo'):
            self.demo=kind=='demo'
            self.reset()
            self.page = 'game'
            if kind == 'resume':
                self.g,self.shop,self.selected = restore(self.book.data['run'])
                self.started = True
                self.book.start_timer()   # 恢復存檔，局已在進行中
            return
        self.action(action)
        if self.started and not self.demo:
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
            self.book.start_timer()   # 玩家確認開始，才啟動計時
        elif kind == "restart":
            self.reset()
            # 計時在玩家點工具後才啟動，這裡不啟動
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

    def draw_leaderboard(self):
        """排行榜頁面：依分數或依時間排序，顯示所有歷史對局。"""
        d = self.book.data
        self.label("排行榜", 75, 153, 32, GOLD)

        # 排序切換按鈕
        self.button((420, 128, 180, 42), "依分數排序",  ("lb_sort", "score"),
                    MINT if self.lb_sort == "score" else MUTED)
        self.button((618, 128, 180, 42), "依時間排序", ("lb_sort", "time"),
                    MINT if self.lb_sort == "time"  else MUTED)

        history = d.get("history", [])
        # 相容舊格式（舊 row 只有 4 欄，沒有秒數）
        rows = []
        for r in history:
            if len(r) == 5:
                rows.append(r)
            else:
                rows.append(r + [0])   # 補上 0 秒

        if self.lb_sort == "score":
            sorted_rows = sorted(rows, key=lambda r: -r[3])
            sort_label = "（分數由高到低）"
        else:
            # 時間越短越好，0 秒視為未計時排在最後
            sorted_rows = sorted(rows, key=lambda r: (r[4] == 0, r[4]))
            sort_label = "（遊玩時間由短到長）"

        self.label(sort_label, 820, 153, 17, MUTED)

        # 表頭
        hdr_y = 200
        pg.draw.rect(self.canvas, PANEL, (45, hdr_y - 14, 910, 32), border_radius=4)
        for x, text in [(60, "名次"), (145, "日期"), (305, "結果"), (410, "完成關數"),
                        (565, "總分"), (695, "遊玩時間")]:
            self.label(text, x, hdr_y, 17, MUTED)

        if not sorted_rows:
            self.label("完成對局後，這裡會留下排行。", 400, 270, 18, MUTED)
        else:
            for rank, (date, result, n, score, sec) in enumerate(sorted_rows, 1):
                y = 240 + (rank - 1) * 40
                if y > 500:
                    break
                color = GOLD if rank == 1 else (MINT if rank == 2 else TEXT)
                dur = Journal.fmt_duration(sec) if sec else "--:--"
                self.label(f"#{rank}", 65, y, 18, color)
                self.label(date, 145, y, 17, TEXT)
                self.label(result, 305, y, 17, MINT if result == "勝利" else MUTED)
                self.label(f"{n} / 9 關", 410, y, 17, TEXT)
                self.label(str(score), 565, y, 18, color)
                self.label(dur, 695, y, 17, TEXT)

        self.label(f"共 {len(rows)} 局紀錄    勝利 {d.get('wins', 0)} 局    最高分 {d.get('best', 0)}",
                   400, 548, 17, MUTED)
        self.button((330, 572, 340, 50), "回主選單", ("home", None))

    def machine(self):
        g=self.g
        self.label("改裝台",45,127,28,GOLD)
        self.label(f"持有 {self.shop.coins} 金幣",735,127,21,MINT)
        self.label(f"{CORES[g.core][0]}   /   {CORES[g.core][1]}",45,175,20)
        self.label(f"下一關委託：{JOBS[g.job][0]}   ·   首次 +120 分",45,216,18,MUTED)
        self.label("花 3 金幣改 3 張牌，每站限一次，原種類至少保留 2 張。改完本局都有效。",45,265,18)
        for i,k in enumerate(g.recipe):
            if g.forged or g.recipe[k]<5:
                self.label(f"{get_card_name(k)} × {g.recipe[k]}",153+230*i,327,19,MUTED,True)
            else:
                self.button((45+230*i,300,216,54),f"{get_card_name(k)}  × {g.recipe[k]}",("source",k),GOLD if self.source==k else MUTED)
            if self.source and k!=self.source:
                self.button((45+230*i,374,216,50),"改成"+get_card_name(k),("forge",k),MINT)
        self.label(self.message or ("本站已完成改裝" if g.forged else "先點要減少的零件，再選要增加的種類"),500,460,19,GOLD,True)
        if g.level_index < 8:
            self.button((45,495,490,56),("取消加急" if g.rush else "接加急單")+"   目標 +25% / 過關 +6 枚",("rush",None))
        else:
            self.label("最終訂單無加急",45,522,20,MUTED)
        self.label(f"下關目標   {g.level_target} 分",45,590,21,TEXT)
        self.button((660,540,290,62),"返回商店",("bench",None),MINT)

    def draw_shop(self):
        if self.bench:
            self.button((492,102,200,45),"改裝教學",("shophelp",None),MINT)
            self.machine()
            return
        shop = self.shop
        self.button((495,98,198,43),"商店怎麼用？",("shophelp",None),MINT)
        self.label(f"零件商店   /   過關收入 +{shop.reward}",45,120,24)
        self.label(f"持有 {shop.coins} 金幣",750,120,24,GOLD)
        self.label("收入含剩餘次數、委託與加急獎金",45,160,17,MUTED)
        g = self.g
        self.label(f"下關 {g.level_target} 分  {g.rule or g.level_name}",480,160,17,GOLD)
        for i,item in enumerate(shop.stock):
            x = 45+310*i
            plate(self.canvas,(x,192,290,172),COLORS[item.icon])
            self.canvas.blit(sprite(item.name,COLORS[item.icon],48),(x+22,200))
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
        self.label(self.message or "買裝備強化得分，改裝台調整抽牌比例。也可以存錢直接出發。",500,523,17,GOLD,True)
        self.button((45,553,265,56),f"刷新   {REFRESH} 金幣",("refresh",None),MUTED)
        self.button((325,553,280,56),"改裝台 / 加急",("bench",None),GOLD)
        self.button((620,553,335,56),f"進入第 {self.g.level_index+1} 關",("next",None))

    def draw(self):
        self.audio.recover()
        self.targets = []
        self.mouse = pg.mouse.get_pos()
        # 非遊戲頁面（主選單、紀錄、排行榜）一律用 field 背景，不碰 self.g 的狀態
        if self.page != 'game':
            self.canvas.blit(scenery("field"), (0, 0))
        else:
            mode = "shop" if self.shop.is_open else "boss" if self.g.rule else "field"
            self.canvas.blit(scenery(mode), (0, 0))
        g = self.g
        pg.draw.rect(self.canvas, INK, (313,48,374,31),border_radius=6)
        self.label(self.audio.status(),500,63,16,TEXT,True)
        self.label("廢土零件行",44,46,31)
        if self.panel:
            self.overlay()
            return
        if self.guide:
            self.show_guide()
            return
        if not self.burst:
            self.button((876,20,104,44),"設定",("settings",None),MINT)

        pg.draw.line(self.canvas,PANEL,(44,84),(956,84),2)
        if self.book.warning:
            self.label(self.book.warning,500,626,15,GOLD,True)
        if self.page != 'game':
            self.menu()
            return
        if self.demo:
            pg.draw.rect(self.canvas, "#101a22",(372,8,266,36),border_radius=8)
            self.label("技師實習  ·  不計排名" if self.mentor else "試玩中 · 不存檔",505,26,17,GOLD,True)
        if not self.started:
            self.label("01    選擇工坊路線",45,121,21,GOLD)
            for i,(title,desc,recipe) in enumerate(CORES):
                self.button((45+i*230,150,216,49),("● " if g.core==i else "")+title,("core",i),MINT if g.core==i else MUTED)
            self.label(CORES[g.core][1],46,229,18,TEXT)
            self.label("  ".join(f"{get_card_name(k)} {n}" for k,n in g.recipe.items()),545,229,17,MUTED)
            self.label("02    點擊下方工具開始",45,264,18,GOLD)
            for i,(name,desc,card,_) in enumerate(self.options):
                x = 45+i*310
                plate(self.canvas,(x,285,290,236),COLORS[card])
                self.canvas.blit(sprite(name,COLORS[card],72),(x+109,306))
                self.label(desc,x+145,399,18,TEXT,True)
                self.button((x+18,440,254,60),name,("tool",i),COLORS[card])
            return
        if self.shop.is_open:
            self.draw_shop()
            return
        if g.event:
            self.event_screen()
            return
        ms = (pg.time.get_ticks()-self.when)*(2 if self.fast else 1)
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
        pg.draw.rect(self.canvas,PANEL,(45,159,910,10))
        pg.draw.rect(self.canvas,MINT,(45,159,int(910*min(1,score/g.level_target)),10))
        self.label(f"金幣 {self.shop.coins}   裝備 {len(g.equipment)}/{LIMIT}",45,204,18,GOLD)
        for i,item in enumerate(g.equipment):
            box = pg.Rect(203+i*99,175,96,45)
            hover = box.collidepoint(self.mouse)
            self.canvas.blit(sprite(item.name,COLORS[item.icon],24),(box.x+36,175))
            self.label(item.name,box.centerx,209,15,MINT if hover else TEXT,True)
            if hover and not self.burst:
                self.label(item.description,500,292,17,MINT,True)
        self.label(f"出牌 {g.plays_left} 次     換牌 {g.swaps_left} 次",710,204,19)
        if self.burst:
            self.burst.paint(self,ms)
            return
        if g.phase == Phase.PLAYING and not self.mentor:
            info = ["三同 ×1.6","少量 ×2.1",f"連段 {g.chain}/3",f"儲能 {g.charge}"][g.core]
            self.label(CORES[g.core][0]+" · "+info,43,286,15,MINT)
            job = "委託完成" if g.claimed else JOBS[g.job][0]+" +120"
            self.label(job,840,286,15,GOLD,True)
            # 本局計時（右上角）
            elapsed = self.book.elapsed_seconds()
            if elapsed > 0 and not self.demo:
                self.label(Journal.fmt_duration(elapsed), 940, 128, 20, MUTED, True)
            if g.skill:
                self.button((42,228,145,42),"應急工具",("tools",None),MINT)
            if g.perk:
                self.label("支援  "+g.perk,884,248,17,GOLD,True)
        notice = self.message
        if g.phase == Phase.PLAYING and any(r.name == "串接匯流排" for r in g.equipment):
            if g.last_first and t == 1:
                if not self.selected:
                    notice += f"    下手先點{get_card_name(g.last_first)}可加 95 分"
        self.label(notice,500,264-int(12*t),18,GOLD,True)
        if self.mentor and self.mentor.step==4:
            self.mentor.paint(self)
            return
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
            plate(self.canvas,r,c,chosen)
            self.canvas.blit(sprite(card,c,60),(x+17,y+11))
            if chosen:
                pg.draw.circle(self.canvas,c,(x+9,y+10),11)
                self.label(self.selected.index(i)+1,x+9,y+10,15,INK,True)
            self.label(get_card_name(card),x+47,y+89,21,TEXT,True)
            points = get_card_points(card,g.bonuses)
            self.label(f"{points} 分",x+47,y+121,18,c,True)
            if t == 1:
                self.targets.append((r,("card",i)))
        if self.selected:
            p = g.preview([g.hand[i] for i in self.selected])
            if p["extra"] and not p["blocked"]:
                self.label(f"已含支援 / 工具 +{p['extra']}",438,568,16,MINT,True)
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

        if self.mentor:
            self.mentor.paint(self)
        elif not self.selected:
            self.label("H  組合手冊",500,607,16,GOLD,True)

    def run(self):
        clock = pg.time.Clock()
        while True:
            self.draw()
            pg.display.flip()
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    pg.quit()
                    return
                if event.type == pg.KEYDOWN:
                    if event.key == pg.K_F11:
                        self.toggle_fullscreen()
                    elif event.key == pg.K_ESCAPE:
                        self.escape()
                    elif event.key == pg.K_h and not self.panel:
                        self.act(("guide",None))
                    elif event.key == pg.K_SPACE:
                        self.audio.queue.clear()
                        self.burst = None
                    elif event.key in (pg.K_m,pg.K_UP,pg.K_DOWN,pg.K_LEFT,pg.K_RIGHT):
                        self.audio.key(event.key)
                        self.save_settings()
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
