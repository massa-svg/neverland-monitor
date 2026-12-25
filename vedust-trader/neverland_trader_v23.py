# =====================================================================
# Neverland veDUST 自動売買ボット  v23   （Railway などで常時実行）
#   v22からの変更点（v23・Masaさん報告 2026-12-25：KyberSwap 429 で USDC 交換に失敗）
#   - USDC 交換（還流）が失敗しても、あきらめずにやり直す。間隔は 10分→20分→40分…最大6時間
#     （v22 は10分おきに6回で「止めました」になり、止まった分が先頭に残って、以後の還流も全部止まっていた）
#   - やり直し待ちの分があっても、後から売れた分の還流は先に進める（1件の失敗で全体が止まらない）
#   - 失敗の通知は1回目と、その後は24時間ごと（「まだやり直し中」）。成功したら 💵 で通知
#   - v22 で「止めました」になっていた分は、起動時に自動でやり直しの対象に戻す
#   - 交換を待っている売上のMONは、購入に使わない（購入時の必要残高に上乗せして確保する）
#   v21からの変更点（v22・Masaさん報告 2026-12-07）
#   - 出品後に veDUST を2つ統合（マージ）すると、片方のNFTが消える（燃やされる）。v21 は消えたNFTを
#     「出品できない」として最大30分おきに出品し直そうとし続けていた（エラー 0x3f6cc768）
#     ・NFTが存在しない（ownerOf が失敗し、ロック量も0）と分かったら、転売の管理から外して1回だけ通知する
#       （消えたNFTの出品はOpenSeaでは買えない状態になるので、取り消しの取引は出さない）
#     ・そのとき管理中の他の veDUST のロック量を取り直し、増えたもの（統合先）を見つけたら
#       仕入れ値を合算し、古い安い出品を取り消して新しいロック量の価格で出し直す
#     ・統合先が「Masaさんの財布から来たもの」と「ボットが買ったもの」の混合になった場合、
#       売れたときの USDC 還流は Masaさんの分のDUSTの割合だけにする
#     ・ロック量は6時間ごとに取り直す（v21は24時間）。手動で統合・追加ロックしても6時間以内に価格へ反映
#   v20からの変更点（v21・Masaさん指示 2026-11-28）
#   - 手元のMONのうち余った分を Neverland のレンディング（MONの預け入れ）に預けて利息を得る
#     ・手元に LEND_KEEP_MON（既定10,000 MON）を残し、それを LEND_STEP_MON×3（既定1,500 MON）以上超えたら、
#       「残す量＋LEND_STEP_MON」になるまで預ける（5分ごとに確認）
#     ・手元が LEND_KEEP_MON を下回ったら、「残す量＋LEND_STEP_MON」まで引き出して補充する
#     ・購入や還流でMONが足りないときは、その場で足りない分を引き出してから実行する
#     ・Railway変数 LEND_ENABLED=on で動く（未設定なら off＝何もしない。off にしても預けた分は自動では戻さない）
#       全部戻したいときは LEND_ENABLED=withdraw（全額引き出して以後は預けない）
#     ・預け入れ・引き出しのたびに 🏦 で Discord に通知。起動時の事前確認に預け入れ残高と利回りを表示
#     ・預け先：Neverland のメイン市場（Pool 0x80F0…、MONはゲートウェイ 0x8004… 経由。受け取る預かり証は nWMON）
#     ・DUST報酬も貯まるが、受け取りはまだ自動ではない（必要になったら追加する）
#   v19からの変更点（v20・2026-11-26）
#   - OpenSeaが「出品価格は上3桁まで（例 5297.04 → 5300）」と言うようになったため、
#     出品価格を上3桁に切り下げてから出す（例 5297.04 → 5290 MON）。切り下げなので割引は15%以上のまま
#   - 出品に失敗したトークンは、次の再試行まで 1分→2分→4分…最大30分 と間をあける（OpenSea APIの制限対策）
#   - OpenSeaの制限（429）で待つ時間を長めにした（最大60秒×4回）
#   v18からの変更点（v19・Masaさん指示 2026-11-24）
#   - 大口の割引率を段階式にした（v18の「9,000 DUST以上は35%」は廃止。BIG_LOT_DUST / BIG_LOT_DISC_PCT は使わない）
#     ・6,000 DUST以下：BUY_DISC_PCT（30%）以上 / 6,001以上：32%以上 / 7,001以上：34%以上 / 8,001以上：36%以上
#     ・Railway変数 BIG_LOT_STEPS（既定 "6001:32,7001:34,8001:36"＝「DUST数以上:割引%」をカンマ区切り）で変更可
#   v17からの変更点（v18・Masaさん指示 2026-11-24）
#   - ロック量が 9,000 DUST 以上の大口は、割引35%以上のときだけ買う（9,000未満はこれまで通り BUY_DISC_PCT＝30%）
#     ・Railway変数 BIG_LOT_DUST（しきい値、既定9000）と BIG_LOT_DISC_PCT（大口の割引率、既定35）で変更可
#     ・起動通知の「購入：」の行に大口の条件も表示する
#   v13からの変更点
#   - Masaさんが自分の財布から送ってきた veDUST（このウォレットが買った記録のないもの）が売れたら、
#     代金のMON（手数料を引いた手取り分）を KyberSwap で USDC に交換し、RETURN_ADDRESS に直接送る
#     ・RETURN_ADDRESS（Railway の変数）が空なら何もしない（これまでどおり MON のまま残る）
#     ・ボットが自分で買った veDUST の売上は対象外（仕入れの資金としてウォレットに残す）
#     ・交換の前に、受け取れる USDC が「MON価格から計算した額の97%以上」かを確かめる。満たさなければ交換しない
#     ・失敗したら10分ごとに最大6回やり直し、だめなら止めて通知する（MONはウォレットに残る）
#     ・TRADER_MODE=dry のときは「本番ならこう交換する」を通知するだけ
#   v12からの変更点（v13）
#   - ウォレットにある無期限ロックの veDUST で、このボットが買った記録のないもの
#     （買いオファーのボットで買えたものなど）も、9%引き固定の出品の対象にする（10分ごとに確認）
#     ・仕入れ値は OpenSea の成約記録（このウォレットが買った最新の取引）から取る。
#       見つからないときは「ロック価値の30%引き」で買ったとみなす（オファーの条件と同じ）
#     ・見つけたら「📥 出品の管理に加えました」と通知する
#   v11からの変更点（v12・Masaさんの「週次USDC配布の前の一掃」作戦）（Masaさんの「週次USDC配布の前の一掃」作戦）
#   - 仕入れの割引率を曜日で変える（日本時間）：月・火は30%以上、それ以外は35%以上
#     （USDC配布＝木曜9時ごろの直後は35〜40%引きが出やすく、一掃（水曜未明ごろ）の前は条件を広げて集める）
#   - 出品は値下げせず、ロック価値の9%引きに固定する
#     ・DUST/MONの価格が動いて、目標価格が今の出品より3%以上安くなったら、新しい価格で出し直す
#       （5%以上高くなったら、これまで通り古い出品を取り消して出し直す）
#     ・手取りが購入価格＋1%を下回る価格では出さない（これまで通り）
#   v10からの変更点（v11）
#   - 「📊 過去28日の成約の傾向」を起動時と7日ごとに Discord に送る（売買の動きは変えていない）
#     ・曜日・時間帯（日本時間）ごとの成約数と、そのうち割引20%以上の数
#     ・まとめ買い（同じ買い手が1時間以内に3件以上）がいつ・誰に・何%引きで起きたか
#     ・買った件数の多い買い手
#     ・割引率は「今の」DUST・MON価格で計算した目安（過去の価格ではない）
#     ・全成約を STATE_DIR/sales_28d.csv に保存
#   v9からの変更点（v10）
#   - DUST価格の取得（DexScreener）が失敗すると、ボット全体が止まっていたのを直した
#     ・DexScreener がだめなら GeckoTerminal から取る
#     ・どちらもだめなら直前の価格を使い続ける（出品の見直しは60分まで、購入は10分以内の価格のときだけ）
#     ・価格が取れない状態になったら1回だけ通知し、戻ったらまた通知する
#   v8からの変更点（v9）
#   - 期限付きロック（例：残り362日）を「無期限」と誤判定して購入していたのを直した
#     ・locked() の戻り値の中から「未来の解除日時」を探す（2番目の値だけを見ていたため見落としていた）
#     ・無期限の旗（isPermanent）があればそれを使う
#     ・さらに、議決権がDUST数量とほぼ同じ（99.99%以上）でなければ無期限とみなさない
#       （期限付きは議決権が少しずつ減るので、残り362日なら約99.2%になる）
#   - 以前の誤った判定の記録は使わず、すべて読み直す
#   - 起動時の事前確認に、保有中のveDUSTのロック判定を表示する
#   v7からの変更点（v8）
#   - 本番（live）では、ドライラン時代に記録した仮想の保有を転売の管理から外す
#   - ロック量が0のveDUST（解約・統合済み）で「float division by zero」になっていたのを直した
#   v6からの変更点（v7）
#   - 出品の形式（zone・orderType）を、Monad上で OpenSea に受け付けられている実際の出品から読み取って合わせる
#     （v6は zone なしの形式で出していたため、購入・承認のあと出品が受け付けられていなかった）
#   - 出品に失敗したとき、OpenSeaの返したエラーを Discord に通知する（同じエラーは6時間に1回まで）
#   v5からの変更点（v6）
#   - リアルタイム配信の接続先を OpenSea の現在の公式アドレス（stream-api.opensea.io）に変更
#     （v5の旧アドレスは「HTTP 400」で断られていた）。通信の形式も公式ライブラリと同じ新しい形式にした
#   v4からの変更点（v5）
#   - 速さの改善：OpenSea のリアルタイム配信（Stream API）につなぎ、出品された瞬間に通知を受けて買いに行く
#     （v4では最大5秒＋OpenSea側の遅れがあり、他の買い手に先を越された）。配信が使えないときは従来の確認で動く
#   - 新着の確認間隔を5秒→2秒に短縮
#   - 購入の取引に上乗せ手数料（優先料）を多めに付け、同じタイミングの買い手より先に処理されやすくする（1件0.1 MON程度）
#   - 失敗通知に「出品から何秒後に買いに行ったか」を表示。先に売れていた場合はそう表示する
#   v3からの変更点（v4）
#   - コンジットを管理する契約の場所を、Seaport自身に問い合わせて調べるように変更
#     （v3の事前確認で、他チェーンと同じ場所にはMonadでは置かれていないことが分かったため）
#   - 出品の署名に使う Seaport のバージョンも Seaport 自身から読む
#   v2からの変更点（v3）
#   - 出品に使う「コンジット」（NFTを動かす許可を与える先）を固定値ではなく、Monad上の実際の出品から読み取るように変更
#     （v2の事前確認で、Ethereum等で使われるOpenSeaのコンジットがMonadに無いことが分かったため）
#   - 事前確認に「OpenSeaから読めた出品数」「新着イベントが読めるか」「出品に使うコンジット」を追加
#   v1からの変更点（v2）
#   - 1件あたりの上限額と1日の上限件数をなくした（ウォレットの残高で買える限り買う）
#   - 値下げを「6時間ごとに1ポイント」に変更
#   - 数秒ごとに OpenSea の veDUST 出品を確認し、割引率などの条件を満たしたら即購入する
#   - 買った veDUST は保有したまま OpenSea に出品し、時間とともに段階的に値下げする
#     （値下げは「手取りが購入価格＋1%」になる価格で止まる）
#   - 売れたら Discord に報告する
#
#   動き方は環境変数 TRADER_MODE で切り替える
#     off  : 何もしない（待機だけ）
#     dry  : ドライラン（既定）。購入はシミュレーションまで、出品は「出すはずの価格」を通知するだけ。
#            お金もNFTも一切動かない。シミュレーションで買えた出品は「仮想の保有」として記録し、
#            値下げの予定も通知する
#     live : 本番。実際に購入・出品・値下げする（購入は取り消せない）
#
#   割引率 = 1 − 出品価格(USD) ÷（ロック中のDUST数量 × DUST価格(USD)）   ※v3と同じ計算
#
#   必要な環境変数（Railway の Variables に入れる）
#     TRADER_MODE                off / dry / live（未設定なら dry）
#     AUTOBUY_PRIVATE_KEY        自動売買専用ウォレットの秘密鍵（メインの鍵は絶対に使わない）
#     DISCORD_ALERT_WEBHOOK_URL  通知先（今の neverland-alert と同じでよい）
#     STATE_DIR                  記録の保存先。Railway ではボリュームの場所（例 /data）
#     MONAD_RPC_URL / OPENSEA_API_KEY   任意。あれば優先して使う
#     RETURN_ADDRESS             任意（v14〜）。Masaさんの財布から送った veDUST が売れたとき、
#                                USDC に替えて送る先のアドレス（親アドレス）。空なら送らない
#     TEST_MIN_DISCOUNT          任意・ドライランのときだけ有効。購入判定の割引率を一時的に下げて、
#                                実際の出品で「購入データ取得→シミュレーション→出品価格の計算」を試す
# =====================================================================
import os, sys, json, time, random, traceback, threading, queue
from datetime import datetime, timezone, timedelta
import requests
from decimal import Decimal, ROUND_DOWN
from web3 import Web3

VERSION = "trader v23"

