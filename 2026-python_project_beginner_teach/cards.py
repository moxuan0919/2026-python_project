from dataclasses import dataclass, field

CARD_NAMES = {
    "gear": "齒輪",
    "wire": "電線",
    "battery": "電池",
    "chip": "晶片"
}

CARD_POINTS = {
    "gear": 10,
    "wire": 15,
    "battery": 20,
    "chip": 25
}

CARD_COUNTS = {
    "gear": 10,
    "wire": 10,
    "battery": 10,
    "chip": 10
}

def get_card_name(card):
    return CARD_NAMES[card]

def get_card_points(card, bonuses=None):
    points = CARD_POINTS[card]

    if bonuses is not None:
        points += bonuses.get(card, 0)

    return points

def get_card_types():
    return list(CARD_NAMES.keys())

def get_card_count(card):
    return CARD_COUNTS[card]

def is_valid_card(card):
    return card in CARD_NAMES

def get_card_info(card, bonuses=None):
    return {
        "type": card,
        "name": get_card_name(card),
        "points": get_card_points(card, bonuses),
        "count": get_card_count(card)
    }

@dataclass
class PlayerStats:
    """玩家整局保留的能力。每關剩餘次數由 Game 另外管理。"""
    hand_limit: int = 8
    plays_per_level: int = 4
    swaps_per_level: int = 3
    card_bonuses: dict = field(default_factory=dict)
    combo_rate: float = 1.0
    multiplier: float = 1.0
    upgrades: list = field(default_factory=list)
