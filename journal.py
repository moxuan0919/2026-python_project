"""本機紀錄與單一續玩欄位，僅保存 JSON 資料。"""
import json
from pathlib import Path
from datetime import datetime
import time
from dataclasses import asdict
from game import Game, Phase, PlayerStats, ALL_UPGRADES
from relics import RELICS
from shop import Shop

SAVE = Path.home()/".wasteland_workshop"/"profile_c11.json"
FIELDS = "hand level_index level_score total_score plays_left swaps_left last_first last_combo hand_limit jammed core recipe job claimed chain charge rush forged used skill boost event perk".split()
MEDALS = [
    ("開張大吉","完成第一關"),
    ("重裝技師","同時裝備五件工具"),
    ("精密組裝","單次出牌達 500 分"),
    ("穿越沙暴","完成第三關"),
    ("抗干擾","完成第六關"),
    ("廢土之光","完成全部九關"),
]

HISTORY_LIMIT = 20  # 最多保留幾局歷史


def snapshot(g, shop, selected):
    return dict(state={k:getattr(g,k) for k in FIELDS},phase=g.phase.value,
                stats=asdict(g.stats), deck=g.deck.draw_pile, discard=g.deck.discard_pile,
                equipment=[r.name for r in g.equipment], options=[u.key for u in g.upgrade_options],
                market={k:getattr(shop,k) for k in ('coins','paid_level','reward','is_open')},
                stock=[r.name for r in shop.stock],selected=selected)


def restore(d):
    g=Game()
    for k in FIELDS:
        setattr(g,k,d['state'][k])
    g.phase=Phase(d['phase'])
    g.stats=PlayerStats(**d['stats'])
    g.deck.draw_pile=d['deck']
    g.deck.discard_pile=d['discard']
    items={r.name:r for r in RELICS}
    upgrades={u.key:u for u in ALL_UPGRADES}
    g.equipment=[items[k] for k in d['equipment']]
    g.upgrade_options=[upgrades[k] for k in d['options']]
    shop=Shop(g)
    for k in ('coins','paid_level','reward','is_open'):
        setattr(shop,k,d['market'][k])
    shop.stock=[items[k] for k in d['stock']]
    return g,shop,d['selected']


class Journal:
    def __init__(self):
        self.warning=''
        self._start_time: float = 0.0   # 本局開始的 time.monotonic()
        self.data=dict(run=None,best=0,count=0,wins=0,history=[],medals=[])
        try:
            if SAVE.exists():
                data=json.loads(SAVE.read_text(encoding='utf8'))
                if not self.data.keys() <= data.keys():
                    raise ValueError()
                if data['run']:
                    restore(data['run'])
                self.data=data
        except (KeyError,TypeError,ValueError,OSError,AttributeError):
            self.warning="存檔讀取失敗，原檔已保留，本次暫停寫入"
            self.locked=True

    def start_timer(self):
        """開新局或恢復遊戲時呼叫，重設計時起點。"""
        self._start_time = time.monotonic()

    def elapsed_seconds(self) -> int:
        """回傳目前局已玩秒數（整數）。"""
        if self._start_time == 0.0:
            return 0
        return int(time.monotonic() - self._start_time)

    @staticmethod
    def fmt_duration(seconds: int) -> str:
        """把秒數格式化為 mm:ss。"""
        m, s = divmod(max(0, seconds), 60)
        return f"{m:02d}:{s:02d}"

    def update(self,ui):
        g=ui.g
        d=self.data
        done=g.phase in (Phase.WON,Phase.LOST)
        cleared=g.level_index+int(g.phase in (Phase.WON,Phase.CHOOSE_UPGRADE))
        tests=[cleared>=1,len(g.equipment)>=5,ui.gain>=500,cleared>=3,cleared>=6,cleared==9]
        for i,passed in enumerate(tests):
            if passed and i not in d['medals']:
                d['medals'].append(i)
        if done:
            duration = self.elapsed_seconds()
            self._start_time = 0.0
            d['run']=None
            d['best']=max(d['best'],g.total_score)
            d['count']+=1
            d['wins']+=int(g.phase==Phase.WON)
            # row 格式: [日期, 結果, 關數, 總分, 秒數]
            row=[datetime.now().strftime('%m/%d %H:%M'),g.summary()['result'],cleared,g.total_score,duration]
            d['history']=([row]+d['history'])[:HISTORY_LIMIT]
        else:
            d['run']=snapshot(g,ui.shop,ui.selected)
        self.write()

    def write(self):
        if getattr(self,'locked',False):
            return
        try:
            SAVE.parent.mkdir(parents=True,exist_ok=True)
            tmp=SAVE.with_suffix('.tmp')
            tmp.write_text(json.dumps(self.data,ensure_ascii=False),encoding='utf8')
            tmp.replace(SAVE)
            self.warning=''
        except OSError:
            self.warning="存檔寫入失敗，請檢查磁碟空間及權限"