# ---------------- 購入の設定 ----------------
# (v16〜) 購入のオン/オフ。Railway変数 BUY_ENABLED=on で再開。未設定なら購入しない（出品・売却・還流は続く）
BUY_ENABLED          = (os.environ.get("BUY_ENABLED", "off").strip().lower() in ("on", "1", "true", "yes"))
BUY_MIN_DISCOUNT_PCT = float(os.environ.get("BUY_DISC_PCT", "30") or 30)   # (v17〜 全曜日30%。Railway変数 BUY_DISC_PCT で変更可)
#BUY_MIN_DISCOUNT_PCT = 35.0   # この割引率以上なら買う（下の曜日以外）
BUY_WIDE_DISCOUNT_PCT = min(30.0, BUY_MIN_DISCOUNT_PCT)   # BUY_WIDE_DAYS の曜日はこの割引率以上で買う
BUY_WIDE_DAYS        = (0, 1)  # 日本時間の曜日（0=月, 1=火, … 6=日）
# (v19〜) 大口ほど深い割引のときだけ買う（段階式）。「DUST数以上:割引%」をカンマ区切り
def _parse_steps(txt):
    out = []
    for part in (txt or "").split(","):
        if ":" in part:
            a, b = part.split(":", 1)
            out.append((float(a.strip().replace("_", "")), float(b.strip())))
    return sorted(out)
try:
    BIG_LOT_STEPS = _parse_steps(os.environ.get("BIG_LOT_STEPS", "").strip() or "6001:32,7001:34,8001:36")
except Exception:
    BIG_LOT_STEPS = _parse_steps("6001:32,7001:34,8001:36")
BUY_MAX_USD          = None    # 1件あたりの上限（ドル）。None なら上限なし（残高で買える限り）
BUY_MAX_PER_DAY      = None    # 1日（日本時間）の上限件数。None なら上限なし
BUY_PERM_ONLY        = True    # True なら無期限ロックのものだけ買う
GAS_RESERVE_MON      = 1.0     # ガス代用にウォレットに残しておくMON

# ---------------- 転売（出品）の設定 ----------------
SELL_ENABLED         = True
SELL_START_DISC_PCT  = float(os.environ.get("SELL_DISC_PCT", "15") or 15)   # (v16〜 既定15%。Railway変数 SELL_DISC_PCT で変更可) 出品の割引率（その時のロック価値に対して）
SELL_STEP_PCT        = 0.0     # 値下げ1回あたりの割引率の上乗せ（ポイント）。0 なら値下げしない
SELL_LOWER_PCT       = 3.0     # 価格の変化で目標が今の出品よりこの%以上安くなったら出し直す
SELL_STEP_HOURS      = 6       # 何時間ごとに値下げするか
SELL_FLOOR_ON        = False   # (v16〜) False なら仕入れ値の下限を使わず、常にロック価値の SELL_DISC_PCT 引きで出す
SELL_FLOOR_PCT       = 1.0     # 下限：購入価格より何%上で値下げを止めるか（マイナスなら購入価格より下）
SELL_FLOOR_BASIS     = "net"   # "net"＝手数料・ロイヤリティを引いた手取りで判定 / "gross"＝出品価格で判定
#   例：ロック価値$50を$30（40%引き）で購入、手数料計11%なら
#       初回 $45（10%引き）→ 6時間ごとに1ptずつ値下げ → 手取り$30.3（＝出品価格 約$34）で停止
SELL_LISTING_DAYS    = 30      # 出品の有効期間
SELL_RAISE_PCT       = 5.0     # DUST高などで目標価格が今の出品より5%以上高くなったら出し直す

# ---------------- 動作の設定 ----------------
FAST_SECONDS   = 2             # 新着出品の確認間隔（リアルタイム配信の予備）
FULL_SECONDS   = 180           # 全出品の確認間隔（取りこぼし防止）
SELL_SECONDS   = 60            # 保有・出品の見直し間隔

# ---------------- レンディング（v21〜） ----------------
LEND_MODE      = os.environ.get("LEND_ENABLED", "off").strip().lower()
LEND_MODE      = "on" if LEND_MODE in ("on", "1", "true", "yes") else ("withdraw" if LEND_MODE == "withdraw" else "off")
LEND_KEEP_MON  = float(os.environ.get("LEND_KEEP_MON", "10000") or 10000)   # 手元に残すMON（これを下回ったら引き出す）
LEND_STEP_MON  = float(os.environ.get("LEND_STEP_MON", "500") or 500)       # 出し入れの余裕（頻繁な出し入れを防ぐ）
LEND_SECONDS   = 300           # 確認の間隔
LEND_POOL      = "0x80F00661b13CC5F6ccd3885bE7b4C9c67545D585"   # Neverland メイン市場の Pool
LEND_GATEWAY   = "0x800409dBd7157813BB76501c30e04596Cc478f25"   # MONをそのまま預け入れ・引き出しするゲートウェイ
LEND_NTOKEN    = "0xD0fd2Cf7F6CEff4F96B1161F5E995D5843326154"   # 預かり証 nWMON（残高＝預けたMON＋利息）
LEND_DATA_PROVIDER = "0xfd0b6b6F736376F7B99ee989c749007c7757fDba"
WMON           = "0x3bd359C1119dA7Da1D913D1C4D2B7c461115433A"
MAX_UINT       = 2 ** 256 - 1
PRICE_SECONDS  = 60            # DUST・MON価格の更新間隔
CACHE_HOURS    = 6             # ロック情報を使い回す時間（v22で24→6）

DUST_LOCK   = "0xBB4738D05AD1b3Da57a4881baE62Ce9bb1eEeD6C"   # veDUST（DustLock Proxy）
DUST        = "0xAD96C3dffCD6374294e2573A7fBBA96097CC8d7c"
WMON        = "0x3bd359C1119dA7Da1D913D1C4D2B7c461115433A"
AAVE_ORACLE = "0x94bbA11004B9877d13bb5E1aE29319b6f7bDEdD4"
SEAPORT_DEFAULT  = "0x0000000000000068F116a894984e2DB1123eB395"   # Seaport 1.6（出品データの値を優先）
OS_CONDUIT_KEY   = "0x0000007b02230091a7ed01230072f7006a004d60a8d4e71d599b8104250f0000"   # 他チェーンでのOpenSeaの既定
CONDUIT_CONTROLLER = "0x00000000F9490004C11Cdc6280cF2aaE8B78F7d1"   # Seaport のコンジット管理契約
ZERO_ADDR        = "0x0000000000000000000000000000000000000000"
USDC        = "0x754704Bc059F8C67012fEd69BC8A327a5aafb603"
NATIVE      = "0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE"      # KyberSwap でのネイティブMONの表し方
KYBER_API   = "https://aggregator-api.kyberswap.com/monad/api/v1"
RETURN_SLIPPAGE_BPS = 50       # 交換の許容ずれ（0.5%）
RETURN_MIN_RATIO    = 0.97     # 受け取れるUSDCが「MON価格×数量」のこの割合未満なら交換しない
RETURN_RETRY_SEC    = 600      # 失敗したときの最初のやり直し間隔（以後2倍ずつ）
RETURN_RETRY_MAX_SEC = 6 * 3600   # (v23) やり直し間隔の上限
RETURN_REMIND_SEC   = 24 * 3600   # (v23) 失敗が続くときの再通知の間隔
ZERO32           = "0x" + "00" * 32
RPC_URLS = [u for u in [os.environ.get("MONAD_RPC_URL", "").strip(),
                        "https://rpc.monad.xyz", "https://rpc1.monad.xyz", "https://monad.drpc.org"] if u]
OS_API      = "https://api.opensea.io/api/v2"
STABLES     = {"USDC", "USDT", "USDT0", "AUSD", "USDC.E"}
MON_SYMBOLS = {"MON", "WMON"}
JST         = timezone(timedelta(hours=9))

MODE = (os.environ.get("TRADER_MODE", "").strip().lower() or "dry")
if MODE not in ("off", "dry", "live"):
    MODE = "dry"
PK            = os.environ.get("AUTOBUY_PRIVATE_KEY", "").strip()
TEST_MIN_DISCOUNT = os.environ.get("TEST_MIN_DISCOUNT", "").strip()
if TEST_MIN_DISCOUNT and MODE == "dry":
    BUY_MIN_DISCOUNT_PCT = BUY_WIDE_DISCOUNT_PCT = float(TEST_MIN_DISCOUNT)
WEBHOOK       = os.environ.get("DISCORD_ALERT_WEBHOOK_URL", "").strip()
OS_KEY_SECRET = os.environ.get("OPENSEA_API_KEY", "").strip()
RETURN_ADDRESS = os.environ.get("RETURN_ADDRESS", "").strip()
if RETURN_ADDRESS and not Web3.is_address(RETURN_ADDRESS):
    RETURN_ADDRESS = "INVALID:" + RETURN_ADDRESS
STATE_DIR     = os.environ.get("STATE_DIR", "").strip() or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "state")
STATE_PATH    = os.path.join(STATE_DIR, "neverland_trader.json")
os.makedirs(STATE_DIR, exist_ok=True)

ORACLE_ABI = [{"name": "getAssetPrice", "type": "function", "stateMutability": "view",
               "inputs": [{"type": "address"}], "outputs": [{"type": "uint256"}]}]


def now():
    return datetime.now(JST)


def buy_min_discount(dust=None):
    """今日（日本時間）の仕入れの割引率。(v19〜) ロック量 dust に応じて BIG_LOT_STEPS の段階の割引率以上を求める"""
    base = BUY_WIDE_DISCOUNT_PCT if now().weekday() in BUY_WIDE_DAYS else BUY_MIN_DISCOUNT_PCT
    req = base
    if dust is not None:
        for th, pct in BIG_LOT_STEPS:
            if dust >= th:
                req = max(base, pct)
    return req


def log(*a):
    print(f"[{now():%m/%d %H:%M:%S}]", *a, flush=True)


def notify(text):
    log(text)
    if not WEBHOOK:
        return
    for i in range(0, len(text), 1950):
        try:
            requests.post(WEBHOOK, json={"content": text[i:i + 1950]}, timeout=15)
        except Exception as e:
            log("通知失敗:", e)


def load_state():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH) as f:
            return json.load(f)
    return {}


def save_state(st):
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATE_PATH)


def to_int(v):
    if isinstance(v, int):
        return v
    s = str(v)
    return int(s, 16) if s.lower().startswith("0x") else int(s)


def hexb(v):
    s = str(v)
    return bytes.fromhex(s[2:] if s.startswith("0x") else s)


# ---------------- OpenSea ----------------
def api_key(st):
    if OS_KEY_SECRET:
        return OS_KEY_SECRET
    k = st.get("os_key")
    if k and time.time() < k.get("expires_ts", 0) - 6 * 3600:
        return k["key"]
    r = requests.post(f"{OS_API}/auth/keys", json={}, timeout=30)
    r.raise_for_status()
    d = r.json()
    key = d.get("api_key") or d.get("key") or (d.get("data") or {}).get("api_key")
    if not key:
        raise RuntimeError(f"OpenSeaのAPIキーを取得できませんでした: {str(d)[:200]}")
    try:
        exp_ts = datetime.fromisoformat(str(d.get("expires_at")).replace("Z", "+00:00")).timestamp()
    except Exception:
        exp_ts = time.time() + 6 * 86400
    st["os_key"] = {"key": key, "expires_ts": exp_ts}
    log("OpenSeaのAPIキーを新しく取得しました")
    return key


def round_sig_down(x, digits=3):
    """(v20) OpenSeaの価格刻み（上3桁）に切り下げる。例 5297.04 → 5290、1234.5 → 1230、98.76 → 98.7"""
    d = Decimal(str(x))
    if d <= 0:
        return d
    q = Decimal(1).scaleb(d.adjusted() - digits + 1)
    return d.quantize(q, rounding=ROUND_DOWN)


def os_req(method, path, key, params=None, body=None):
    for i in range(4):
        r = requests.request(method, f"{OS_API}{path}", params=params, json=body, timeout=30,
                             headers={"X-API-KEY": key, "accept": "application/json",
                                      "content-type": "application/json"})
        if r.status_code == 429:
            try:
                wait = float(r.headers.get("Retry-After") or 0)
            except ValueError:
                wait = 0
            time.sleep(min(max(wait, 5 * 2 ** i), 60))          # (v20) 5→10→20→40秒（Retry-After があればそれ以上）
            continue
        if r.status_code >= 400:
            raise RuntimeError(f"OpenSea {method} {path.split('?')[0]} 失敗（{r.status_code}）: {r.text[:300]}")
        return r.json()
    raise RuntimeError("OpenSea API の制限にかかりました")


def find_slug(st, key, chain):
    if st.get("os_slug"):
        return st["os_slug"]
    d = os_req("GET", f"/chain/{chain}/contract/{DUST_LOCK}", key)
    slug = d.get("collection")
    if not slug:
        raise RuntimeError(f"veDUSTのOpenSeaコレクションが見つかりません: {str(d)[:200]}")
    st["os_slug"] = slug
    return slug


def all_listings(key, slug):
    out, nxt = [], None
    for _ in range(20):
        params = {"limit": 100}
        if nxt:
            params["next"] = nxt
        d = os_req("GET", f"/listings/collection/{slug}/all", key, params)
        out += [parse_listing(L) for L in d.get("listings", [])]
        nxt = d.get("next")
        if not nxt:
            break
    return [p for p in out if p and p["token_id"] is not None]


