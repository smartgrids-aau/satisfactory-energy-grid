"""Evaluation of load disaggregation on the Satisfactory recording (chapter, section 4).

usage: python evaluate.py DATABASE OUT_DIR

Split in time order: 60 % training, 20 % validation, 20 % test.
Input of every model: total power up to and including second t.
Target: number of active buildings (> 0.5 MW) of each type at second t.
"""
import json, os, sqlite3, sys, time
import numpy as np, pandas as pd, torch, torch.nn as nn, torch.nn.functional as F, xgboost as xgb
from sklearn.preprocessing import StandardScaler

DB, OUT = sys.argv[1:3]
os.makedirs(OUT, exist_ok=True)
torch.set_num_threads(2)
IDLE = 0.5


def log(*a):
    print(f"[{time.time()-T0:7.1f}s]", *a, flush=True)


T0 = time.time()

# ---------- shared loader ----------
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
b = pd.read_sql("""select m.timestamp t, m.building b, m.power_consumption p, y.name n
  from building_measurements m join buildings b on m.building=b.id
  join building_types y on b.building_type=y.id""", c)
c.close()
on = b[b.p > IDLE]
ts = np.sort(b.t.unique())
C = on.groupby(["t", "n"]).size().unstack(fill_value=0).reindex(ts, fill_value=0)
P = on.groupby(["t", "n"]).p.sum().unstack(fill_value=0).reindex(index=ts, columns=C.columns, fill_value=0)
total = b.groupby("t").p.sum().reindex(ts).to_numpy()
types = list(C.columns)
Y = C.to_numpy().astype(int)
N, K = Y.shape
i_tr, i_va = int(0.6 * N), int(0.8 * N)
tr, va, te = np.arange(99, i_tr), np.arange(i_tr, i_va), np.arange(i_va, N)
cap = Y[:i_tr].max(0)          # limits come from the training part only
log(f"{N} seconds, train {len(tr)}, val {len(va)}, test {len(te)}, types {types}")


def clip(pred):
    return np.clip(np.rint(pred), 0, cap + 1).astype(int)


preds = {}

# ---------- baselines ----------
mode = np.array([np.bincount(Y[:i_tr, k]).argmax() for k in range(K)])
preds["Constant (training mode)"] = np.tile(mode, (len(te), 1))

# ---------- factorial HMM, textbook additive form, causal filtering ----------
n_states = cap + 1
mus, vrs, As, pi = [], [], [], []
for k in range(K):
    y, pw = Y[:i_tr, k], P.to_numpy()[:i_tr, k]
    unit = pw.sum() / max(y.sum(), 1)
    mu = np.array([pw[y == s].mean() if (y == s).any() else s * unit for s in range(n_states[k])])
    vr = np.array([pw[y == s].var() if (y == s).sum() > 1 else 0.0 for s in range(n_states[k])])
    A = np.full((n_states[k], n_states[k]), 1e-3)
    np.add.at(A, (y[:-1], y[1:]), 1.0)
    mus.append(mu); vrs.append(vr); As.append(A / A.sum(1, keepdims=True))
    h = np.bincount(y, minlength=n_states[k]) + 1e-3
    pi.append(h / h.sum())
shape = tuple(n_states)


def outer(vectors, op):
    out = vectors[0]
    for v in vectors[1:]:
        out = op.outer(out, v)
    return out


mean_s = outer(mus, np.add)
var_base = outer(vrs, np.add)


def filter_fhmm(start, stop, extra_var):
    var = var_base + extra_var
    lognorm = -0.5 * np.log(var)
    alpha = outer(pi, np.multiply)
    out = np.zeros((stop - start, K), int)
    nll = 0.0
    for j, t in enumerate(range(start, stop)):
        if j:
            for k in range(K):
                alpha = np.moveaxis(np.moveaxis(alpha, k, -1) @ As[k], -1, k)
        ll = lognorm - 0.5 * (total[t] - mean_s) ** 2 / var
        m = ll.max()
        alpha = alpha * np.exp(ll - m)
        z = alpha.sum()
        if not z > 0:
            alpha = np.exp(ll - m); z = alpha.sum()
        alpha /= z
        nll -= m + np.log(z)
        for k in range(K):
            out[j, k] = alpha.sum(axis=tuple(a for a in range(K) if a != k)).argmax()
    return out, nll / (stop - start)


