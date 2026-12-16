"""關間商店。金幣與裝備保留至這局結束。"""
import random
from relics import RELICS

LIMIT = 5
REFRESH = 2
PRICES = dict(zip([r.name for r in RELICS],
                  [5, 5, 4, 7, 5, 6, 8, 7, 6, 6, 5, 6, 5, 6, 5, 6, 5, 6, 6, 6, 5, 5, 6, 7]))


class Shop:
    def __init__(self, game):
        self.game = game
        self.coins = 0
        self.stock = []
        self.is_open = False
        self.reward = 0
        self.paid_level = -1

    def enter(self):
        g = self.game
        if g.level_index <= self.paid_level or g.level_score < g.level_target:
            raise ValueError("這關尚未完成或已經領過獎勵")
        self.paid_level = g.level_index
        self.reward = 5 + 2*g.plays_left + g.swaps_left + 3*g.claimed + 6*g.rush
        self.coins += self.reward
        self.is_open = True
        self.stock = self._roll()

    def _roll(self):
        pool = [r for r in RELICS if r not in self.game.equipment and r not in self.stock]
        return random.sample(pool, min(3, len(pool)))

    def spend(self, amount):
        if not self.is_open:
            raise ValueError("商店尚未開放")
        if self.coins < amount:
            raise ValueError("金幣不足，可以保留餘額進入下一關")
        self.coins -= amount

    def refresh(self):
        self.spend(REFRESH)
        self.stock = self._roll()

    def buy(self, item):
        if item not in self.stock:
            raise ValueError("商品已售出")
        if len(self.game.equipment) >= LIMIT:
            raise ValueError("裝備已滿，請先出售一件")
        self.spend(PRICES[item.name])
        self.game.equipment.append(item)
        self.stock.remove(item)

    def sell(self, item):
        if not self.is_open or item not in self.game.equipment:
            raise ValueError("無法出售這件裝備")
        self.game.equipment.remove(item)
        self.coins += PRICES[item.name] // 2

    def forge(self, source, target):
        """將三張指定零件改造成另一種，從即將開始的訂單生效。"""
        g=self.game
        if g.forged or source==target or g.recipe.get(source,0)<5 or target not in g.recipe:
            raise ValueError("每站限改一次，原種類至少保留兩張")
        self.spend(3)
        g.recipe[source]-=3
        g.recipe[target]+=3
        import random
        pile=[k for k,n in g.recipe.items() for _ in range(n)]
        random.shuffle(pile)
        g.hand=pile[:g.hand_limit]
        g.deck.draw_pile=pile[g.hand_limit:]
        g.forged=True
