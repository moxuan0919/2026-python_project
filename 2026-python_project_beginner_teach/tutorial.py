"""tutorial.py ─ 新手教學系統

疊加在 Workshop.draw() 之上的覆蓋層。
Workshop 在 self.tutorial 不為 None 時改由 Tutorial.draw() 接管畫面，
並在事件迴圈裡將滑鼠點擊 / 鍵盤事件轉發給 Tutorial.handle()。

教學結束或跳過後將 self.tutorial 設回 None。
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import TYPE_CHECKING
import pygame as pg

if TYPE_CHECKING:
    from gui import Workshop

INK,  PANEL = "#10191e", "#203039"
TEXT, MUTED = "#f3efdb", "#adc1c2"
GOLD, MINT  = "#ffb553", "#72e1b9"
SHADOW      = (0, 0, 0, 180)        # 半透明遮罩

# ─────────────────────────────────────────────
# 一個步驟的資料
# ─────────────────────────────────────────────
@dataclass
class Step:
    title: str
    body: list[str]                      # 多行說明文字
    highlight: tuple | None = None       # (x, y, w, h) 要框選的區域，None = 不框
    arrow: tuple | None = None           # (x, y, dx, dy) 箭頭起點與方向
    action_hint: str = ""                # 顯示在「繼續」按鈕旁的提示
    wait_for: str = ""                   # 若非空，等待特定 UI 動作才能繼續
                                         # 目前支援：
                                         #   "play"   – 玩家點下出牌
                                         #   "swap"   – 玩家點下換牌
                                         #   "select" – 玩家選了至少一張牌
                                         #   "guide"  – 玩家按了 H / 組合手冊

# ─────────────────────────────────────────────
# 完整教學腳本（全部在遊戲正式開始前的 started=False 畫面播完）
# ─────────────────────────────────────────────
STEPS: list[Step] = [
    # ── 第一頁：歡迎 ──────────────────────────
    Step(
        title="歡迎來到廢土零件行！",
        body=[
            "這份教學只需兩分鐘，帶你認識最核心的規則。",
            "按「繼續」逐步前進，或按「跳過」直接開玩。",
            "隨時都能在遊戲中按 H 查看組合手冊。",
        ],
    ),

    # ── 第二頁：牌的種類 ──────────────────────
    Step(
        title="四種零件牌",
        body=[
            "牌組由四種零件組成，分數由低到高：",
            "  齒輪 10 分　電線 15 分",
            "  電池 20 分　晶片 25 分",
            "升級後每種牌的基礎分數還可以提升。",
        ],
    ),

    # ── 第三頁：選牌與出牌 ────────────────────
    Step(
        title="選牌與出牌",
        body=[
            "每次點選 1～4 張牌，點已選的牌可取消。",
            "確認後按「出牌」，或按「換牌」將選中的牌",
            "丟回牌堆、重新抽取等量的新牌。",
            "每關的出牌次數和換牌次數是有限的，注意下方計數！",
        ],
        highlight=(44, 316, 912, 265),   # 手牌區域
        action_hint="選一張牌試試看",
    ),

    # ── 第四頁：計分公式 ──────────────────────
    Step(
        title="計分公式",
        body=[
            "每次出牌的得分計算如下：",
            "",
            "  ( 牌面合計 + 組合加分 × 組合倍率 )",
            "        × 得分倍率  → 四捨五入",
            "  + 裝備加分",
            "  再 × 路線倍率  + 委託獎勵",
            "",
            "預覽列在出牌按鈕上方，出手前先確認！",
        ],
        highlight=(44, 548, 740, 90),    # 預覽文字列
    ),

    # ── 第五頁：組合 ──────────────────────────
    Step(
        title="組合加分",
        body=[
            "同時符合多個組合時，只取分數最高的那一個。",
            "八種組合加分從 30 到 200 不等：",
            "  傳動裝置（2 齒輪）       +30",
            "  控制模組（電池+電線+晶片）+100",
            "  完整機械（四種各一）      +200",
            "按 H 開啟組合手冊，查看全部組合條件。",
        ],
    ),

    # ── 第六頁：過關目標與收入 ───────────────
    Step(
        title="過關目標與商店收入",
        body=[
            "每關有一個「目標分數」，分數達標即可過關。",
            "過關後進商店，收入 = 5 + 剩餘出牌次數 × 2",
            "                       + 剩餘換牌次數。",
            "省牌打完的收入更多，但要先想好能不能過關！",
            "完成「委託」額外 +3 金幣（詳見委託說明）。",
        ],
        highlight=(44, 108, 912, 60),    # 分數列
    ),

    # ── 第七頁：委託 ──────────────────────────
    Step(
        title="委託：每關的隱藏目標",
        body=[
            "每關開始時會隨機指定一個委託，例如：",
            "  「出三張不同種類」「只出一對」",
            "  「電池開頭、齒輪收尾」……",
            "委託成功：本次出牌額外 +120 分，且每關限一次。",
            "右下角顯示委託狀態，完成後標示「委託完成」。",
        ],
    ),

    # ── 第八頁：工坊路線 ──────────────────────
    Step(
        title="工坊路線（開局選擇）",
        body=[
            "開局要選一條路線，影響牌組配比與得分加成：",
            "  量產線   三張以上同種 × 1.6",
            "  微型工坊 只出 1～2 張 × 2.1",
            "  變速箱   連換組合每連一手 +15%，上限 +45%",
            "  蓄能爐   換牌儲能，逐次 +30%，出牌耗盡",
            "路線選定後無法更改，第一次建議先試「量產線」。",
        ],
        highlight=(44, 138, 500, 60),    # 路線按鈕列
    ),

    # ── 第九頁：裝備（工具） ──────────────────
    Step(
        title="裝備：工具與商店",
        body=[
            "開局選一件起始工具，之後可在商店購買（上限 5 件）。",
            "裝備在出牌後才計算加分，不影響組合判斷。",
            "滑鼠停在已裝備的工具圖示上，可查看說明。",
            "雙擊裝備可出售，售價為原價一半（向下取整）。",
            "金幣跨關保留，可存起來買更貴的裝備。",
        ],
    ),

    # ── 第十頁：升級 ──────────────────────────
    Step(
        title="升級：每關過關後選一個",
        body=[
            "前八關過關後，先從三個選項中選一個升級，",
            "再進商店消費，然後才進入下一關。",
            "升級永久生效，整局保留：",
            "  強化牌分　　增加出牌次數　　增加換牌次數",
            "  提升組合倍率　提升全局倍率　擴充手牌上限",
        ],
    ),

    # ── 第十一頁：特殊關規則 ──────────────────
    Step(
        title="三個特殊關卡",
        body=[
            "第 3 關（沙暴）：手牌上限減少 2 張。",
            "第 6 關（電磁干擾）：一種牌的分數歸零，",
            "   但仍可用來組合，要靈活應對。",
            "第 9 關（末日核心）：不能連續打出相同組合；",
            "   沒有組合的出法不受此限制。",
        ],
    ),

    # ── 第十二頁：加急單 ──────────────────────
    Step(
        title="加急單（選擇性挑戰）",
        body=[
            "商店的「改裝台」裡可以接加急單。",
            "接單後目標分數上升約 25%，",
            "但過關額外獲得 6 枚金幣。",
            "還可以花 3 金幣把三張零件改成另一種，",
            "讓下一關的牌組更符合你的策略。",
        ],
    ),

    # ── 第十三頁：存檔 ────────────────────────
    Step(
        title="存檔與續玩",
        body=[
            "遊戲自動存檔，開局選好工具後即開始記錄。",
            "主選單可選「繼續遊戲」接著上次進度。",
            "存檔位置：~/.wasteland_workshop/profile_c10.json",
            "每個帳號只有一個存檔欄位。",
            "音量設定不會存入存檔。",
        ],
    ),

    # ── 第十四頁：操作快捷鍵 ─────────────────
    Step(
        title="快捷鍵一覽",
        body=[
            "H　　　  開／關組合手冊",
            "空白鍵   跳過動畫",
            "M　　　  靜音切換",
            "← →  調整音樂音量",
            "↑ ↓  調整音效音量",
            "Esc　　  依序返回 / 離開",
        ],
    ),

    # ── 第十五頁：準備好了 ───────────────────
    Step(
        title="出發！",
        body=[
            "現在就從「工坊路線」和「起始工具」開始，",
            "選擇你的廢土之旅吧。",
            "",
            "小提醒：九關目標分數從 400 到 3650，",
            "升級和裝備規劃得越早，後期越輕鬆。",
            "祝你修復成功！",
        ],
        action_hint="關閉教學，開始選路線",
    ),
]


# ─────────────────────────────────────────────
# Tutorial 控制器
# ─────────────────────────────────────────────
class Tutorial:
    """覆蓋在 Workshop.draw() 上方的教學覆蓋層。"""

    def __init__(self, workshop: "Workshop"):
        self.ws = workshop
        self.step_index = 0
        self.done = False
        self._targets: list[tuple[pg.Rect, str]] = []

    # ── 外部呼叫 ──────────────────────────────

    @property
    def current(self) -> Step:
        return STEPS[self.step_index]

    def next_step(self):
        if self.step_index < len(STEPS) - 1:
            self.step_index += 1
        else:
            self.close()

    def close(self):
        self.done = True
        self.ws.tutorial = None

    def handle(self, event: pg.event.Event) -> bool:
        """回傳 True 表示事件已被教學層消費，Workshop 不要再處理。"""
        if self.done:
            return False
        if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            for rect, action in self._targets:
                if rect.collidepoint(event.pos):
                    if action == "next":
                        self.next_step()
                    elif action == "skip":
                        self.close()
                    return True
        if event.type == pg.KEYDOWN:
            if event.key in (pg.K_RETURN, pg.K_SPACE, pg.K_RIGHT):
                self.next_step()
                return True
            if event.key == pg.K_ESCAPE:
                self.close()
                return True
        return False

    # ── 繪製 ──────────────────────────────────

    def draw(self, screen: pg.Surface):
        if self.done:
            return
        self._targets = []

        step = self.current
        self._draw_overlay(screen, step)
        self._draw_panel(screen, step)

    def _draw_overlay(self, screen: pg.Surface, step: Step):
        """半透明遮罩 + 高亮框。"""
        overlay = pg.Surface(screen.get_size(), pg.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        if step.highlight:
            x, y, w, h = step.highlight
            # 把高亮區域鑿空（填透明）
            pg.draw.rect(overlay, (0, 0, 0, 0), (x, y, w, h))
            # 金色邊框
            screen.blit(overlay, (0, 0))
            pg.draw.rect(screen, GOLD, (x-2, y-2, w+4, h+4), 2, border_radius=6)
        else:
            screen.blit(overlay, (0, 0))

    def _draw_panel(self, screen: pg.Surface, step: Step):
        """教學卡片面板。"""
        pw, ph = 540, 300
        px = (screen.get_width() - pw) // 2
        py = (screen.get_height() - ph) // 2

        # 若有高亮區域且與面板重疊，把面板往下移
        if step.highlight:
            hx, hy, hw, hh = step.highlight
            if hy < py + ph and hy + hh > py:
                py = hy + hh + 20
                py = min(py, screen.get_height() - ph - 10)

        # 底色
        pg.draw.rect(screen, "#0d1f27", (px - 4, py - 4, pw + 8, ph + 8), border_radius=12)
        pg.draw.rect(screen, PANEL, (px, py, pw, ph), border_radius=10)
        pg.draw.rect(screen, GOLD, (px, py, pw, ph), 2, border_radius=10)

        # 步驟指示器
        total = len(STEPS)
        idx   = self.step_index + 1
        self._label(screen, f"{idx} / {total}", px + pw - 16, py + 18, 15, MUTED, right=True)

        # 標題
        self._label(screen, step.title, px + 24, py + 20, 23, GOLD)

        # 內文
        for i, line in enumerate(step.body):
            self._label(screen, line, px + 28, py + 64 + i * 26, 18, TEXT if line.strip() else MUTED)

        # 分隔線
        pg.draw.line(screen, PANEL, (px + 20, py + ph - 68), (px + pw - 20, py + ph - 68), 1)

        # 按鈕列
        btn_y = py + ph - 56
        # 跳過（左）
        skip_r = pg.Rect(px + 20, btn_y, 110, 42)
        self._button(screen, skip_r, "跳過教學", "skip", MUTED)

        # 繼續 / 完成（右）
        is_last = self.step_index == len(STEPS) - 1
        label   = "完成  ✓" if is_last else "繼續  →"
        next_r  = pg.Rect(px + pw - 150, btn_y, 130, 42)
        self._button(screen, next_r, label, "next", MINT if is_last else GOLD)

        # 額外提示
        if step.action_hint:
            self._label(screen, step.action_hint, px + pw // 2, btn_y + 21, 16, MUTED, center=True)

    # ── 輔助繪製方法 ──────────────────────────

    def _get_font(self, size: int) -> pg.font.Font:
        ws = self.ws
        if size not in ws.fonts:
            ws.fonts[size] = pg.font.Font(ws.path, size)
        return ws.fonts[size]

    def _label(self, screen, text, x, y, size=18, color=TEXT, center=False, right=False):
        font  = self._get_font(size)
        image = font.render(str(text), True, color)
        rect  = image.get_rect()
        if center:
            rect.center = (x, y)
        elif right:
            rect.midright = (x, y)
        else:
            rect.midleft = (x, y)
        screen.blit(image, rect)

    def _button(self, screen, rect: pg.Rect, title: str, action: str, color=GOLD):
        mouse = pg.mouse.get_pos()
        hover = rect.collidepoint(mouse)
        pg.draw.rect(screen, "#060e12", rect.move(0, 3), 0, 8)
        pg.draw.rect(screen, TEXT if hover else color, rect, 0, 8)
        self._label(screen, title, rect.centerx, rect.centery, 18, INK, center=True)
        self._targets.append((rect, action))
