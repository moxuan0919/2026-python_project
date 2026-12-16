from collections import Counter
from decimal import Decimal, ROUND_HALF_UP

from cards import PlayerStats, get_card_points, is_valid_card

COMBOS = [
    ("傳動裝置", {"gear": 2}, 30),
    ("線路系統", {"wire": 2}, 40),
    ("儲能裝置", {"battery": 2}, 50),
    ("運算核心", {"chip": 2}, 60),
    ("電力模組", {"battery": 1, "wire": 1}, 40),
    ("控制模組", {"battery": 1, "wire": 1, "chip": 1}, 100),
    ("重型引擎", {"gear": 2, "battery": 1}, 120),
    ("完整機械", {"gear": 1, "wire": 1,
                  "battery": 1, "chip": 1}, 200)
]


def validate_cards(cards):
    if not isinstance(cards, (list, tuple)) or not 1 <= len(cards) <= 4:
        raise ValueError("每次必須打出1至4張卡牌")

    for card in cards:
        if not isinstance(card, str) or not is_valid_card(card):
            raise ValueError("無效的卡牌")


def detect_combo(cards):
    validate_cards(cards)

    card_counts = Counter(cards)

    best_name = "無組合"
    best_bonus = 0

    for name, requirements, bonus in COMBOS:

        if all(card_counts[card] >= count
               for card, count in requirements.items()):

            if bonus > best_bonus:
                best_name = name
                best_bonus = bonus

    return best_name, best_bonus


def calculate_base_score(cards, card_bonuses=None):
    validate_cards(cards)

    return sum(
        get_card_points(card, card_bonuses)
        for card in cards
    )


def calculate_score(cards, card_bonuses=None,
                    combo_multiplier=1.0,
                    score_multiplier=1.0):

    base_score = calculate_base_score(cards, card_bonuses)

    combo_name, combo_bonus = detect_combo(cards)

    # 只在最後四捨五入，避免浮點數影響小數點後的判斷。
    bonus = Decimal(combo_bonus) * Decimal(str(combo_multiplier))
    total = (base_score + bonus) * Decimal(str(score_multiplier))
    total_score = int(total.to_integral_value(rounding=ROUND_HALF_UP))

    return {
        "combo_name": combo_name,
        "base_score": base_score,
        "combo_bonus": float(bonus),
        "score_multiplier": score_multiplier,
        "total_score": total_score
    }


def score_play(cards, stats: PlayerStats) -> dict:
    """供 Game.play 呼叫，依玩家已取得的升級計分，不修改玩家狀態。"""
    return calculate_score(
        cards,
        card_bonuses=stats.card_bonuses,
        combo_multiplier=stats.combo_rate,
        score_multiplier=stats.multiplier,
    )