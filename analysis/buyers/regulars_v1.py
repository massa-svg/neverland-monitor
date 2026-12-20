import json, sys, time
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
D, OLD = sys.argv[1], sys.argv[2]
JST = timezone(timedelta(hours=9))
BOT = "0x6d7579"
new = json.load(open(f"{D}/sales.json")); old = json.load(open(f"{OLD}/sales.json"))
buyers = json.load(open(f"{D}/buyers.json"))
allS = {s["tx"]+str(s["token_id"]): s for s in old + new}.values()
allS = sorted(allS, key=lambda s: s["ts"])
cut = datetime(2026,11,21,13,0,tzinfo=JST).timestamp()
last4 = max(s["ts"] for s in allS) - 28*86400
print("全期間", datetime.fromtimestamp(allS[0]["ts"],JST), "〜", datetime.fromtimestamp(allS[-1]["ts"],JST), len(allS))
first = {}
for s in allS: first.setdefault(s["buyer"], s["ts"])
def block(name, S):
    c = Counter(s["buyer"] for s in S); n = len(S)
    print(f"\n== {name}: 成約{n}件 買い手{len(c)}人")
    acc=0
    for i,(b,k) in enumerate(c.most_common(12)):
        acc+=k
        tag = "新規" if first[b] >= cut else "既存"
        print(f" {b[:8]} {k}件 {k/n*100:.0f}% 累計{acc/n*100:.0f}% {tag} 初回{datetime.fromtimestamp(first[b],JST):%m/%d}")
    nb = [b for b in c if first[b] >= cut]
    print(" 新規買い手", len(nb), "人 /", sum(c[b] for b in nb), "件")
    for th in (1,3,5): print(f" 上位{th}人シェア {sum(k for _,k in c.most_common(th))/n*100:.0f}%")
S2 = [s for s in allS if s["ts"] >= cut]
block("11/21以降", S2)
block("直近4週", [s for s in allS if s["ts"] >= last4])
# weekly active buyers
wk = defaultdict(Counter)
for s in allS:
    j = datetime.fromtimestamp(s["ts"], JST); k=(j-timedelta(days=j.weekday())).strftime("%m/%d")
    wk[k][s["buyer"][:8]] += 1
print("\n== 週別 上位買い手")
for k in sorted(wk): print(" ",k, sum(wk[k].values()), wk[k].most_common(4))
# bot sales
print("\n== ボット財布の売り(11/21以降)")
bs = [s for s in S2 if s["seller"].startswith(BOT)]
print(len(bs), Counter(s["buyer"][:8] for s in bs).most_common())
print("ボットの買い", sum(1 for s in S2 if s["buyer"].startswith(BOT)))
# sellers
print("\n== 売り手(11/21以降)", Counter(s["seller"][:8] for s in S2).most_common(6))
# resale: buyers who appear as sellers
sellers = Counter(s["seller"] for s in allS)
print("\n== 買い手で売りもしている人 (11/21以降に買った人)")
for b,k in Counter(s["buyer"] for s in S2).most_common():
    sold = [s for s in allS if s["seller"]==b]
    bought_ids = {s["token_id"] for s in allS if s["buyer"]==b}
    resold = [s for s in sold if s["token_id"] in bought_ids]
    if sold: print(f" {b[:8]} 買{k} 売{len(sold)} うち買った物の転売{len(resold)}")
print("\n== buyers.json 上位の譲渡・売却")
for b,info in buyers.items():
    ev=info.get("events",[])
    sold=[e for e in ev if e["type"]=="sale" and str(e.get("from","")).lower()==b and str(e.get("contract","")).lower().startswith("0xbb4738")]
    tout=Counter(str(e.get("to",""))[:8] for e in ev if e["type"]=="transfer" and str(e.get("from","")).lower()==b and str(e.get("contract","")).lower().startswith("0xbb4738"))
    print(f" {b[:8]} 買{info.get('buys')} OS売却{len(sold)} 譲渡先{dict(tout.most_common(3))} 保有{len(info.get('holds',[]))}")
