"""A 的驗收測試。全部通過 = 組合判定與計分完成。執行：pytest"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from cards import Card, PlayerStats, GEAR, WIRE, BATTERY, CHIP
from combos import evaluate_combo, calculate_score


def hand(*kinds):
    return [Card(k) for k in kinds]


def test_no_combo():
    assert evaluate_combo(hand(GEAR, WIRE)) == ("無", 0)


def test_pair_combos():
    assert evaluate_combo(hand(GEAR, GEAR)) == ("傳動裝置", 30)
    assert evaluate_combo(hand(CHIP, CHIP)) == ("運算核心", 60)


def test_highest_bonus_wins():
    # 電池+電線+晶片 同時符合電力模組(40)與控制模組(100)，取 100
    assert evaluate_combo(hand(BATTERY, WIRE, CHIP)) == ("控制模組", 100)
    assert evaluate_combo(hand(GEAR, WIRE, BATTERY, CHIP)) == ("完整機械", 200)
    assert evaluate_combo(hand(GEAR, GEAR, BATTERY)) == ("重型引擎", 120)


def test_score_from_rules_doc():
    cards = hand(BATTERY, WIRE, CHIP)
    assert calculate_score(cards, PlayerStats()) == 160            # 規則文件範例
    assert calculate_score(cards, PlayerStats(multiplier=1.2)) == 192


def test_upgraded_base_score():
    stats = PlayerStats()
    stats.base_scores[GEAR] += 10   # 強化齒輪
    assert calculate_score(hand(GEAR), stats) == 20


def test_precision_upgrade():
    stats = PlayerStats(combo_rate=1.5)   # 精密加工
    assert calculate_score(hand(GEAR, GEAR), stats) == 20 + 45
