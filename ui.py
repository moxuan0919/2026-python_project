"""廢土零件行的終端機介面。玩家從 1 開始選牌。"""
from cards import get_card_name, get_card_points
from game import Game, PlayResult
from upgrades import ALL_UPGRADES


def show_status(game: Game) -> None:
    print("\n" + "─" * 48)
    print(f"廢土零件行  |  第 {game.level_index + 1} 關  {game.level_name}")
    print(f"進度 {game.level_score}/{game.level_target} 分    "
          f"剩餘出牌 {game.plays_left} 次    換牌 {game.swaps_left} 次")
    owned = [u.name for u in ALL_UPGRADES if u.key in game.stats.upgrades]
    if owned:
        print("已升級  " + "、".join(owned))


def show_hand(game: Game) -> None:
    print("\n手牌（含升級加分）")
    for i, card in enumerate(game.hand, 1):
        points = get_card_points(card, game.stats.card_bonuses)
        print(f"[{i}] {get_card_name(card)} {points:2}分",
              end="\n" if i % 3 == 0 or i == len(game.hand) else "    ")
    print("提示：齒輪、電線、電池、晶片各一張可組成完整機械，額外加 200 分。")


def ask_action() -> str:
    while True:
        action = input("選擇操作  [1] 出牌  [2] 換牌 > ").strip().lower()
        if action in ("1", "play", "出牌"):
            return "play"
        if action in ("2", "swap", "換牌"):
            return "swap"
        print("請輸入 1 或 2。")


def ask_indices(hand_size: int) -> list:
    while True:
        raw = input("選 1～4 張，編號用空格分開（例如 1 3 5）> ")
        tokens = raw.replace("，", " ").replace(",", " ").split()
        if not 1 <= len(tokens) <= 4:
            print("請選擇 1～4 張。")
            continue
        if any(t not in {str(i) for i in range(1, hand_size + 1)} for t in tokens):
            print(f"請輸入 1～{hand_size} 的手牌編號。")
            continue
        if len(set(tokens)) != len(tokens):
            print("同一張牌不能重複選取。")
            continue
        return [int(t) - 1 for t in tokens]


def show_play_result(result: PlayResult) -> None:
    print("\n出牌  " + "、".join(map(get_card_name, result.cards)))
    print(f"{result.combo_name}  +{result.score} 分    本關累計 {result.level_score} 分")
    if result.cleared:
        print("訂單完成！")


def ask_upgrade(options: list) -> str:
    print("\n選一項升級，下一關生效")
    choices = {}
    for i, option in enumerate(options, 1):
        print(f"[{i}] {option.name}    {option.description}")
        choices[str(i)] = option.key
    while True:
        choice = input("升級編號 > ").strip()
        if choice in choices:
            return choices[choice]
        print("請輸入上方的選項編號。")


def show_summary(summary: dict) -> None:
    print(f"\n本局{summary['result']}！  完成 {summary['levels_cleared']} 關"
          f"    總分 {summary['total_score']}")
    print("取得升級  " + ("、".join(summary["upgrades"]) or "無"))


def ask_restart() -> bool:
    while True:
        answer = input("再玩一局？[Y] 重新開始  [N] 結束 > ").strip().lower()
        if answer in ("y", "yes", "是"):
            return True
        if answer in ("n", "no", "否"):
            return False
        print("請輸入 Y 或 N。")