log("FHMM states", int(np.prod(shape)))
grid = {}
for v in [25.0, 400.0, 2500.0, 10000.0]:
    grid[v] = filter_fhmm(i_tr, i_va, v)[1]
    log(f"  extra variance {v:g}: validation -loglik {grid[v]:.3f}")
best_v = min(grid, key=grid.get)
preds["FHMM (additive, exact filtering)"] = filter_fhmm(i_va, N, best_v)[0]
log("FHMM done, extra variance", best_v)

# ---------- XGBoost ----------
s = pd.Series(total)
feat = {"total": s}
for l in [1, 2, 3, 5, 10, 15, 20, 30, 50, 75, 100]:
    feat[f"lag{l}"] = s.shift(l)
for l in [1, 2, 5, 10]:
    feat[f"diff{l}"] = s - s.shift(l)
for w in [3, 5, 10, 20]:
    feat[f"mean{w}"] = s.rolling(w).mean()
    feat[f"std{w}"] = s.rolling(w).std()
X = pd.DataFrame(feat).to_numpy()
fit = np.arange(100, i_tr)
sx = StandardScaler().fit(X[fit])
Z = sx.transform(X[100:])
Z = np.vstack([np.zeros((100, Z.shape[1])), Z])
pv, pt = np.zeros((len(va), K)), np.zeros((len(te), K))
for k in range(K):
    mean, sd = Y[fit, k].mean(), Y[fit, k].std() or 1.0
    r = xgb.XGBRegressor(n_estimators=2000, max_depth=30, learning_rate=0.005, subsample=0.8,
                         colsample_bytree=0.8, min_child_weight=3, reg_alpha=0.5, reg_lambda=2,
                         random_state=42, objective="reg:squarederror", n_jobs=2)
    r.fit(Z[fit], (Y[fit, k] - mean) / sd)
    pv[:, k], pt[:, k] = r.predict(Z[va]) * sd + mean, r.predict(Z[te]) * sd + mean
    log("  XGBoost", types[k])
corr = np.ones(K)
for k in range(K):
    mask = Y[va, k] > 0
    if mask.sum() > 10:
        corr[k] = np.median(np.clip(Y[va, k][mask] / np.where(pv[mask, k] == 0, 1e-9, pv[mask, k]), 0.3, 2.0))
preds["XGBoost"] = clip(pt)
preds["XGBoost + factors fitted on validation"] = clip(pt * corr)


# ---------- Seq2Point ----------
class Seq2Point(nn.Module):
    def __init__(self, k):
        super().__init__()
        ch = [1, 32, 32, 64, 64]
        self.convs = nn.ModuleList(nn.Conv1d(ch[i], ch[i+1], 10, padding=5) for i in range(4))
        self.bns = nn.ModuleList(nn.BatchNorm1d(ch[i+1]) for i in range(4))
        with torch.no_grad():
            n = self.body(torch.zeros(2, 100)).shape[1]
        self.head = nn.Sequential(nn.Linear(n, 256), nn.BatchNorm1d(256), nn.ReLU(), nn.Dropout(0.3),
                                  nn.Linear(256, 128), nn.BatchNorm1d(128), nn.ReLU(), nn.Dropout(0.3),
                                  nn.Linear(128, k))

    def body(self, x):
        x = x.unsqueeze(1)
        for cv, bn in zip(self.convs, self.bns):
            x = F.max_pool1d(F.relu(bn(cv(x))), 2)
        return x.flatten(1)

    def forward(self, x):
        return self.head(self.body(x))


