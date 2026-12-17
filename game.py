"""game.py ─ 遊戲主流程（UI 只透過這個類別操作遊戲）

【負責】B（遊戲流程）
C 只呼叫 Game 的公開方法與屬性，不要直接碰 Deck / combos。
"""
from dataclasses import dataclass, replace
from random import choice, shuffle
from routes import CORES, TARGETS, new_order, apply
from cards import CARD_POINTS, get_card_name
from enum import Enum

from cards import PlayerStats
from deck import Deck, validate_indices
from combos import score_play
from upgrades import ALL_UPGRADES, offer_upgrades, apply_upgrade

# (訂單名稱, 目標分數)
LEVELS = list(zip([
    "修復發電機", "修復廢土機器人", "沙漠風暴", "修復機械工廠",
    "修復地下避難所", "電磁干擾", "重啟能源基地", "修復太空船", "末日核心"
], TARGETS))


class Phase(Enum):
    PLAYING = "playing"            # 關卡進行中，等玩家出牌／換牌
    CHOOSE_UPGRADE = "upgrade"     # 剛過關，等玩家選升級
    WON = "won"                    # 九關全過
    LOST = "lost"                  # 出牌次數用完且未達標


@dataclass
class PlayResult:
    """play() 的回傳值，給 UI 顯示用。"""
    cards: list                    # 這次出的牌
    combo_name: str                # 組合名稱（"無組合" 代表沒組合）
    score: int                     # 這次得分
    level_score: int               # 本關累積分數
    cleared: bool                  # 是否過關
    phase: Phase                   # 出牌後的遊戲階段