def parse_listing(L):
    params = (L.get("protocol_data") or {}).get("parameters") or {}
    token_id = None
    for it in params.get("offer", []):
        if str(it.get("token", "")).lower() == DUST_LOCK.lower():
            token_id = int(it.get("identifierOrCriteria"))
    cur = ((L.get("price") or {}).get("current")) or {}
    value = int(cur.get("value", 0))
    dec = int(cur.get("decimals", 18))
    return {"order_hash": L.get("order_hash"), "token_id": token_id,
            "amount": value / 10 ** dec, "currency": str(cur.get("currency", "")).upper(),
            "value_raw": value, "end": int(params.get("endTime", 0) or 0),
            "protocol_address": L.get("protocol_address") or "",
            "conduit_key": str(params.get("conduitKey", "") or "").lower(),
            "zone": str(params.get("zone", "") or "").lower(),
            "order_type": params.get("orderType"),
            "zone_hash": str(params.get("zoneHash", "") or "").lower(),
            "offerer": str(params.get("offerer", "")).lower()}


def recent_listings(key, slug, after_ts):
    """新着の出品イベントだけを取る（速い確認用）。形が読めないものは捨てる"""
    d = os_req("GET", f"/events/collection/{slug}", key,
               {"event_type": "listing", "after": int(after_ts), "limit": 50})
    out = []
    for e in d.get("asset_events", []):
        try:
            asset = e.get("asset") or (e.get("nft") or {})
            if str(asset.get("contract", DUST_LOCK)).lower() != DUST_LOCK.lower():
                continue
            pay = e.get("payment") or {}
            dec = int(pay.get("decimals", 18))
            value = int(pay.get("quantity", 0))
            exp = e.get("expiration_date") or 0
            out.append({"order_hash": e.get("order_hash"), "token_id": int(asset.get("identifier")),
                        "amount": value / 10 ** dec, "currency": str(pay.get("symbol", "")).upper(),
                        "value_raw": value, "end": int(exp) if str(exp).isdigit() else 0,
                        "protocol_address": e.get("protocol_address") or "",
                        "offerer": str(e.get("maker", "")).lower(),
                        "ts": int(e.get("event_timestamp") or 0), "listed_ts": int(e.get("event_timestamp") or 0)})
        except Exception:
            continue
    return [p for p in out if p["order_hash"] and p["value_raw"] > 0]


def sale_events(key, slug, after_ts, max_pages=40):
    """成約イベントを過去にさかのぼって取る"""
    out, cursor = [], None
    for _ in range(max_pages):
        params = {"event_type": "sale", "after": int(after_ts), "limit": 50}
        if cursor:
            params["next"] = cursor
        d = os_req("GET", f"/events/collection/{slug}", key, params)
        for e in d.get("asset_events", []):
            try:
                asset = e.get("nft") or e.get("asset") or {}
                if str(asset.get("contract", DUST_LOCK)).lower() != DUST_LOCK.lower():
                    continue
                pay = e.get("payment") or {}
                out.append({"ts": int(e.get("event_timestamp") or 0), "token_id": int(asset.get("identifier")),
                            "amount": int(pay.get("quantity", 0)) / 10 ** int(pay.get("decimals", 18)),
                            "currency": str(pay.get("symbol", "")).upper(),
                            "buyer": str(e.get("buyer", "")).lower(), "seller": str(e.get("seller", "")).lower(),
                            "tx": e.get("transaction") or ""})
            except Exception:
                continue
        cursor = d.get("next")
        if not cursor:
            break
    return out


def owned_tokens(key, chain, slug, addr):
    """OpenSea から、このウォレットが持っている veDUST の番号を取る"""
    out, cursor = [], None
    for _ in range(10):
        params = {"collection": slug, "limit": 200}
        if cursor:
            params["next"] = cursor
        d = os_req("GET", f"/chain/{chain}/account/{addr}/nfts", key, params)
        for n in d.get("nfts", []):
            if str(n.get("contract", "")).lower() == DUST_LOCK.lower():
                out.append(int(n.get("identifier")))
        cursor = d.get("next")
        if not cursor:
            break
    return out


def last_buy(key, chain, token_id, me):
    """このウォレットがその veDUST を買った最新の成約 →（数量, 通貨, 時刻）"""
    d = os_req("GET", f"/events/chain/{chain}/contract/{DUST_LOCK}/nfts/{token_id}", key,
               {"event_type": "sale", "limit": 20})
    for e in d.get("asset_events", []):
        if str(e.get("buyer", "")).lower() == me.lower():
            pay = e.get("payment") or {}
            return (int(pay.get("quantity", 0)) / 10 ** int(pay.get("decimals", 18)),
                    str(pay.get("symbol", "")).upper(), int(e.get("event_timestamp") or 0))
    return None


def last_sale(key, chain, token_id, me):
    """このウォレットがその veDUST を売った最新の成約 →（数量, 通貨, 時刻）"""
    d = os_req("GET", f"/events/chain/{chain}/contract/{DUST_LOCK}/nfts/{token_id}", key,
               {"event_type": "sale", "limit": 20})
    for e in d.get("asset_events", []):
        if str(e.get("seller", "")).lower() == me.lower():
            pay = e.get("payment") or {}
            return (int(pay.get("quantity", 0)) / 10 ** int(pay.get("decimals", 18)),
                    str(pay.get("symbol", "")).upper(), int(e.get("event_timestamp") or 0))
    return None


def kyber(method, path, **kw):
    h = dict(HTTP_HEADERS, **{"X-Client-Id": "neverland-trader"})
    r = requests.request(method, f"{KYBER_API}{path}", headers=h, timeout=30, **kw)
    d = r.json() if r.content else {}
    if r.status_code >= 400 or d.get("code") not in (0, None):
        raise RuntimeError(f"KyberSwap {path} 失敗（{r.status_code}）: {str(d)[:300]}")
    return d.get("data") or {}


def collection_fees(st, key, slug):
    """出品時に必要な手数料（OpenSea手数料・ロイヤリティ）。1日1回取り直す"""
    c = st.get("fees")
    if c and time.time() - c["ts"] < 86400:
        return c["items"]
    d = os_req("GET", f"/collections/{slug}", key)
    items = [{"bps": int(round(float(f["fee"]) * 100)), "recipient": Web3.to_checksum_address(f["recipient"])}
             for f in d.get("fees", []) if f.get("required")]
    st["fees"] = {"ts": time.time(), "items": items}
    return items


STREAM_URLS = ["wss://stream-api.opensea.io/socket/websocket", "wss://stream.openseabeta.com/socket/websocket"]


def iso_ts(v):
    try:
        if isinstance(v, (int, float)):
            return float(v)
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0


def parse_stream_listing(msg):
    """Stream API の item_listed を、出品一覧と同じ形にする。読めなければ None"""
    p = (msg.get("payload") or {}).get("payload") or msg.get("payload") or {}
    nft_id = str(((p.get("item") or {}).get("nft_id")) or "")      # 例 monad/0xbb47.../24352
    parts = nft_id.split("/")
    if len(parts) < 3 or parts[1].lower() != DUST_LOCK.lower():
        return None
    pay = p.get("payment_token") or {}
    value = int(str(p.get("base_price") or "0"))
    dec = int(pay.get("decimals", 18))
    listed = iso_ts(p.get("listing_date") or p.get("event_timestamp") or (msg.get("payload") or {}).get("sent_at"))
    return {"order_hash": p.get("order_hash"), "token_id": int(parts[2]),
            "amount": value / 10 ** dec, "currency": str(pay.get("symbol", "")).upper(),
            "value_raw": value, "end": int(iso_ts(p.get("expiration_date")) or 0),
            "protocol_address": p.get("protocol_address") or "",
            "offerer": str((p.get("maker") or {}).get("address", "")).lower(),
            "listed_ts": listed, "via": "stream"}


class StreamListener(threading.Thread):
    """OpenSea のリアルタイム配信を受け取り、出品をキューに入れる（別スレッドで動く）"""
    def __init__(self, key, slug, q):
        super().__init__(daemon=True)
        self.key, self.slug, self.q = key, slug, q
        self.connected = False
        self.received = 0
        self.last_error = ""

    def run(self):
        from websockets.sync.client import connect as ws_connect
        backoff, attempt = 5, 0
        while True:
            url = STREAM_URLS[attempt % len(STREAM_URLS)]
            attempt += 1
            try:
                with ws_connect(f"{url}?token={self.key}&vsn=2.0.0", open_timeout=20,
                                additional_headers={"X-API-KEY": self.key}) as ws:
                    ref, topic = 1, f"collection:{self.slug}"
                    ws.send(json.dumps(["1", str(ref), topic, "phx_join", {}]))
                    last_hb = time.time()
                    while True:
                        if time.time() - last_hb > 25:
                            ref += 1
                            ws.send(json.dumps([None, str(ref), "phoenix", "heartbeat", {}]))
                            last_hb = time.time()
                        try:
                            raw = ws.recv(timeout=5)
                        except TimeoutError:
                            continue
                        msg = json.loads(raw)
                        if isinstance(msg, list) and len(msg) >= 5:      # 新形式 [join_ref, ref, topic, event, payload]
                            msg = {"topic": msg[2], "event": msg[3], "payload": msg[4]}
                        ev = msg.get("event")
                        if ev == "phx_reply" and str(msg.get("topic", "")).startswith("collection:"):
                            ok = (msg.get("payload") or {}).get("status") == "ok"
                            self.connected = ok
                            if not ok:
                                self.last_error = str(msg.get("payload"))[:200]
                                raise RuntimeError(f"購読を断られました: {self.last_error}")
                            backoff, attempt = 5, attempt - 1               # つながった接続先を使い続ける
                        elif ev == "item_listed":
                            r = parse_stream_listing(msg)
                            if r:
                                r["recv_ts"] = time.time()
                                self.received += 1
                                self.q.put(r)
            except Exception as e:
                self.connected = False
                self.last_error = f"{url.split('/')[2]}: {str(e)[:200]}"
                log(f"リアルタイム配信が切れました（{backoff}秒後に再接続）: {self.last_error}")
                time.sleep(backoff)
                if attempt % len(STREAM_URLS) == 0:
                    backoff = min(backoff * 2, 300)


# ---------------- ブロックチェーン ----------------
def connect():
    last = None
    for url in RPC_URLS:
        try:
            w3 = Web3(Web3.HTTPProvider(url, request_kwargs={"timeout": 20}))
            w3.eth.chain_id
            return w3
        except Exception as e:
            last = e
    raise RuntimeError(f"RPCに接続できませんでした: {last}")


def call_raw(w3, to, signature, types=(), values=()):
    from eth_abi import encode
    sel = bytes(Web3.keccak(text=signature))[:4]
    return bytes(w3.eth.call({"to": Web3.to_checksum_address(to), "data": "0x" + (sel + encode(list(types), list(values))).hex()}))


def call_uint(w3, signature, token_id, to=DUST_LOCK):
    raw = call_raw(w3, to, signature, ["uint256"], [token_id])
    return [int.from_bytes(raw[i:i + 32], "big") for i in range(0, len(raw), 32)]


def owner_of(w3, token_id):
    w = call_uint(w3, "ownerOf(uint256)", token_id)
    return Web3.to_checksum_address("0x" + w[0].to_bytes(32, "big")[-20:].hex())


def owner_or_gone(w3, token_id):
    """(v22) 持ち主のアドレス。NFTが存在しない（統合・解約で燃やされた）なら None。通信エラーなどはそのまま例外"""
    from web3.exceptions import ContractLogicError
    try:
        owner = owner_of(w3, token_id)
        if int(owner, 16) != 0:
            return owner
    except ContractLogicError:
        pass                                    # ownerOf が revert＝存在しない可能性が高い
    try:
        w = call_uint(w3, "locked(uint256)", token_id)
        amt = w[0] - (1 << 256) if w and w[0] >= (1 << 255) else (w[0] if w else 0)
        if amt > 0:
            raise RuntimeError(f"#{token_id}: 持ち主を読めないがロック量は残っている（{amt / 1e18:,.0f} DUST）")
    except ContractLogicError:
        pass
    return None


def voting_power(w3, token_id):
    for sig in ("balanceOfNFT(uint256)", "votingPower(uint256)", "getVotingPower(uint256)"):
        try:
            w = call_uint(w3, sig, token_id)
            if w:
                return w[0] / 1e18
        except Exception:
            continue
    return None


def locked(w3, token_id):
    """DustLock.locked(tokenId) → (DUST数量, 状態, 残り日数)。状態は 'days' / 'perm' / 'expired' / 'unknown'"""
    w = call_uint(w3, "locked(uint256)", token_id)
    if len(w) < 2:
        raise RuntimeError("locked() の戻り値が短い")
    amt = (w[0] - (1 << 256) if w[0] >= (1 << 255) else w[0]) / 1e18
    nowts = time.time()
    # 戻り値の中の「日時らしい値」のうち未来のものが解除日時（並び順が契約によって違うため全部見る）
    future = [x for x in w[1:] if nowts + 3600 < x < 4_000_000_000]
    if future:
        return amt, "days", (max(future) - nowts) / 86400
    flag = w[-1] if len(w) >= 3 and w[-1] in (0, 1) else None    # isPermanent（あれば）
    power = voting_power(w3, token_id)
    if power is None:
        status = "unknown"
    elif power == 0:
        status = "expired"
    elif amt > 0 and power >= amt * 0.9999 and flag != 0:
        status = "perm"                                           # 無期限は議決権＝DUST数量（減らない）
    else:
        status = "unknown"
    return amt, status, None


