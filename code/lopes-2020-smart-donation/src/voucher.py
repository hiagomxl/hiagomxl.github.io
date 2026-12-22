"""Single-use voucher: concurrent redemption, code guessing and base rate of fraud alerts."""
import sqlite3, threading, tempfile, os, csv, hmac, hashlib, secrets, time
ALPH = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"                       # Crockford base 32
new_code = lambda n=8: "".join(secrets.choice(ALPH) for _ in range(n))
KEY = secrets.token_bytes(32)
digest = lambda c: hmac.new(KEY, c.encode(), hashlib.sha256).hexdigest()   # only the digest is stored

def redeem_naive(cx, h, partner):
    st = cx.execute("select state from voucher where h=?", (h,)).fetchone()
    if not st or st[0] != "issued": return False
    time.sleep(0.001)                                           # network/application delay between read and write
    cx.execute("update voucher set state='redeemed', partner=? where h=?", (partner, h)); return True
def redeem_atomic(cx, h, partner):
    return cx.execute("update voucher set state='redeemed', partner=? where h=? and state='issued'", (partner, h)).rowcount == 1

def race(fn, vouchers=200, clients=10):
    """The same code is presented by several clients at once. Returns vouchers accepted more than once."""
    path = os.path.join(tempfile.mkdtemp(), "v.db"); cx = sqlite3.connect(path)
    cx.execute("pragma journal_mode=wal"); cx.execute("create table voucher(h text primary key, state text, partner int)")
    codes = [new_code() for _ in range(vouchers)]
    cx.executemany("insert into voucher values(?,'issued',null)", [(digest(c),) for c in codes]); cx.commit()
    acc = [0] * vouchers; lock = threading.Lock(); bar = threading.Barrier(clients)
    def client(p):
        c = sqlite3.connect(path, timeout=60, isolation_level=None)
        for i, code in enumerate(codes):
            bar.wait()
            if fn(c, digest(code), p):
                with lock: acc[i] += 1
    ts = [threading.Thread(target=client, args=(p,)) for p in range(clients)]
    [t.start() for t in ts]; [t.join() for t in ts]
    return sum(a > 1 for a in acc), sum(a == 0 for a in acc), sum(acc)

def main(out="results"):
    rows = [("item", "value")]
    for nm, fn in (("naive", redeem_naive), ("atomic", redeem_atomic)):
        d, z, t = race(fn); rows += [(f"{nm}_vouchers_paid_twice_or_more_of_200", d), (f"{nm}_never_accepted", z), (f"{nm}_total_acceptances", t)]
    active, tries = 2000, 10**6
    for nm, space in (("6_digits", 10**6), ("8_base32", 32**8)):
        rows.append((f"p_guess_any_active_{nm}_{tries}_tries", 1 - (1 - active / space) ** tries))
        rows.append((f"mean_tries_to_hit_{nm}", space / active))
    n, prev, sens, spec = 27170, .01, .90, .95                  # hypothetical detector
    tp, fp = n * prev * sens, n * (1 - prev) * (1 - spec)
    rows += [("fraud_cases", n * prev), ("true_alerts", tp), ("false_alerts", fp), ("precision", tp / (tp + fp))]
    peak = 11685 * 12 / 365 * .8 / 7200                         # 80% of the day's meals within two hours
    rows += [("meals_per_day_at_break_even", 11685 * 12 / 365), ("peak_redemptions_per_second", peak)]
    with open(os.path.join(out, "voucher.csv"), "w", newline="") as f: csv.writer(f).writerows(rows)
    return rows
if __name__ == "__main__":
    for r in main(): print(*r)