class Game:
    def __init__(self):
        self.equipment = []
        self.core = 2
        self.recipe = CORES[self.core][2].copy()
        self.stats = PlayerStats()
        self.hand: list = []
        self.level_index = 0            # 0~8
        self.level_score = 0
        self.plays_left = 0
        self.swaps_left = 0
        self.total_score = 0            # 全局累積總得分（結算畫面用）
        self.phase = Phase.PLAYING
        self.upgrade_options: list = [] # phase == CHOOSE_UPGRADE 時有值
        self.start_level()

    # ── 給 UI 讀的資訊 ───────────────────────────
    @property
    def level_name(self) -> str:
        return LEVELS[self.level_index][0]

    @property
    def level_target(self) -> int:
        return LEVELS[self.level_index][1] * (5 if self.rush else 4) // 4

    # ── 給 UI 呼叫的操作 ─────────────────────────
    def start_level(self) -> None:
        """每關重新發牌，保留整局總分與升級。"""
        self.last_first = None
        new_order(self)
        self.skill = True
        self.boost = False
        self.event = choice(["廢棄發電站","流浪商隊","地下工坊"]) if self.level_index in (2,5,8) else ""
        self.perk = ""
        self.deck = Deck()
        self.deck.draw_pile = [k for k,n in self.recipe.items() for _ in range(n)]
        shuffle(self.deck.draw_pile)
        self.last_combo = None
        self.hand_limit = self.stats.hand_limit - (2 if self.level_index == 2 else 0)
        self.jammed = choice(list(CARD_POINTS)) if self.level_index == 5 else None
        self.hand = self.deck.draw(self.hand_limit)
        self.level_score = 0
        self.plays_left = self.stats.plays_per_level
        self.swaps_left = self.stats.swaps_per_level
        self.upgrade_options = []
        self.phase = Phase.PLAYING

    def _check_selection(self, indices):
        if self.phase != Phase.PLAYING:
            raise ValueError("目前無法出牌或換牌")
        validate_indices(self.hand, indices)

    def _replace_cards(self, indices):
        self.deck.discard(self.hand, indices)
        self.deck.refill(self.hand, self.hand_limit)

    @property
    def rule(self):
        if self.level_index == 2:
            return "沙暴：手牌上限減少 2 張"
        if self.jammed:
            return f"{get_card_name(self.jammed)}牌面歸零，仍可組合"
        if self.level_index == 8:
            return "禁止連出相同組合" if not self.last_combo else f"本手禁用：{self.last_combo}"
        return ""

    @property
    def bonuses(self):
        values = self.stats.card_bonuses.copy()
        if self.jammed:
            values[self.jammed] = -CARD_POINTS[self.jammed]
        return values

    def preview(self, cards):
        """裝備分數在原本的倍率計算後加入，預覽不消耗次數。"""
        result = score_play(cards, replace(self.stats, card_bonuses=self.bonuses))
        result["blocked"] = self.level_index == 8 and result["combo_name"] == self.last_combo
        bonus = sum(item.bonus(cards, self) for item in self.equipment)
        result["relic_bonus"] = bonus
        result["total_score"] += bonus
        result = apply(self,cards,result)
        extra = 180 if self.boost else 0
        if self.perk == "尾盤" and self.plays_left == 1:
            extra += 340
        if self.perk == "先鋒" and not self.used:
            extra += 220
        if self.perk == "精工" and len(cards) <= 2:
            extra += 95
        if self.perk == "重工" and len(cards) == 4:
            extra += 65
        if self.perk == "補給":
            extra += self.swaps_left*35
        if self.perk == "拆解":
            extra += 110
        result["extra"] = extra
        result["total_score"] += extra
        return result

    def activate(self, mode, indices):
        """每關共用一次，預先驗證後才消耗。"""
        if not self.skill or self.phase != Phase.PLAYING:
            raise ValueError("本關已使用工具")
        if mode == "copy":
            self._check_selection(indices)
            if len(indices) < 2 or self.hand[indices[0]] == self.hand[indices[-1]]:
                raise ValueError("請先選兩張不同種類的牌")
            self.hand[indices[-1]] = self.hand[indices[0]]
        elif mode == "boost":
            self.boost = True
        elif mode == "draw":
            keep = set(indices)
            rest = [i for i in range(len(self.hand)) if i not in keep]
            for i in reversed(rest):
                self.deck.discard_pile.append(self.hand.pop(i))
            self.deck.refill(self.hand, self.hand_limit)
        else:
            raise ValueError("未知工具")
        self.skill = False

    def play(self, indices: list) -> PlayResult:
        self._check_selection(indices)
        cards = [self.hand[i] for i in indices]
        result = self.preview(cards)
        if result["blocked"]:
            raise ValueError("不能連續使用相同組合，請重新選牌")
        self.boost=False
        self.charge=0
        self.chain=result['chain']
        self.claimed |= result['hit']
        self.used.append(result['combo_name'])
        self.last_combo = result["combo_name"] if result["combo_name"] != "無組合" else None
        self.last_first = cards[0]
        score = result["total_score"]
        self.level_score += score
        self.total_score += score
        self.plays_left -= 1
        self._replace_cards(indices)

        # 最後一次出牌仍可過關，先檢查分數。
        cleared = self.level_score >= self.level_target
        if cleared:
            if self.level_index == len(LEVELS) - 1:
                self.phase = Phase.WON
            else:
                self.upgrade_options = offer_upgrades(self.stats.upgrades)
                self.phase = Phase.CHOOSE_UPGRADE
        elif self.plays_left == 0:
            self.phase = Phase.LOST

        return PlayResult(cards, result["combo_name"], score,
                          self.level_score, cleared, self.phase)

    def swap(self, indices: list) -> None:
        self._check_selection(indices)
        if self.swaps_left <= 0:
            raise ValueError("本關換牌次數已用完")
        self._replace_cards(indices)
        self.swaps_left -= 1
        self.charge += 1

    def choose_upgrade(self, key: str) -> None:
        if self.phase != Phase.CHOOSE_UPGRADE:
            raise ValueError("目前無法選擇升級")
        if key not in [option.key for option in self.upgrade_options]:
            raise ValueError("請選擇本次提供的升級")
        apply_upgrade(self.stats, key)
        self.level_index += 1
        self.start_level()

    def restart(self) -> None:
        self.__init__()

    def summary(self) -> dict:
        if self.phase not in (Phase.WON, Phase.LOST):
            raise ValueError("遊戲尚未結束")
        won = self.phase == Phase.WON
        names = {u.key: u.name for u in ALL_UPGRADES}
        return {
            "result": "勝利" if won else "失敗",
            "levels_cleared": len(LEVELS) if won else self.level_index,
            "total_score": self.total_score,
            "upgrades": [names[key] for key in self.stats.upgrades],
        }
