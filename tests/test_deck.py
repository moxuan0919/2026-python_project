"""A 的驗收測試：牌堆。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from deck import Deck


def test_full_deck():
    d = Deck()
    assert d.remaining == 40


def test_draw_and_discard():
    d = Deck()
    hand = d.draw(8)
    assert len(hand) == 8 and d.remaining == 32
    d.discard(hand)
    assert d.remaining == 32


def test_reshuffle_when_empty():
    d = Deck()
    for _ in range(5):
        d.discard(d.draw(8))
    assert len(d.draw(8)) == 8    # 抽牌堆空了要把棄牌堆洗回來


def test_reset():
    d = Deck()
    d.discard(d.draw(8))
    d.reset()
    assert d.remaining == 40
