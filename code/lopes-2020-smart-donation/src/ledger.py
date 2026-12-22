"""Tamper-evident redemption log: Merkle tree as in RFC 6962, one published root per day.
Shows that published hashes expose changes to the past without a blockchain.
Limit, by construction: a false meal recorded before the root is published is a valid record, here and on any blockchain."""
import hashlib, random, math, json, csv, os
H = lambda b: hashlib.sha256(b).digest()
leaf = lambda d: H(b"\x00" + d)
node = lambda l, r: H(b"\x01" + l + r)

def split(n):
    k = 1
    while k * 2 < n: k *= 2
    return k
def root(h):
    if not h: return H(b"")
    if len(h) == 1: return h[0]
    k = split(len(h)); return node(root(h[:k]), root(h[k:]))
def proof(m, h):
    if len(h) == 1: return []
    k = split(len(h))
    return proof(m, h[:k]) + [root(h[k:])] if m < k else proof(m - k, h[k:]) + [root(h[:k])]
def verify(d, m, n, p, r):
    """Recompute the root from one record and its audit path (RFC 9162, 2.1.3.2)."""
    if m >= n: return False
    fn, sn, x = m, n - 1, leaf(d)
    for q in p:
        if sn == 0: return False
        if fn & 1 or fn == sn:
            x = node(q, x)
            if not fn & 1:
                while fn and not fn & 1: fn >>= 1; sn >>= 1
        else: x = node(x, q)
        fn >>= 1; sn >>= 1
    return sn == 0 and x == r

def main(out="results", n=27170, days=365, trials=1000, seed=2020):
    rng = random.Random(seed)
    rec = [json.dumps({"id": i, "day": i * days // n, "partner": rng.randrange(40), "cents": 2500}).encode() for i in range(n)]
    lv = [leaf(r) for r in rec]
    full = root(lv)
    by_day = [[i for i in range(n) if i * days // n == d] for d in range(days)]
    roots = [root([lv[i] for i in g]) for g in by_day]          # what is published every day
    res = {}
    for kind in ("alter", "delete", "insert"):                  # operator rewrites the past
        hit = 0
        for _ in range(trials):
            d = rng.randrange(days); g = [lv[i] for i in by_day[d]]; j = rng.randrange(len(g))
            if kind == "alter": g[j] = leaf(rec[by_day[d][j]].replace(b"2500", b"3500"))
            elif kind == "delete": g.pop(j)
            else: g.insert(j, leaf(b'{"id": -1}'))
            hit += root(g) != roots[d]
        res[kind] = hit
    ok = 0; size = 0
    for _ in range(200):
        m = rng.randrange(n); p = proof(m, lv); size = max(size, len(p))
        ok += verify(rec[m], m, n, p, full) and not verify(rec[m] + b"x", m, n, p, full)
    rows = [("records", n), ("daily_roots", days), ("trials_each", trials)] + [(f"detected_{k}", v) for k, v in res.items()] + \
           [("inclusion_proofs_ok_of_200", ok), ("max_hashes_in_proof", size), ("proof_bytes", size * 32), ("ceil_log2_n", math.ceil(math.log2(n)))]
    with open(os.path.join(out, "ledger.csv"), "w", newline="") as f: csv.writer(f).writerows([("item", "value")] + rows)
    return rows
if __name__ == "__main__":
    for r in main(): print(*r)
