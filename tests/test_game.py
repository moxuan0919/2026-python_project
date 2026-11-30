"""B 的驗收測試：遊戲流程。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from game import Game, Phase
from upgrades import offer_upgrades, apply_upgrade
from cards import PlayerStats


def test_new_game():
    g = Game()
    assert len(g.hand) == 8 and g.plays_left == 4 and g.swaps_left == 2
    assert g.level_target == 300 and g.level_score == 0


def test_swap_does_not_use_play():
    g = Game()
    g.swap([0, 1])
    assert g.swaps_left == 1 and g.plays_left == 4 and len(g.hand) == 8


def test_play_uses_play_and_refills():
    g = Game()
    g.play([0])
    assert g.plays_left == 3 and len(g.hand) == 8


def test_invalid_play():
    g = Game()
    with pytest.raises(ValueError):
        g.play([])                 # 至少 1 張
    with pytest.raises(ValueError):
        g.play([0, 1, 2, 3, 4])    # 最多 4 張


def test_lose_when_plays_run_out():
    g = Game()
    for _ in range(4):
        g.play([0])                # 單張基礎分不可能達 300
    assert g.phase == Phase.LOST


def test_offer_three_distinct_unowned():
    opts = offer_upgrades(["gear_up"], 3)
    keys = [o.key for o in opts]
    assert len(set(keys)) == 3 and "gear_up" not in keys


def test_apply_upgrades():
    s = PlayerStats()
    apply_upgrade(s, "extra_play")
    apply_upgrade(s, "technician")
    apply_upgrade(s, "backpack")
    assert s.play_limit == 5 and s.multiplier == pytest.approx(1.2) and s.hand_size == 9
    assert s.upgrades == ["extra_play", "technician", "backpack"]
