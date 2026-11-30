"""game.py ─ 遊戲主流程（UI 只透過這個類別操作遊戲）

【負責】B（遊戲流程）
C 只呼叫 Game 的公開方法與屬性，不要直接碰 Deck / combos。
"""
from dataclasses import dataclass, field
from enum import Enum

from cards import Card, PlayerStats
from combos import evaluate_combo, calculate_score
from deck import Deck
from upgrades import ALL_UPGRADES, offer_upgrades, apply_upgrade

# (訂單名稱, 目標分數)
LEVELS = [
    ("修復發電機", 300),
    ("修復廢土機器人", 600),
    ("修復能源核心", 1000),
]


class Phase(Enum):
    PLAYING = "playing"            # 關卡進行中，等玩家出牌／換牌
    CHOOSE_UPGRADE = "upgrade"     # 剛過關，等玩家選升級
    WON = "won"                    # 三關全過
    LOST = "lost"                  # 出牌次數用完且未達標


@dataclass
class PlayResult:
    """play() 的回傳值，給 UI 顯示用。"""
    cards: list                    # 這次出的牌
    combo_name: str                # 組合名稱（"無" 代表沒組合）
    score: int                     # 這次得分
    level_score: int               # 本關累積分數
    cleared: bool                  # 是否過關
    phase: Phase                   # 出牌後的遊戲階段


class Game:
    def __init__(self):
        self.stats = PlayerStats()
        self.deck = Deck()
        self.hand: list = []
        self.level_index = 0            # 0~2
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
        return LEVELS[self.level_index][1]

    # ── 給 UI 呼叫的操作 ─────────────────────────
    def start_level(self) -> None:
        """開始當前關卡：分數歸零、恢復次數（讀 stats）、重新洗牌、抽滿手牌。"""
        self.level_score = 0
        self.plays_left = self.stats.play_limit
        self.swaps_left = self.stats.swap_limit
        self.upgrade_options = []
        self.deck.reset()
        self.hand = self.deck.draw(self.stats.hand_size)
        self.phase = Phase.PLAYING

    def _check_indices(self, indices: list) -> None:
        """檢查選的牌位置是否合法，不合法就 raise ValueError。"""
        if self.phase != Phase.PLAYING:
            raise ValueError("現在不是出牌階段")
        if not 1 <= len(indices) <= 4:
            raise ValueError("要選 1~4 張牌")
        if len(set(indices)) != len(indices):
            raise ValueError("不可重複選同一張牌")
        if any(i < 0 or i >= len(self.hand) for i in indices):
            raise ValueError("牌的位置超出手牌範圍")

    def _take(self, indices: list) -> list:
        """把 indices 位置的牌從手牌拿出來並回傳。"""
        chosen = [self.hand[i] for i in indices]
        self.hand = [c for i, c in enumerate(self.hand) if i not in indices]
        return chosen

    def play(self, indices: list) -> PlayResult:
        """出牌。indices 是手牌的位置（1~4 張，不可重複、不可越界，否則 raise ValueError）。
        流程：算分 → 累加 → 扣出牌次數 → 棄牌補牌 → 判定過關／失敗／下一步。"""
        self._check_indices(indices)
        chosen = self._take(indices)

        combo_name, _ = evaluate_combo(chosen)
        score = calculate_score(chosen, self.stats)
        self.level_score += score
        self.total_score += score
        self.plays_left -= 1

        self.deck.discard(chosen)
        self.hand += self.deck.draw(self.stats.hand_size - len(self.hand))

        cleared = self.level_score >= self.level_target
        if cleared:
            if self.level_index == len(LEVELS) - 1:
                self.phase = Phase.WON
            else:
                self.phase = Phase.CHOOSE_UPGRADE
                self.upgrade_options = offer_upgrades(self.stats.upgrades)
        elif self.plays_left == 0:
            self.phase = Phase.LOST

        return PlayResult(chosen, combo_name, score,
                          self.level_score, cleared, self.phase)

    def swap(self, indices: list) -> None:
        """換牌（1~4 張）。不得分、不扣出牌次數，扣一次換牌機會。
        沒有換牌機會時 raise ValueError。"""
        self._check_indices(indices)
        if self.swaps_left <= 0:
            raise ValueError("沒有換牌機會了")
        chosen = self._take(indices)
        self.hand += self.deck.draw(len(chosen))   # 先抽新的
        self.deck.discard(chosen)                  # 再丟舊的，避免馬上抽回來
        self.swaps_left -= 1

    def choose_upgrade(self, key: str) -> None:
        """選擇升級（key 必須在 upgrade_options 內），然後進入下一關。"""
        if self.phase != Phase.CHOOSE_UPGRADE:
            raise ValueError("現在不是選升級的階段")
        if key not in [u.key for u in self.upgrade_options]:
            raise ValueError("這個升級不在選項內")
        apply_upgrade(self.stats, key)
        self.level_index += 1
        self.start_level()

    def restart(self) -> None:
        """重新開始整局。"""
        self.stats = PlayerStats()
        self.deck = Deck()
        self.level_index = 0
        self.total_score = 0
        self.start_level()

    def summary(self) -> dict:
        """結算資料：{"result": "勝利"/"失敗", "levels_cleared": int,
        "total_score": int, "upgrades": [升級名稱, ...]}"""
        names = {u.key: u.name for u in ALL_UPGRADES}
        won = self.phase == Phase.WON
        return {
            "result": "勝利" if won else "失敗",
            "levels_cleared": len(LEVELS) if won else self.level_index,
            "total_score": self.total_score,
            "upgrades": [names[k] for k in self.stats.upgrades],
        }