def lock_info(st, w3, token_id, force=False):
    st.pop("locks", None)                       # v8以前の誤判定を含む記録は捨てる
    cache = st.setdefault("locks_v9", {})
    c = cache.get(str(token_id))
    nowts = time.time()
    if c and not force and nowts - c["ts"] < CACHE_HOURS * 3600:
        days = (c["end"] - nowts) / 86400 if c["status"] == "days" else None
        if not (c["status"] == "days" and days is not None and days <= 0):
            return c["amt"], c["status"], days
    try:
        amt, status, days = locked(w3, token_id)
    except Exception as e:
        log(f"#{token_id}: ロック量を取得できず（{e}）")
        return None
    cache[str(token_id)] = {"amt": amt, "status": status,
                            "end": nowts + days * 86400 if days is not None else 0, "ts": nowts}
    return amt, status, days


HTTP_HEADERS = {"User-Agent": "Mozilla/5.0 (neverland-trader)", "accept": "application/json"}
GT_NETWORKS = ["monad", "monad-mainnet"]


def geckoterminal_price(token):
    last = None
    for net in list(GT_NETWORKS):
        try:
            r = requests.get(f"https://api.geckoterminal.com/api/v2/simple/networks/{net}/token_price/{token}",
                             headers=HTTP_HEADERS, timeout=20)
            r.raise_for_status()
            prices = ((r.json().get("data") or {}).get("attributes") or {}).get("token_prices") or {}
            px = float(prices.get(token.lower()) or 0)
            if px > 0:
                if GT_NETWORKS[0] != net:
                    GT_NETWORKS.remove(net)
                    GT_NETWORKS.insert(0, net)
                return px
            last = f"{net}: 価格なし"
        except Exception as e:
            last = f"{net}: {str(e)[:120]}"
    raise RuntimeError(f"GeckoTerminalに価格なし（{last}）")


def token_price(token):
    """DexScreener → GeckoTerminal の順に試す"""
    try:
        return dexscreener_price(token)
    except Exception as e1:
        try:
            return geckoterminal_price(token)
        except Exception as e2:
            raise RuntimeError(f"DexScreener: {str(e1)[:150]} ／ {str(e2)[:150]}")


def dexscreener_price(token):
    r = requests.get(f"https://api.dexscreener.com/latest/dex/tokens/{token}", headers=HTTP_HEADERS, timeout=20)
    r.raise_for_status()
    pairs = [p for p in (r.json().get("pairs") or []) if "monad" in str(p.get("chainId", "")).lower()
             and str(p.get("baseToken", {}).get("address", "")).lower() == token.lower()]
    if not pairs:
        raise RuntimeError(f"DexScreenerに価格なし: {token}")
    return float(max(pairs, key=lambda p: float((p.get("liquidity") or {}).get("usd") or 0))["priceUsd"])


def mon_price(w3):
    try:
        o = w3.eth.contract(address=Web3.to_checksum_address(AAVE_ORACLE), abi=ORACLE_ABI)
        px = o.functions.getAssetPrice(Web3.to_checksum_address(WMON)).call() / 1e8
        if px > 0:
            return px
    except Exception:
        pass
    return token_price(WMON)


def send_tx(w3, acct, tx):
    """署名して送り、結果を待つ。戻り値は (tx hash, 成功したか)"""
    tx = dict(tx)
    tx.setdefault("from", acct.address)
    tx.setdefault("value", 0)
    tx["chainId"] = w3.eth.chain_id
    if "gas" not in tx:
        tx["gas"] = int(w3.eth.estimate_gas(tx) * 1.2)       # Monadはガス上限分を請求されるので余裕は小さめ
    fill_fees(w3, tx)
    tx["nonce"] = w3.eth.get_transaction_count(acct.address, "pending")
    signed = acct.sign_transaction(tx)
    raw = getattr(signed, "raw_transaction", None) or getattr(signed, "rawTransaction")
    h = w3.eth.send_raw_transaction(raw)
    hx = "0x" + bytes(h).hex().removeprefix("0x")
    rec = w3.eth.wait_for_transaction_receipt(h, timeout=120)
    return hx, rec.get("status") == 1


def fill_fees(w3, tx):
    base = w3.eth.get_block("latest").get("baseFeePerGas") or w3.eth.gas_price
    try:
        prio = w3.eth.max_priority_fee
    except Exception:
        prio = 0
    tx["maxPriorityFeePerGas"] = prio
    tx["maxFeePerGas"] = base * 2 + prio


def fill_fees_fast(w3, tx):
    """購入用：優先料を多めに付けて、同じブロックの他の買い手より先に処理されやすくする"""
    base = w3.eth.get_block("latest").get("baseFeePerGas") or w3.eth.gas_price
    try:
        prio = w3.eth.max_priority_fee
    except Exception:
        prio = 0
    prio = max(prio * 3, base)
    tx["maxPriorityFeePerGas"] = prio
    tx["maxFeePerGas"] = base * 2 + prio


# ---------------- 購入（Seaport） ----------------
# OpenSea は購入用のデータ（Seaportという取引契約に渡す中身）を返してくれるので、
# それを確認・組み立てて、自分のウォレットで署名して送る
ADD_RCPT   = [("amount", "uint256"), ("recipient", "address")]
BASIC      = [("considerationToken", "address"), ("considerationIdentifier", "uint256"),
              ("considerationAmount", "uint256"), ("offerer", "address"), ("zone", "address"),
              ("offerToken", "address"), ("offerIdentifier", "uint256"), ("offerAmount", "uint256"),
              ("basicOrderType", "uint8"), ("startTime", "uint256"), ("endTime", "uint256"),
              ("zoneHash", "bytes32"), ("salt", "uint256"), ("offererConduitKey", "bytes32"),
              ("fulfillerConduitKey", "bytes32"), ("totalOriginalAdditionalRecipients", "uint256"),
              ("additionalRecipients", ("tuple[]", ADD_RCPT)), ("signature", "bytes")]
OFFER_ITEM = [("itemType", "uint8"), ("token", "address"), ("identifierOrCriteria", "uint256"),
              ("startAmount", "uint256"), ("endAmount", "uint256")]
CONS_ITEM  = OFFER_ITEM + [("recipient", "address")]
ORDER_PARAMS = [("offerer", "address"), ("zone", "address"), ("offer", ("tuple[]", OFFER_ITEM)),
                ("consideration", ("tuple[]", CONS_ITEM)), ("orderType", "uint8"),
                ("startTime", "uint256"), ("endTime", "uint256"), ("zoneHash", "bytes32"),
                ("salt", "uint256"), ("conduitKey", "bytes32"), ("totalOriginalConsiderationItems", "uint256")]
ORDER_COMPONENTS = ORDER_PARAMS[:-1] + [("counter", "uint256")]
ORDER      = [("parameters", ("tuple", ORDER_PARAMS)), ("signature", "bytes")]
ADV_ORDER  = [("parameters", ("tuple", ORDER_PARAMS)), ("numerator", "uint120"), ("denominator", "uint120"),
              ("signature", "bytes"), ("extraData", "bytes")]
CRITERIA   = [("orderIndex", "uint256"), ("side", "uint8"), ("index", "uint256"),
              ("identifier", "uint256"), ("criteriaProof", "bytes32[]")]
SEAPORT_FUNCS = {
    "fulfillBasicOrder": [("parameters", ("tuple", BASIC))],
    "fulfillBasicOrder_efficient_6GL6yc": [("parameters", ("tuple", BASIC))],
    "fulfillOrder": [("order", ("tuple", ORDER)), ("fulfillerConduitKey", "bytes32")],
    "fulfillAdvancedOrder": [("advancedOrder", ("tuple", ADV_ORDER)), ("criteriaResolvers", ("tuple[]", CRITERIA)),
                             ("fulfillerConduitKey", "bytes32"), ("recipient", "address")],
    "cancel": [("orders", ("tuple[]", ORDER_COMPONENTS))],
}


def abi_type(t):
    if isinstance(t, str):
        return t
    kind, comps = t
    inner = "(" + ",".join(abi_type(c[1]) for c in comps) + ")"
    return inner + ("[]" if kind == "tuple[]" else "")


def abi_value(t, v):
    if not isinstance(t, str):
        kind, comps = t
        if kind == "tuple[]":
            return [abi_value(("tuple", comps), x) for x in v]
        if isinstance(v, dict):
            missing = [n for n, _ in comps if n not in v]
            if missing:
                raise RuntimeError(f"取引データに項目がありません: {missing}")
            return tuple(abi_value(ct, v[n]) for n, ct in comps)
        return tuple(abi_value(ct, x) for (n, ct), x in zip(comps, v))
    if t.endswith("[]"):
        return [abi_value(t[:-2], x) for x in v]
    if t == "address":
        return Web3.to_checksum_address(v)
    if t.startswith("uint") or t.startswith("int"):
        return to_int(v)
    if t.startswith("bytes"):
        b = hexb(v)
        return b.rjust(32, b"\0") if t == "bytes32" else b
    return v


def encode_call(name, data):
    from eth_abi import encode
    inputs = SEAPORT_FUNCS[name]
    types = [abi_type(t) for _, t in inputs]
    sig = f"{name}({','.join(types)})"
    values = [abi_value(t, data[n]) for n, t in inputs]
    return sig, bytes(Web3.keccak(text=sig))[:4] + encode(types, values)


def build_calldata(tx):
    """OpenSea の transaction（function名と中身）から送信用データを作る。知らない形なら止める"""
    fn = str(tx.get("function", "")).replace(" ", "")
    name = fn.split("(")[0]
    if name not in SEAPORT_FUNCS or name == "cancel":
        raise RuntimeError(f"未対応の購入方法です: {fn[:80]}")
    data = tx.get("input_data") or {}
    sig, calldata = encode_call(name, data)
    if "(" in fn and fn != sig:
        raise RuntimeError(f"購入データの形が想定と違います: {fn[:200]}")
    suffix = tx.get("calldata_suffix")
    if suffix:
        calldata += hexb(suffix)
    return name, data, calldata


def check_order_matches(name, data, token_id, me):
    """購入データの中身が「veDUSTのこのNFTを、MONで払って、自分が受け取る」ものになっているか確認"""
    if name.startswith("fulfillBasicOrder"):
        p = data["parameters"]
        ok = (str(p["offerToken"]).lower() == DUST_LOCK.lower()
              and to_int(p["offerIdentifier"]) == token_id
              and str(p["considerationToken"]).lower() == ZERO_ADDR)
        if not ok:
            raise RuntimeError("購入データの中身（NFT・支払通貨）が出品と一致しません")
        return
    order = data.get("order") or data.get("advancedOrder")
    offers = order["parameters"]["offer"]
    if not any(str(o["token"]).lower() == DUST_LOCK.lower()
               and to_int(o["identifierOrCriteria"]) == token_id for o in offers):
        raise RuntimeError("購入データの中身（NFT）が出品と一致しません")
    rcpt = str(data.get("recipient", ZERO_ADDR)).lower()
    if rcpt not in (ZERO_ADDR, me.lower()):
        raise RuntimeError("購入したNFTの受取先が自分のウォレットではありません")


def fulfillment(key, chain, r, me):
    body = {"listing": {"hash": r["order_hash"], "chain": chain,
                        "protocol_address": r["protocol_address"] or SEAPORT_DEFAULT},
            "fulfiller": {"address": me}}
    return os_req("POST", "/listings/fulfillment_data", key, body=body)["fulfillment_data"]["transaction"]


def prepare_buy(w3, key, chain, r, acct):
    """購入トランザクションを作り、シミュレーションまで行う（送らない）"""
    me = acct.address
    tx = fulfillment(key, chain, r, me)
    to = Web3.to_checksum_address(tx["to"])
    if r["protocol_address"] and to.lower() != r["protocol_address"].lower():
        raise RuntimeError(f"送り先の契約が出品と違います: {to}")
    value = to_int(tx.get("value") or 0)
    if value > r["value_raw"] + 1:
        raise RuntimeError(f"支払額が出品価格より大きい: {value} > {r['value_raw']}")
    name, data, calldata = build_calldata(tx)
    check_order_matches(name, data, r["token_id"], me)
    t = {"from": me, "to": to, "value": value, "data": "0x" + calldata.hex(), "chainId": w3.eth.chain_id}
    gas = w3.eth.estimate_gas(t)            # ここで失敗＝このまま送っても失敗する取引
    t["gas"] = int(gas * 1.2)
    fill_fees_fast(w3, t)
    t["nonce"] = w3.eth.get_transaction_count(me, "pending")
    return t, name