W = np.lib.stride_tricks.sliding_window_view(total, 100)      # row i ends at second i+99
win = lambda idx: W[idx - 99]
Xtr, Ytr = win(tr), Y[tr]
u = np.sort(np.unique(np.concatenate([Xtr, Ytr], 1), axis=0, return_index=True)[1])
Xtr, Ytr = Xtr[u], Ytr[u]
xsc, ysc = StandardScaler().fit(Xtr), StandardScaler().fit(Ytr)
T = lambda a: torch.tensor(a, dtype=torch.float32)
Xa, Ya = T(xsc.transform(Xtr)), T(ysc.transform(Ytr))
Xv, Yv = T(xsc.transform(win(va))), T(ysc.transform(Y[va]))
Xe = T(xsc.transform(win(te)))
wd = {"Assembler": 1, "Blender": 1, "Constructor": 4.5, "Converter": 0.5, "Manufacturer": 1,
      "Particle Accelerator": 0.5, "Smelter": 2}
w = T(np.array([wd[t] for t in types]))
seq_runs = []
for seed in [0, 1, 2]:
    torch.manual_seed(seed)
    net = Seq2Point(K)
    opt = torch.optim.Adam(net.parameters(), lr=2e-4, weight_decay=1e-4)
    sch = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, patience=8, factor=0.5)
    best, bad, hist, state = 1e9, 0, [], None
    for ep in range(100):
        net.train()
        for idx in torch.randperm(len(Xa)).split(64):
            if len(idx) < 2:
                continue
            x = Xa[idx]
            x = x + torch.randn_like(x) * 0.01 * x.std()
            drop = (torch.rand(len(x), 1) > 0.7)
            x = torch.where(drop & (torch.rand_like(x) <= 0.05), torch.zeros_like(x), x)
            opt.zero_grad()
            out = net(x)
            loss = ((out - Ya[idx]).abs() * w).mean()
            if ep > 5:
                loss = loss + ((out[:, 1:] - out[:, :-1]) ** 2).mean() * 0.01
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 0.5)
            opt.step()
        net.eval()
        with torch.no_grad():
            vl = float(((torch.cat([net(x) for x in Xv.split(512)]) - Yv).abs() * w).mean())
        sch.step(vl); hist.append(vl)
        sm = np.mean(hist[-5:]) if len(hist) > 5 else vl
        if sm < best * 0.999:
            best, bad, state = sm, 0, {k_: v_.clone() for k_, v_ in net.state_dict().items()}
        else:
            bad += 1
        if (ep + 1) % 5 == 0:
            log(f"  Seq2Point seed {seed} epoch {ep+1} val {vl:.4f}")
        if bad >= 20:
            break
    net.load_state_dict(state); net.eval()
    with torch.no_grad():
        out = torch.cat([net(x) for x in Xe.split(512)]).numpy()
    preds[f"Seq2Point seed {seed}"] = clip(ysc.inverse_transform(out))
    seq_runs.append(f"Seq2Point seed {seed}")
    log("Seq2Point seed", seed, "done after", ep + 1, "epochs")

# ---------- scores, same rows for every model ----------
A = Y[te]


def metrics(p):
    return {"exact_per_type": (p == A).mean(), "exact_all_types": (p == A).all(1).mean(),
            "mae_buildings": np.abs(p - A).mean()}


res = pd.DataFrame({k: metrics(v) for k, v in preds.items()}).T
res.loc["Seq2Point (mean of 3 seeds)"] = res.loc[seq_runs].mean()
res.loc["Seq2Point (sd over seeds)"] = res.loc[seq_runs].std()
res.to_csv(f"{OUT}/results.csv", index_label="model")
per_type = pd.DataFrame({k: (v == A).mean(0) for k, v in preds.items()}, index=types).T
per_type.to_csv(f"{OUT}/exact_by_type.csv", index_label="model")
json.dump({"n_train": len(tr), "n_val": len(va), "n_test": len(te), "types": types,
           "train_max": cap.tolist(), "mode": mode.tolist(), "fhmm_extra_var": best_v,
           "xgb_factors": corr.round(3).tolist(), "split_means": {n: Y[i].mean(0).round(2).tolist() for n, i in [("train", tr), ("val", va), ("test", te)]}},
          open(f"{OUT}/run_info.json", "w"), indent=1)
print(res.round(4).to_string())
print(per_type.round(3).to_string())
np.savez_compressed(f"{OUT}/predictions.npz", actual=A, **preds)
log("done")