# ---------------- ボット本体 ----------------
class Trader:
    def __init__(self):
        self.st = load_state()
        self.st.setdefault("seen", {})          # 判定済みの出品（order_hash → 時刻）
        self.st.setdefault("bought", [])        # 購入履歴
        self.st.setdefault("positions", {})     # 保有中（token_id → 情報）
        self.acct = None
        if PK:
            from eth_account import Account
            self.acct = Account.from_key(PK)
        self.w3 = connect()
        self.chain = "monad"
        self.key = api_key(self.st)
        self.slug = find_slug(self.st, self.key, self.chain)
        self.dust_px = self.mon_px = None
        self.px_ts = self.full_ts = self.sell_ts = self.px_try_ts = 0
        self.px_down = False
        self.last_event_ts = int(time.time()) - 120
        self.errors = 0
        self.q = queue.Queue()
        self.stream = StreamListener(self.key, self.slug, self.q)

    # ---- 価格 ----
    def refresh_prices(self, force=False):
        if not (force or time.time() - self.px_try_ts > PRICE_SECONDS):
            return
        self.px_try_ts = time.time()
        try:
            dust, mon = token_price(DUST), mon_price(self.w3)
        except Exception as ex:
            age = time.time() - self.px_ts
            if not self.px_down:
                self.px_down = True
                prev = f"直前の価格（{age / 60:.0f}分前）" if self.px_ts else "（まだ価格なし）"
                notify(f"⚠ DUST/MONの価格が取れません。{prev}で出品の見直しを続け、"
                       f"新しい価格が取れるまで購入は止めます\n```\n{str(ex)[:500]}\n```")
            if not self.px_ts or age > 3600:
                raise RuntimeError(f"価格が60分以上取れていません: {str(ex)[:300]}")
            return
        self.dust_px, self.mon_px, self.px_ts = dust, mon, time.time()
        if self.px_down:
            self.px_down = False
            notify("✅ 価格の取得が戻りました（購入も再開）")

    def price_fresh(self):
        return time.time() - self.px_ts < 600

    def usd(self, r):
        if r["currency"] in MON_SYMBOLS:
            return r["amount"] * self.mon_px
        if r["currency"] in STABLES:
            return r["amount"]
        return None

    # ---- 購入 ----
    def evaluate(self, r, force=False):
        price_usd = self.usd(r)
        if price_usd is None:
            return None
        info = lock_info(self.st, self.w3, r["token_id"], force=force)
        if info is None or info[0] <= 0:
            return None
        amt, status, days = info
        disc = (1 - price_usd / (amt * self.dust_px)) * 100
        return {**r, "price_usd": price_usd, "dust": amt, "status": status, "days": days, "discount": disc}

    def consider(self, listings):
        """出品の一覧から、買う条件を満たすものを探して処理する"""
        if not BUY_ENABLED:
            return                                      # (v16) 購入停止中
        if not self.price_fresh():
            return                                      # 価格が古いあいだは買わない（seen にも入れず、後で見直す）
        me = self.acct.address.lower() if self.acct else ""
        cands = []
        for r in listings:
            if r["order_hash"] in self.st["seen"] or r["offerer"] == me:
                continue
            e = self.evaluate(r)
            if e and e["discount"] >= buy_min_discount(e["dust"]):
                cands.append(e)
        for e in sorted(cands, key=lambda x: -x["discount"]):
            self.try_buy(e)

    def try_buy(self, r):
        t = now()
        self.st["seen"][r["order_hash"]] = t.isoformat()
        reasons = []
        if r["currency"] not in MON_SYMBOLS:
            reasons.append(f"MON以外の通貨（{r['currency']}）")
        if BUY_MAX_USD is not None and r["price_usd"] > BUY_MAX_USD:
            reasons.append(f"上限${BUY_MAX_USD:.0f}超え（${r['price_usd']:,.0f}）")
        if BUY_PERM_ONLY and r["status"] != "perm":
            reasons.append("無期限ロックではない")
        if r["end"] and r["end"] < time.time() + 30:
            reasons.append("出品の期限切れ間近")
        if reasons:
            log(f"#{r['token_id']}（割引{r['discount']:+.1f}%）は購入対象外: {'、'.join(reasons)}")
            return
        today = t.strftime("%Y-%m-%d")
        n_today = sum(1 for b in self.st["bought"] if b.get("day") == today and b.get("mode") == MODE)
        label = "🧪 ドライラン" if MODE == "dry" else "🛒 自動購入"
        url = f"https://opensea.io/assets/{self.chain}/{DUST_LOCK}/{r['token_id']}"
        if BUY_MAX_PER_DAY is not None and n_today >= BUY_MAX_PER_DAY:
            notify(f"⏸ {label}：本日の上限（{BUY_MAX_PER_DAY}件）に達したため見送り  #{r['token_id']} 割引{r['discount']:+.1f}%\n{url}")
            return

        # 購入直前にロック量を最新の値で確認し直す
        e = self.evaluate(r, force=True)
        if e is None or e["discount"] < buy_min_discount(e["dust"]) or (BUY_PERM_ONLY and e["status"] != "perm"):
            notify(f"{label}：#{r['token_id']} は最新の確認で条件外になったため見送り\n{url}")
            return
        r = e
        head = (f"#{r['token_id']}  割引 {r['discount']:+.1f}%  価格 {r['amount']:,.4g} MON（${r['price_usd']:,.2f}）"
                f"  ロック {r['dust']:,.2f} DUST（${r['dust'] * self.dust_px:,.2f}）")
        if not self.acct:
            notify(f"{label}：買う条件を満たした出品です（秘密鍵が未設定のためシミュレーションなし）\n```\n{head}\n```\n{url}")
            return
        try:
            held = self.pending_return_mon()    # (v23) USDC交換待ちの売上は購入に使わない
            need = r["value_raw"] / 1e18 + GAS_RESERVE_MON + held
            if LEND_MODE == "on":       # (v21) 手元が足りなければレンディングから引き出してから買う
                self.lend_check_safe(need_mon=need, why=f"#{r['token_id']} の購入に足りない分")
            bal = self.w3.eth.get_balance(self.acct.address) / 1e18
            if bal < need:
                raise RuntimeError(f"ウォレットの残高不足（{bal:,.4g} MON。価格＋ガス用{GAS_RESERVE_MON:g} MON"
                                   + (f"＋USDC交換待ち{held:,.4g} MON" if held else "") + "が必要）")
            tx, fname = prepare_buy(self.w3, self.key, self.chain, r, self.acct)
        except Exception as ex:
            lag = f"出品から約{time.time() - r['listed_ts']:.0f}秒後に購入を試みました（検知：{r.get('via', '確認')}）\n" if r.get("listed_ts") else ""
            why = "先に他の買い手に購入された（または取り下げられた）ようです\n" if "Order not valid" in str(ex) else ""
            notify(f"{label}：#{r['token_id']} の購入準備に失敗したため見送り\n{why}```\n{head}\n{lag}{str(ex)[:500]}\n```\n{url}")
            return
        rec = {"day": today, "mode": MODE, "token_id": r["token_id"], "order_hash": r["order_hash"],
               "price_mon": r["amount"], "price_usd": round(r["price_usd"], 4), "ts": t.isoformat()}
        if MODE == "dry":
            gas_mon = tx["gas"] * tx["maxFeePerGas"] / 1e18
            self.st["bought"].append({**rec, "result": "simulated"})
            self.open_position(r, virtual=True)
            notify(f"{label}：シミュレーション成功。本番ならこの出品を購入していました\n```\n{head}\n"
                   f"方法 {fname}  ガス上限 約{gas_mon:.4g} MON\n```\n{url}")
            return

        # ---- 本番：ここから先は取り消せない ----
        try:
            signed = self.acct.sign_transaction(tx)
            raw = getattr(signed, "raw_transaction", None) or getattr(signed, "rawTransaction")
            h = self.w3.eth.send_raw_transaction(raw)
            hx = "0x" + bytes(h).hex().removeprefix("0x")
            self.st["bought"].append({**rec, "tx": hx, "result": "sent"})
            save_state(self.st)                         # 途中で止まっても件数を数え漏らさない
            receipt = self.w3.eth.wait_for_transaction_receipt(h, timeout=120)
            ok = receipt.get("status") == 1
            got = False
            try:
                got = owner_of(self.w3, r["token_id"]).lower() == self.acct.address.lower()
            except Exception:
                pass
            self.st["bought"][-1]["result"] = "ok" if ok and got else ("tx_ok" if ok else "failed")
            if ok:
                self.open_position(r, virtual=False, tx=hx)
            mark = "✅ 購入完了" if ok and got else ("⚠ 取引は成功、NFTの受取は未確認" if ok else "❌ 購入失敗（取引が取り消されました。ガス代のみ消費）")
            notify(f"{mark}\n```\n{head}\n```\n{url}\nhttps://monadscan.com/tx/{hx}")
        except Exception as ex:
            notify(f"❌ 自動購入：#{r['token_id']} の送信中にエラー\n```\n{str(ex)[:600]}\n```\n{url}")

    # ---- 転売 ----
    def open_position(self, r, virtual, tx=None):
        self.st["positions"][str(r["token_id"])] = {
            "token_id": r["token_id"], "virtual": virtual, "buy_mon": r["amount"],
            "buy_usd": r["price_usd"], "buy_ts": time.time(), "buy_tx": tx,
            "protocol_address": r["protocol_address"] or SEAPORT_DEFAULT, "listings": []}

    def adopt_wallet_tokens(self):
        """ウォレットにある無期限 veDUST で、管理していないものを出品の対象に加える"""
        if not self.acct or MODE != "live":
            return
        me = self.acct.address
        for tid in owned_tokens(self.key, self.chain, self.slug, me):
            if str(tid) in self.st["positions"]:
                continue
            try:
                owner = owner_or_gone(self.w3, tid)
            except Exception as ex:
                log(f"#{tid} の持ち主を確かめられず: {ex}")
                continue
            if not owner or owner.lower() != me.lower():
                continue                                    # OpenSea の表示が古い（売却済み・統合で消えた）
            info = lock_info(self.st, self.w3, tid, force=True)
            if not info or info[1] != "perm" or info[0] <= 0:
                continue
            value = info[0] * self.dust_px
            how = "推定（ロック価値の30%引き）"
            own = True                                      # 買った記録がない＝Masaさんの財布から送られたもの
            buy_mon, buy_usd, buy_ts = None, value * 0.70, time.time()
            try:
                b = last_buy(self.key, self.chain, tid, me)
                if b and b[0] > 0:
                    buy_mon = b[0]
                    buy_usd = b[0] * self.mon_px if b[1] in MON_SYMBOLS else (b[0] if b[1] in STABLES else buy_usd)
                    how = f"成約記録 {b[0]:,.4g} {b[1]}"
                    own = False
            except Exception as ex:
                log(f"#{tid} の仕入れ値を取れず: {ex}")
                own = None                                  # 判定できない（次回の起動時に確かめ直す）
            self.st["positions"][str(tid)] = {
                "token_id": tid, "virtual": False, "buy_mon": buy_mon if buy_mon else buy_usd / self.mon_px,
                "buy_usd": buy_usd, "buy_ts": buy_ts, "buy_tx": None, "adopted": True, "own": own,
                "protocol_address": self.st.get("seaport") or SEAPORT_DEFAULT, "listings": []}
            save_state(self.st)
            notify(f"📥 ウォレットの veDUST を出品の管理に加えました：#{tid}\n```\n"
                   f"ロック {info[0]:,.0f} DUST（${value:,.2f}）／ 仕入れ値 ${buy_usd:,.2f}（{how}）\n"
                   + (f"売れたら手取りを USDC に替えて {RETURN_ADDRESS[:10]}… に送ります\n" if own and self.return_on() else "")
                   + "```\n"
                   f"https://opensea.io/assets/{self.chain}/{DUST_LOCK}/{tid}")

    # ---- 売上の還流（v14） ----
    def return_on(self):
        return bool(RETURN_ADDRESS) and not RETURN_ADDRESS.startswith("INVALID")

    def check_own_flags(self):
        """v13 で管理に加えた veDUST に「Masaさんの財布から来たものか」の印を付ける"""
        for pos in self.st["positions"].values():
            if pos.get("adopted") and pos.get("own") is None:
                try:
                    pos["own"] = last_buy(self.key, self.chain, pos["token_id"], self.acct.address) is None
                except Exception as ex:
                    log(f"#{pos['token_id']} の仕入れ記録を確かめられず: {ex}")

    def queue_return(self, pos):
        tid = pos["token_id"]
        last = pos["listings"][-1] if pos["listings"] else None
        mon, how = None, ""
        try:
            s = last_sale(self.key, self.chain, tid, self.acct.address)
            if s and s[1] == "MON":
                mon, how = s[0], "成約記録"
            elif s:
                notify(f"⚠ #{tid} の代金が {s[1]} で支払われたため、自動の USDC 交換はしません（ウォレットに残ります）")
                return
        except Exception as ex:
            log(f"#{tid} の成約記録を取れず: {ex}")
        if mon is None and last:
            mon, how = last["price_mon"], "直近の出品価格"
        if not mon:
            notify(f"⚠ #{tid} の売値が分からないため、USDC への交換はしません（ウォレットに残ります）")
            return
        net = mon * (1 - self.fee_rate()) * min(1.0, max(0.0, pos.get("own_frac", 1.0)))   # (v22) 統合で混ざった分
        self.st.setdefault("returns", []).append({"token_id": tid, "mon": net, "gross_mon": mon, "how": how,
                                                  "ts": time.time(), "tries": 0, "next_ts": 0})
        save_state(self.st)

    def pending_return_mon(self):
        """(v23) USDC に替える予定でまだ替えていない売上のMON"""
        if not self.return_on():
            return 0.0
        return sum(r.get("mon", 0) for r in (self.st.get("returns") or []))

    def process_returns(self):
        pend = self.st.get("returns") or []
        if not pend or not self.return_on() or not self.acct:
            return
        for r in pend:                              # (v23) v22で止めた分もやり直しの対象に戻す
            if r.pop("stopped", None):
                r["next_ts"] = 0
                r["tries"] = 0
        due = [r for r in pend if time.time() >= r.get("next_ts", 0)]
        if not due:
            return
        r = due[0]                                  # (v23) 待ち中の分があっても、時間の来た分から進める
        tid, mon = r["token_id"], r["mon"]
        head = f"#{tid} の手取り {mon:,.4g} MON（売値 {r['gross_mon']:,.4g} MON・{r['how']}）"
        try:
            if not self.price_fresh():
                raise RuntimeError("MON価格が古いので待ちます")
            if LEND_MODE == "on":       # (v21) 足りなければレンディングから引き出す
                self.lend_check_safe(need_mon=mon + GAS_RESERVE_MON, why=f"#{tid} の売上をUSDCに替えるため")
            bal = self.w3.eth.get_balance(self.acct.address) / 1e18
            if bal < mon + GAS_RESERVE_MON:
                raise RuntimeError(f"ウォレットのMONが足りません（残高 {bal:,.4g}・必要 {mon + GAS_RESERVE_MON:,.4g}）")
            amount_in = int(mon * 1e18)
            route = kyber("GET", "/routes", params={"tokenIn": NATIVE, "tokenOut": USDC, "amountIn": str(amount_in)})
            rs = route["routeSummary"]
            expect = mon * self.mon_px
            out = int(rs["amountOut"]) / 1e6
            if out < expect * RETURN_MIN_RATIO:
                raise RuntimeError(f"交換レートが悪い（受取 {out:,.2f} USDC・目安 ${expect:,.2f}）")
            if MODE != "live":
                notify(f"🧪 ドライラン：本番なら {head} を {out:,.2f} USDC に替えて {RETURN_ADDRESS} に送ります")
                pend.remove(r)
                return
            b = kyber("POST", "/route/build", json={"routeSummary": rs, "sender": self.acct.address,
                                                   "recipient": RETURN_ADDRESS,
                                                   "slippageTolerance": RETURN_SLIPPAGE_BPS})
            router = Web3.to_checksum_address(b["routerAddress"])
            if router.lower() != str(route.get("routerAddress", router)).lower():
                raise RuntimeError("交換先の契約アドレスが食い違うので中止しました")
            value = int(b.get("transactionValue") or 0)
            if value != amount_in:
                raise RuntimeError(f"送るMONの量が食い違うので中止しました（{value} ≠ {amount_in}）")
            if int(b["amountOut"]) / 1e6 < expect * RETURN_MIN_RATIO:
                raise RuntimeError(f"交換レートが悪い（受取 {int(b['amountOut']) / 1e6:,.2f} USDC・目安 ${expect:,.2f}）")
            hx, ok = send_tx(self.w3, self.acct, {"to": router, "data": b["data"], "value": value})
            if not ok:
                raise RuntimeError(f"交換の取引が失敗しました https://monadscan.com/tx/{hx}")
            pend.remove(r)
            retried = f"（{r.get('tries', 0)}回の失敗のあと成功）" if r.get("tries") else ""
            notify(f"💵 {head} を約 {int(b['amountOut']) / 1e6:,.2f} USDC に替えて {RETURN_ADDRESS} に送りました{retried}\n"
                   f"https://monadscan.com/tx/{hx}")
        except Exception as ex:
            r["tries"] = r.get("tries", 0) + 1
            wait = min(RETURN_RETRY_SEC * 2 ** (r["tries"] - 1), RETURN_RETRY_MAX_SEC)
            r["next_ts"] = time.time() + wait
            if r["tries"] == 1:
                r["warn_ts"] = time.time()
                notify(f"⚠ {head} の USDC 交換に失敗。10分後から間隔をあけて（最大6時間おき）成功するまでやり直します。"
                       f"MONはウォレットに確保しています\n```\n{str(ex)[:500]}\n```")
            elif time.time() - r.get("warn_ts", 0) >= RETURN_REMIND_SEC:
                r["warn_ts"] = time.time()
                notify(f"⚠ {head} の USDC 交換はまだ成功していません（{r['tries']}回失敗・次は約{wait / 3600:.1f}時間後）。"
                       f"MONはウォレットに確保しています\n```\n{str(ex)[:500]}\n```")
            else:
                log(f"#{tid} の USDC 交換に失敗（{r['tries']}回目・次は{wait / 60:.0f}分後）: {str(ex)[:200]}")
        save_state(self.st)

    def fee_rate(self):
        return sum(f["bps"] for f in collection_fees(self.st, self.key, self.slug)) / 10000

    def target_usd(self, pos):
        """今出すべき価格（USD）と、その内訳"""
        info = lock_info(self.st, self.w3, pos["token_id"])
        if info is None:
            return None
        value = info[0] * self.dust_px
        if value <= 0:
            raise RuntimeError(f"ロック量が0のため価格を決められません（解約・統合済みの可能性）")
        steps = int((time.time() - pos["buy_ts"]) // (SELL_STEP_HOURS * 3600))
        disc = SELL_START_DISC_PCT + SELL_STEP_PCT * steps
        ladder = value * (1 - disc / 100)
        floor = pos["buy_usd"] * (1 + SELL_FLOOR_PCT / 100)
        if SELL_FLOOR_BASIS == "net":
            floor = floor / (1 - self.fee_rate())
        if not SELL_FLOOR_ON:
            floor = 0.0
        price = max(ladder, floor)
        return {"usd": price, "value": value, "disc": (1 - price / value) * 100, "at_floor": ladder <= floor,
                "floor": floor, "step": steps}

    def review_positions(self):
        for tid, pos in list(self.st["positions"].items()):
            if time.time() < pos.get("retry_ts", 0):
                continue                                        # (v20) 失敗後の待ち時間中
            try:
                self.review_one(pos)
                pos.pop("retry_ts", None)
                pos.pop("fails", None)
            except Exception as ex:
                fails = pos.get("fails", 0) + 1
                pos["fails"] = fails
                pos["retry_ts"] = time.time() + min(60 * 2 ** (fails - 1), 1800)
                save_state(self.st)
                err = str(ex)[:700]
                log(f"#{tid} の出品見直しでエラー: {err}")
                warned = self.st.setdefault("sell_warned", {})
                last = warned.get(str(tid)) or {}
                if last.get("err") != err[:200] or time.time() - last.get("ts", 0) > 6 * 3600:
                    warned[str(tid)] = {"err": err[:200], "ts": time.time()}
                    notify(f"⚠ #{tid} を出品できませんでした（1分→2分→4分…最大30分おきに再試行します。NFTはウォレットにあります）\n```\n{err}\n```")

    def drop_gone(self, pos):
        """(v22) 消えたNFTを管理から外し、統合先が分かれば仕入れ値などを引き継ぐ"""
        tid = pos["token_id"]
        cache = self.st.get("locks_v9", {})
        gone_amt = (cache.get(str(tid)) or {}).get("amt") or 0
        target, grew = None, 0
        for k, other in self.st["positions"].items():
            if k == str(tid) or other.get("virtual"):
                continue
            before = (cache.get(k) or {}).get("amt")
            info = lock_info(self.st, self.w3, other["token_id"], force=True)
            if not info or before is None:
                continue
            d = info[0] - before
            if d > 1 and d > grew:
                target, grew = other, d
        del self.st["positions"][str(tid)]
        cache.pop(str(tid), None)
        self.st.get("sell_warned", {}).pop(str(tid), None)
        line = f"⚠ #{tid} はもう存在しません（統合か解約で消えたNFT）。転売の管理から外しました"
        if target:
            new_amt = cache[str(target["token_id"])]["amt"]
            old_amt = new_amt - grew
            def own_dust(p, amt):
                return amt * (p.get("own_frac", 1.0) if p.get("own") else 0.0)
            own_total = own_dust(target, old_amt) + own_dust(pos, grew)
            target["buy_usd"] = (target.get("buy_usd") or 0) + (pos.get("buy_usd") or 0)
            target["buy_mon"] = (target.get("buy_mon") or 0) + (pos.get("buy_mon") or 0)
            if own_total > 0:
                target["own"] = True
                target["own_frac"] = min(1.0, own_total / new_amt)
            target["force_relist"] = True
            target.pop("retry_ts", None)
            line += (f"\n統合先は #{target['token_id']}（ロック {old_amt:,.0f} → {new_amt:,.0f} DUST）と判断し、"
                     f"仕入れ値を合算（${target['buy_usd']:,.2f}）。古い出品を取り消して新しい価格で出し直します")
            if target.get("own") and target.get("own_frac", 1.0) < 0.999:
                line += f"\n売れたら手取りのうち {target['own_frac'] * 100:.0f}%（Masaさんの分のDUST）を USDC で送ります"
        elif gone_amt:
            line += f"（ロック {gone_amt:,.0f} DUST）。統合先はボットの管理外のNFTでした"
        save_state(self.st)
        notify(line)

    def review_one(self, pos):
        tid = pos["token_id"]
        url = f"https://opensea.io/assets/{self.chain}/{DUST_LOCK}/{tid}"
        if pos["virtual"]:
            if MODE == "live" or time.time() - pos["buy_ts"] > 7 * 86400:
                del self.st["positions"][str(tid)]
                return
        else:
            owner = owner_or_gone(self.w3, tid)
            if owner is None:                                   # (v22) 統合・解約でNFTが消えた
                self.drop_gone(pos)
                return
            if owner.lower() != self.acct.address.lower() and not pos["listings"]:
                notify(f"⚠ #{tid} はウォレットにありません（出品前）。転売の管理から外します\n{url}")
                del self.st["positions"][str(tid)]
                return
            if owner.lower() != self.acct.address.lower():
                last = pos["listings"][-1] if pos["listings"] else None
                sold = f"直近の出品 {last['price_mon']:,.4g} MON（約${last['usd']:,.2f}）" if last else "出品記録なし"
                notify(f"💰 売却を確認：#{tid}（購入 {pos['buy_mon']:,.4g} MON・${pos['buy_usd']:,.2f}）\n{sold}\n"
                       f"手数料・ロイヤリティ約{self.fee_rate() * 100:.1f}%差し引き後が手取りです\n{url}")
                if pos.get("own") and self.return_on():
                    self.queue_return(pos)
                del self.st["positions"][str(tid)]
                return
        tg = self.target_usd(pos)
        if tg is None:
            return
        want_mon = float(round_sig_down(tg["usd"] / self.mon_px))   # (v20) OpenSeaの刻み（上3桁）に切り下げ
        tg["usd"] = want_mon * self.mon_px
        tg["disc"] = (1 - tg["usd"] / tg["value"]) * 100
        cur = pos["listings"][-1] if pos["listings"] else None
        need_cancel = False
        if cur and pos.pop("force_relist", False):
            need_cancel = True                                  # (v22) 統合でロック量が増えた：古い安い出品を取り消して出し直す
        elif cur and pos.get("relist_ver") != "v16":
            need_cancel = True                                  # (v16) 起動後1回、割引率の変更に合わせて全出品を取り消して出し直す
        elif cur:
            below_floor = cur["price_mon"] * self.mon_px < tg["floor"] * 0.99      # MON安で下限割れ
            if below_floor or want_mon > cur["price_mon"] * (1 + SELL_RAISE_PCT / 100):
                need_cancel = True                              # 値上げ：古い安い出品を取り消してから出し直す
            elif tg["step"] > cur.get("step", -1) and want_mon < cur["price_mon"] * 0.995:
                pass                                            # 値下げの時刻：新しい出品を出すだけ（古い高い出品は残っても害はない）
            elif want_mon < cur["price_mon"] * (1 - SELL_LOWER_PCT / 100):
                pass                                            # DUST安・MON高で目標が下がった：安い価格で出し直す
            else:
                return
        if not SELL_STEP_PCT:
            tag = "（下限）" if tg["at_floor"] else "（出し直し）" if cur else "（初回）"
        else:
            tag = "（下限）" if tg["at_floor"] else f"（値下げ{tg['step']}回目）" if tg["step"] else "（初回）"
        msg = (f"#{tid}  {want_mon:,.4g} MON（${tg['usd']:,.2f}・割引{tg['disc']:.1f}%）{tag}\n"
               f"ロック価値 ${tg['value']:,.2f} ／ 購入 ${pos['buy_usd']:,.2f}"
               + (f" ／ 下限 ${tg['floor']:,.2f}" if SELL_FLOOR_ON else ""))
        if pos["virtual"] or MODE != "live" or not SELL_ENABLED:
            if need_cancel:
                pos["listings"] = []
            pos["listings"].append({"price_mon": want_mon, "usd": tg["usd"], "ts": time.time(),
                                    "step": tg["step"], "virtual": True})
            pos["relist_ver"] = "v16"
            notify(f"🧪 ドライラン：本番ならこの価格で出品します{'（古い出品を取り消して出し直し）' if need_cancel else ''}\n```\n{msg}\n```")
            return
        if need_cancel:
            self.cancel_listings(pos)
        self.create_listing(pos, want_mon, tg["usd"], tg["step"])
        pos["relist_ver"] = "v16"
        notify(f"🏷 出品しました\n```\n{msg}\n```\n{url}")

    def learn_market(self, listings):
        """Monad上の実際の出品から、使われている conduitKey と Seaport の契約アドレスを覚える"""
        keys, seas, forms = {}, {}, {}
        for r in listings:
            if r.get("zone") and r.get("order_type") is not None:
                f = (r["zone"], int(r["order_type"]), r.get("zone_hash") or ZERO32)
                forms[f] = forms.get(f, 0) + 1
            if r.get("conduit_key"):
                keys[r["conduit_key"]] = keys.get(r["conduit_key"], 0) + 1
            if r.get("protocol_address"):
                seas[r["protocol_address"].lower()] = seas.get(r["protocol_address"].lower(), 0) + 1
        if keys:
            self.st["conduit_key"] = max(keys, key=keys.get)
        if seas:
            self.st["seaport"] = Web3.to_checksum_address(max(seas, key=seas.get))
        if forms:
            z, ot, zh = max(forms, key=forms.get)
            self.st["listing_form"] = {"zone": Web3.to_checksum_address(z), "order_type": ot,
                                       "zone_hash": zh if len(zh) == 66 else ZERO32}

    def seaport_info(self):
        """Seaport.information() → (バージョン, コンジット管理契約のアドレス)"""
        if not getattr(self, "_sp_info", None):
            from eth_abi import decode
            seaport = self.st.get("seaport") or SEAPORT_DEFAULT
            raw = call_raw(self.w3, seaport, "information()")
            if len(raw) < 96:
                raise RuntimeError(f"Seaport の情報を読めません（{seaport}）")
            version, _, controller = decode(["string", "bytes32", "address"], raw)
            self._sp_info = (version, Web3.to_checksum_address(controller))
        return self._sp_info

    def conduit(self):
        """(conduitKey, 承認を与える先のアドレス)。conduitKey が 0 なら Seaport 自身に承認する"""
        key = self.st.get("conduit_key") or ZERO32
        seaport = self.st.get("seaport") or SEAPORT_DEFAULT
        if int(key, 16) == 0:
            return ZERO32, Web3.to_checksum_address(seaport)
        controller = self.seaport_info()[1]
        raw = call_raw(self.w3, controller, "getConduit(bytes32)", ["bytes32"], [hexb(key)])
        if len(raw) < 64:
            raise RuntimeError(f"コンジット管理契約 {controller} から key {key} の情報を読めません")
        addr = Web3.to_checksum_address("0x" + raw[12:32].hex())
        exists = int.from_bytes(raw[32:64], "big") == 1
        if not exists:
            raise RuntimeError(f"出品に使うコンジットが見つかりません（key {key}）")
        return key, addr

    def ensure_approval(self):
        _, operator = self.conduit()
        ok = call_raw(self.w3, DUST_LOCK, "isApprovedForAll(address,address)", ["address", "address"],
                      [self.acct.address, operator])
        if int.from_bytes(ok[-32:], "big") == 1:
            return
        from eth_abi import encode
        data = bytes(Web3.keccak(text="setApprovalForAll(address,bool)"))[:4] + encode(["address", "bool"], [operator, True])
        hx, success = send_tx(self.w3, self.acct, {"to": Web3.to_checksum_address(DUST_LOCK), "data": "0x" + data.hex()})
        if not success:
            raise RuntimeError(f"OpenSeaへの出品許可（承認）に失敗: {hx}")
        notify(f"🔑 OpenSeaで出品できるよう veDUST の承認を行いました\nhttps://monadscan.com/tx/{hx}")

    def create_listing(self, pos, price_mon, usd, step):
        self.ensure_approval()
        seaport = Web3.to_checksum_address(pos["protocol_address"])
        total = int(round_sig_down(price_mon) * 10 ** 18)          # (v20) 小数誤差なしで上3桁ちょうどの wei
        fees = collection_fees(self.st, self.key, self.slug)
        cons, fee_sum = [], 0
        for f in fees:
            amt = total * f["bps"] // 10000
            fee_sum += amt
            cons.append({"itemType": 0, "token": ZERO_ADDR, "identifierOrCriteria": "0",
                         "startAmount": str(amt), "endAmount": str(amt), "recipient": f["recipient"]})
        cons.insert(0, {"itemType": 0, "token": ZERO_ADDR, "identifierOrCriteria": "0",
                        "startAmount": str(total - fee_sum), "endAmount": str(total - fee_sum),
                        "recipient": self.acct.address})
        counter = int.from_bytes(call_raw(self.w3, seaport, "getCounter(address)", ["address"], [self.acct.address])[:32], "big")
        start = int(time.time()) - 60
        form = self.st.get("listing_form") or {"zone": ZERO_ADDR, "order_type": 0, "zone_hash": ZERO32}
        comp = {"offerer": self.acct.address, "zone": form["zone"],
                "offer": [{"itemType": 2, "token": Web3.to_checksum_address(DUST_LOCK),
                           "identifierOrCriteria": str(pos["token_id"]), "startAmount": "1", "endAmount": "1"}],
                "consideration": cons, "orderType": form["order_type"], "startTime": str(start),
                "endTime": str(start + SELL_LISTING_DAYS * 86400), "zoneHash": form["zone_hash"],
                "salt": str(random.getrandbits(128)), "conduitKey": self.conduit()[0], "counter": str(counter)}
        sig = self.sign_order(seaport, comp)
        params = {k: v for k, v in comp.items() if k != "counter"}
        params["totalOriginalConsiderationItems"] = len(cons)
        params["counter"] = comp["counter"]
        d = os_req("POST", f"/orders/{self.chain}/seaport/listings", self.key,
                   body={"parameters": params, "signature": sig, "protocol_address": seaport})
        h = ((d.get("order") or {}).get("order_hash")) or d.get("order_hash")
        pos["listings"].append({"price_mon": price_mon, "usd": usd, "ts": time.time(), "order_hash": h, "step": step,
                                "components": comp})
        save_state(self.st)

    def sign_order(self, seaport, comp):
        types = {
            "EIP712Domain": [{"name": "name", "type": "string"}, {"name": "version", "type": "string"},
                             {"name": "chainId", "type": "uint256"}, {"name": "verifyingContract", "type": "address"}],
            "OrderComponents": [{"name": n, "type": "OfferItem[]" if n == "offer" else "ConsiderationItem[]"
                                 if n == "consideration" else t} for n, t in ORDER_COMPONENTS],
            "OfferItem": [{"name": n, "type": t} for n, t in OFFER_ITEM],
            "ConsiderationItem": [{"name": n, "type": t} for n, t in CONS_ITEM],
        }
        msg = abi_dict(("tuple", ORDER_COMPONENTS), comp)
        full = {"types": types, "primaryType": "OrderComponents",
                "domain": {"name": "Seaport", "version": self.seaport_info()[0], "chainId": self.w3.eth.chain_id,
                           "verifyingContract": seaport},
                "message": msg}
        from eth_account import Account
        from eth_account.messages import encode_typed_data
        signed = Account.sign_message(encode_typed_data(full_message=full), PK)
        return "0x" + bytes(signed.signature).hex().removeprefix("0x")

    def cancel_listings(self, pos):
        comps = [L["components"] for L in pos["listings"] if L.get("components")]
        if not comps:
            return
        seaport = Web3.to_checksum_address(pos["protocol_address"])
        _, data = encode_call("cancel", {"orders": comps})
        hx, ok = send_tx(self.w3, self.acct, {"to": seaport, "data": "0x" + data.hex()})
        if not ok:
            raise RuntimeError(f"出品の取り消しに失敗: {hx}")
        pos["listings"] = [L for L in pos["listings"] if not L.get("components")]
        log(f"#{pos['token_id']} の古い出品を取り消しました {hx}")

    def preflight(self):
        """起動時の事前確認（取引に使う契約がMonad上にあるか、手数料、承認の状態）"""
        lines = []
        listings = all_listings(self.key, self.slug)
        self.learn_market(listings)
        lines.append(f"OpenSeaの出品 {len(listings)}件を読めました")
        try:
            ev = recent_listings(self.key, self.slug, time.time() - 7 * 86400)
            lines.append(f"新着イベント 読める（直近7日 {len(ev)}件）")
        except Exception as ex:
            lines.append(f"新着イベント ★読めない（3分ごとの全件確認で代用）: {str(ex)[:120]}")
        seaport = self.st.get("seaport") or SEAPORT_DEFAULT
        ok = len(self.w3.eth.get_code(Web3.to_checksum_address(seaport))) > 0
        lines.append(f"Seaport {seaport[:10]}… {'あり' if ok else '★見つからない'}")
        try:
            ver, ctl = self.seaport_info()
            lines.append(f"Seaport バージョン {ver}・コンジット管理 {ctl[:10]}…")
        except Exception as ex:
            lines.append(f"Seaport の情報 ★読めない: {str(ex)[:120]}")
        try:
            key, operator = self.conduit()
            lines.append(f"出品のコンジット key {key[:12]}… → {operator[:10]}…")
        except Exception as ex:
            operator = None
            lines.append(f"出品のコンジット ★確認できない（key {str(self.st.get('conduit_key'))[:20]}…）: {str(ex)[:150]}")
        form = self.st.get("listing_form")
        lines.append(f"出品の形式 zone {form['zone'][:10]}…・orderType {form['order_type']}" if form
                     else "出品の形式 ★実際の出品から読めない（zoneなしで出します）")
        fees = collection_fees(self.st, self.key, self.slug)
        lines.append("出品手数料 " + " + ".join(f"{f['bps'] / 100:g}%" for f in fees) + f"（計{self.fee_rate() * 100:g}%）")
        if self.acct and operator:
            ok = call_raw(self.w3, DUST_LOCK, "isApprovedForAll(address,address)", ["address", "address"],
                          [self.acct.address, operator])
            lines.append("出品の承認 " + ("済み" if int.from_bytes(ok[-32:], "big") == 1 else "未（初回の出品時に自動で行います）"))
        for tid in list(self.st.get("positions", {}))[:8]:
            try:
                amt, status, days = lock_info(self.st, self.w3, int(tid), force=True)
                lines.append(f"保有 #{tid} {amt:,.0f} DUST " + ({"perm": "無期限", "expired": "ロック切れ", "unknown": "期間不明"}.get(status) or f"期限付き 残り{days:.0f}日"))
            except Exception as ex:
                lines.append(f"保有 #{tid} ロック確認できず: {str(ex)[:80]}")
        if RETURN_ADDRESS.startswith("INVALID"):
            lines.append(f"還流先 ★RETURN_ADDRESS がアドレスの形になっていません: {RETURN_ADDRESS[8:]}")
        elif RETURN_ADDRESS:
            try:
                q = kyber("GET", "/routes", params={"tokenIn": NATIVE, "tokenOut": USDC, "amountIn": str(10 ** 20)})
                lines.append(f"還流先 {RETURN_ADDRESS[:10]}…（KyberSwap 100 MON → {int(q['routeSummary']['amountOut']) / 1e6:,.2f} USDC）")
            except Exception as ex:
                lines.append(f"還流先 {RETURN_ADDRESS[:10]}…（KyberSwap ★見積もり失敗: {str(ex)[:120]}）")
            self.check_own_flags()
            own = [p["token_id"] for p in self.st["positions"].values() if p.get("own")]
            if own:
                lines.append("売れたら還流する保有 " + ", ".join(f"#{t}" for t in own))
        else:
            lines.append("還流 なし（RETURN_ADDRESS 未設定）")
        if LEND_MODE == "off":
            lines.append("レンディング off（LEND_ENABLED=on で、手元の余りを預けて利息を得る）")
        else:
            try:
                ok = all(len(self.w3.eth.get_code(Web3.to_checksum_address(a))) > 0 for a in (LEND_POOL, LEND_GATEWAY, LEND_NTOKEN))
                apy, cash = self.lend_rates()
                lent = self.lend_balance_raw() / 1e18 if self.acct else 0
                lines.append(f"レンディング {LEND_MODE}（手元に{LEND_KEEP_MON:,.0f} MONを残し、余りを預ける）"
                             + ("" if ok else " ★契約が見つからない"))
                lines.append(f"  預け入れ {lent:,.2f} MON・年利 {apy:.2f}%・市場で引き出せる残り {cash:,.0f} MON")
            except Exception as ex:
                lines.append(f"レンディング ★確認できない: {str(ex)[:150]}")
        if TEST_MIN_DISCOUNT and MODE == "dry":
            lines.append(f"★テスト中：割引{BUY_MIN_DISCOUNT_PCT:g}%以上で購入判定（ドライランのみ）")
        notify("🔍 事前確認\n```\n" + "\n".join(lines) + "\n```")

    # ---- レンディング（v21〜） ----
    def lend_balance_raw(self):
        """預け入れ残高（nWMON。利息込みのMON量、18桁の整数）"""
        return int.from_bytes(call_raw(self.w3, LEND_NTOKEN, "balanceOf(address)", ["address"], [self.acct.address])[-32:], "big")

    def lend_rates(self):
        """(預け入れの年利%, いますぐ引き出せる市場全体のMON)"""
        r = call_raw(self.w3, LEND_DATA_PROVIDER, "getReserveData(address)", ["address"], [WMON])
        rate = int.from_bytes(r[5 * 32:6 * 32], "big") / 1e27
        apy = ((1 + rate / 31536000) ** 31536000 - 1) * 100
        cash = int.from_bytes(call_raw(self.w3, WMON, "balanceOf(address)", ["address"], [LEND_NTOKEN])[-32:], "big") / 1e18
        return apy, cash

    def lend_keep(self):
        """手元に残す量＝LEND_KEEP_MON＋USDCに替える予定の売上"""
        return LEND_KEEP_MON + self.pending_return_mon()

    def lend_send(self, func, types, values, value=0):
        from eth_abi import encode
        data = bytes(Web3.keccak(text=func))[:4] + encode(types, values)
        hx, ok = send_tx(self.w3, self.acct, {"to": Web3.to_checksum_address(LEND_GATEWAY if "ETH" in func else LEND_NTOKEN),
                                              "data": "0x" + data.hex(), "value": value})
        if not ok:
            raise RuntimeError(f"取引が失敗しました https://monadscan.com/tx/{hx}")
        return hx

    def lend_move(self, kind, amount_mon, why, all_out=False):
        """kind: deposit / withdraw。all_out=True なら預け入れを全額引き出す"""
        me, pool, gw = self.acct.address, Web3.to_checksum_address(LEND_POOL), Web3.to_checksum_address(LEND_GATEWAY)
        verb = "預け" if kind == "deposit" else "引き出し"
        if MODE != "live":
            if time.time() - getattr(self, "lend_dry_ts", 0) > 3600:
                self.lend_dry_ts = time.time()
                notify(f"🏦（ドライラン）本番ならレンディングから {amount_mon:,.0f} MON を{verb}ます（{why}）")
            return False
        amt = int(amount_mon * 1e18)
        if kind == "deposit":
            hx = self.lend_send("depositETH(address,address,uint16)", ["address", "address", "uint16"], [pool, me, 0], value=amt)
        else:
            if all_out:
                amt = MAX_UINT
            allowance = int.from_bytes(call_raw(self.w3, LEND_NTOKEN, "allowance(address,address)", ["address", "address"], [me, gw])[-32:], "big")
            if allowance < min(amt, 10 ** 40):
                self.lend_send("approve(address,uint256)", ["address", "uint256"], [gw, MAX_UINT])
            hx = self.lend_send("withdrawETH(address,uint256,address)", ["address", "uint256", "address"], [pool, amt, me])
        bal = self.w3.eth.get_balance(me) / 1e18
        lent = self.lend_balance_raw() / 1e18
        try:
            apy = f"・年利 {self.lend_rates()[0]:.1f}%"
        except Exception:
            apy = ""
        shown = "全額" if all_out else f"{amount_mon:,.0f} MON"
        notify(f"🏦 レンディング{'に' if kind == 'deposit' else 'から'} {shown} {verb}ました（{why}）\n"
               f"手元 {bal:,.0f} MON・預け入れ {lent:,.0f} MON{apy}\nhttps://monadscan.com/tx/{hx}")
        return True

    def lend_check(self, need_mon=None, why=None):
        """5分ごと：手元が残す量を超えすぎたら預け、下回ったら引き出す。
        need_mon を指定したとき（購入・還流の直前）は、手元がその額に足りない分だけ引き出す"""
        if LEND_MODE == "off" or not self.acct or MODE == "off":
            return
        bal = self.w3.eth.get_balance(self.acct.address) / 1e18
        if need_mon is not None and bal >= need_mon:
            return                      # 購入の直前は、足りていれば何も問い合わせずにすぐ戻る
        lent_raw = self.lend_balance_raw()
        lent = lent_raw / 1e18
        if LEND_MODE == "withdraw":
            if lent_raw > 0:
                self.lend_move("withdraw", lent, "LEND_ENABLED=withdraw のため全額", all_out=True)
            return
        keep = self.lend_keep()
        if need_mon is not None:
            if bal >= need_mon:
                return
            want = need_mon - bal + LEND_STEP_MON
            why = why or "支払いに足りない分"
        elif bal < keep:
            want = keep + LEND_STEP_MON - bal
            why = f"手元が{keep:,.0f} MONを下回ったため補充"
        elif bal > keep + 3 * LEND_STEP_MON:
            self.lend_move("deposit", bal - keep - LEND_STEP_MON, f"手元が{keep:,.0f} MONを{bal - keep:,.0f} MON上回ったため")
            return
        else:
            return
        if lent < 0.01:
            return
        if want >= lent - 0.01:
            self.lend_move("withdraw", lent, why, all_out=True)
        else:
            self.lend_move("withdraw", want, why)

    def lend_check_safe(self, **kw):
        try:
            self.lend_check(**kw)
        except Exception as ex:
            msg = str(ex)[:400]
            log(f"レンディングでエラー: {msg}")
            if msg != getattr(self, "lend_err", None) or time.time() - getattr(self, "lend_err_ts", 0) > 6 * 3600:
                self.lend_err, self.lend_err_ts = msg, time.time()
                notify(f"⚠ レンディングの出し入れでエラー（5分後にまた試します）\n```\n{msg}\n```")

    # ---- ループ ----
    def tick(self):
        self.refresh_prices()
        nowts = time.time()
        if nowts - self.full_ts > FULL_SECONDS:
            listings = all_listings(self.key, self.slug)
            self.learn_market(listings)
            self.full_ts = nowts
        else:
            try:
                listings = recent_listings(self.key, self.slug, self.last_event_ts - 30)
            except Exception as ex:
                if not getattr(self, "events_warned", False):
                    log(f"新着イベントが取得できないため、全出品の確認だけで動きます: {ex}")
                    self.events_warned = True
                listings = []
            if listings:
                self.last_event_ts = max(self.last_event_ts, max(p.get("ts", 0) for p in listings))
        self.consider(listings)
        if nowts - getattr(self, "adopt_ts", 0) > 600:
            self.adopt_ts = nowts
            try:
                self.adopt_wallet_tokens()
            except Exception as ex:
                log(f"ウォレットの veDUST の確認でエラー: {ex}")
        if LEND_MODE != "off" and nowts - getattr(self, "lend_ts", 0) > LEND_SECONDS:
            self.lend_ts = nowts
            self.lend_check_safe()
        if nowts - self.sell_ts > SELL_SECONDS:
            self.review_positions()
            try:
                self.process_returns()
            except Exception as ex:
                log(f"売上の還流でエラー: {ex}")
            self.sell_ts = nowts
            cutoff = now() - timedelta(days=30)
            self.st["seen"] = {h: ts for h, ts in self.st["seen"].items() if datetime.fromisoformat(ts) > cutoff}
            self.st["bought"] = self.st["bought"][-300:]
            self.key = api_key(self.st)
        save_state(self.st)

    def run(self):
        who = self.acct.address if self.acct else "（秘密鍵なし）"
        bal = f"{self.w3.eth.get_balance(self.acct.address) / 1e18:,.4g} MON" if self.acct else "-"
        notify(f"▶ veDUST自動売買ボット {VERSION} 起動  モード：{MODE}\nウォレット {who}（残高 {bal}）\n"
               + ("購入：停止中（Railway変数 BUY_ENABLED=on で再開）" if not BUY_ENABLED else f"購入：割引{BUY_MIN_DISCOUNT_PCT:g}%以上" + (f"（{'・'.join('月火水木金土日'[d] for d in BUY_WIDE_DAYS)}は{BUY_WIDE_DISCOUNT_PCT:g}%以上）" if BUY_WIDE_DISCOUNT_PCT != BUY_MIN_DISCOUNT_PCT else "（全曜日）") + "".join(f"、{th:,.0f} DUST以上は{pct:g}%以上" for th, pct in BIG_LOT_STEPS)
               + f"・{'1件$' + format(BUY_MAX_USD, 'g') + 'まで' if BUY_MAX_USD is not None else '金額上限なし'}"
               f"・{'1日' + str(BUY_MAX_PER_DAY) + '件まで' if BUY_MAX_PER_DAY is not None else '件数上限なし（残高の範囲）'}"
               f"{'・無期限のみ' if BUY_PERM_ONLY else ''}") + "\n"
               + (f"出品：ロック価値の{SELL_START_DISC_PCT:g}%引きに固定（値下げなし・価格の変化に合わせて出し直す"
                  f"{'' if SELL_FLOOR_ON else '・仕入れ値の下限なし'}）"
                  if not SELL_STEP_PCT else
                  f"出品：初回割引{SELL_START_DISC_PCT:g}% → {SELL_STEP_HOURS}時間ごとに{SELL_STEP_PCT:g}pt値下げ → "
                  f"{'手取り' if SELL_FLOOR_BASIS == 'net' else '出品価格'}が購入価格{SELL_FLOOR_PCT:+g}%になる価格で停止")
               + ("\nレンディング：off" if LEND_MODE == "off" else
                  "\nレンディング：全額引き出し（以後は預けない）" if LEND_MODE == "withdraw" else
                  f"\nレンディング：on（手元{LEND_KEEP_MON:,.0f} MONを下回ったら引き出し、{LEND_KEEP_MON + 3 * LEND_STEP_MON:,.0f} MONを超えたら預ける）"))
        try:
            self.preflight()
        except Exception as ex:
            notify(f"⚠ 事前確認でエラー: {str(ex)[:500]}")
        if MODE == "off":
            while True:
                time.sleep(3600)
        self.stream.start()
        threading.Timer(60, self.report_stream).start()
        threading.Timer(90, lambda: threading.Thread(target=self.sales_report_loop, daemon=True).start()).start()
        while True:
            try:
                self.tick()
                self.errors = 0
            except Exception:
                self.errors += 1
                tb = traceback.format_exc()
                log(tb)
                if self.errors in (10, 100) or self.errors % 1000 == 0:
                    notify(f"⚠ 自動売買ボット：{self.errors}回連続でエラー\n```\n{tb[-1200:]}\n```")
                time.sleep(min(60, 5 * self.errors))
                try:
                    self.w3 = connect()
                except Exception:
                    pass
            self.wait_stream(FAST_SECONDS)

    def wait_stream(self, seconds):
        """次の確認までの待ち時間中に、リアルタイム配信で出品が届いたらすぐ処理する"""
        end = time.time() + seconds
        while True:
            left = end - time.time()
            if left <= 0:
                return
            try:
                r = self.q.get(timeout=left)
            except queue.Empty:
                return
            batch = [r]
            while not self.q.empty():
                batch.append(self.q.get_nowait())
            try:
                self.consider(batch)
                save_state(self.st)
            except Exception as ex:
                log(f"配信された出品の処理でエラー: {ex}")

    def sales_report_loop(self):
        while True:
            try:
                self.sales_report()
            except Exception as ex:
                notify(f"⚠ 成約の傾向レポートを作れませんでした\n```\n{str(ex)[:500]}\n```")
            time.sleep(7 * 86400)

    def sales_report(self):
        days = 28
        sales = [x for x in sale_events(self.key, self.slug, time.time() - days * 86400) if x["ts"]]
        if not sales:
            notify(f"📊 過去{days}日の成約：見つかりませんでした")
            return
        locks = {}
        for x in sales:
            tid = x["token_id"]
            if tid not in locks:
                try:
                    locks[tid] = locked(self.w3, tid)[0]
                except Exception:
                    locks[tid] = None
            amt = locks[tid]
            usd = x["amount"] * (self.mon_px or 0) if x["currency"] in MON_SYMBOLS else (x["amount"] if x["currency"] in STABLES else None)
            x["dust"] = amt
            x["disc"] = (1 - usd / (amt * self.dust_px)) * 100 if usd and amt and self.dust_px else None
            x["jst"] = datetime.fromtimestamp(x["ts"], JST)
        sales.sort(key=lambda x: x["ts"])
        with open(os.path.join(STATE_DIR, "sales_28d.csv"), "w") as f:
            f.write("time_jst,token_id,price,currency,dust,disc_now_pct,buyer,seller,tx\n")
            for x in sales:
                f.write(f"{x['jst']:%Y-%m-%d %H:%M},{x['token_id']},{x['amount']:.6g},{x['currency']},"
                        f"{x['dust'] or ''},{'' if x['disc'] is None else round(x['disc'], 1)},{x['buyer']},{x['seller']},{x['tx']}\n")
        wd = "月火水木金土日"
        lines = [f"成約 {len(sales)}件（{sales[0]['jst']:%m/%d}〜{sales[-1]['jst']:%m/%d}）", "", "曜日別（日本時間）  件数 / うち割引20%以上"]
        for i in range(7):
            xs = [x for x in sales if x["jst"].weekday() == i]
            big = sum(1 for x in xs if x["disc"] is not None and x["disc"] >= 20)
            lines.append(f"  {wd[i]}  {len(xs):3d} / {big:3d}")
        lines += ["", "時間帯別（日本時間・4時間ごと） 件数 / うち割引20%以上"]
        for h in range(0, 24, 4):
            xs = [x for x in sales if h <= x["jst"].hour < h + 4]
            big = sum(1 for x in xs if x["disc"] is not None and x["disc"] >= 20)
            lines.append(f"  {h:02d}-{h + 4:02d}時  {len(xs):3d} / {big:3d}")
        # まとめ買い：同じ買い手が1時間以内に3件以上
        bursts, used = [], set()
        for i, x in enumerate(sales):
            if i in used:
                continue
            grp = [j for j in range(i, len(sales)) if sales[j]["buyer"] == x["buyer"] and sales[j]["ts"] - x["ts"] <= 3600]
            if len(grp) >= 3:
                used.update(grp)
                ds = [sales[j]["disc"] for j in grp if sales[j]["disc"] is not None]
                bursts.append(f"  {x['jst']:%m/%d}({wd[x['jst'].weekday()]}) {x['jst']:%H:%M}  {x['buyer'][:8]}…  {len(grp)}件"
                              + (f"  割引{min(ds):.0f}〜{max(ds):.0f}%" if ds else ""))
        lines += ["", "まとめ買い（同じ買い手が1時間に3件以上）"] + (bursts[-15:] or ["  なし"])
        cnt = {}
        for x in sales:
            cnt[x["buyer"]] = cnt.get(x["buyer"], 0) + 1
        top = sorted(cnt.items(), key=lambda kv: -kv[1])[:5]
        lines += ["", "よく買う買い手"] + [f"  {b[:8]}…  {n}件" for b, n in top]
        lines += ["", "※割引率は今のDUST・MON価格で計算した目安"]
        notify(f"📊 過去{days}日の成約の傾向\n```\n" + "\n".join(lines) + "\n```")

    def report_stream(self):
        if self.stream.connected:
            notify(f"⚡ リアルタイム配信に接続しました（出品の瞬間に買いに行けます）")
        else:
            notify(f"⚠ リアルタイム配信につながりません。2秒ごとの確認で動きます\n```\n{self.stream.last_error}\n```")


def abi_dict(t, v):
    """署名用に、数値は int、アドレスはチェックサム、bytes は bytes に揃える（名前付きのまま）"""
    if not isinstance(t, str):
        kind, comps = t
        if kind == "tuple[]":
            return [abi_dict(("tuple", comps), x) for x in v]
        return {n: abi_dict(ct, v[n]) for n, ct in comps}
    return abi_value(t, v)


if __name__ == "__main__":
    Trader().run()
