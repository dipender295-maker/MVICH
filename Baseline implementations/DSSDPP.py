from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.spatial.distance import cdist, pdist
from scipy.stats import spearmanr
from sklearn.metrics.pairwise import rbf_kernel
from sklearn.preprocessing import StandardScaler


def get_common_features(projects, label="defect"):
    if not projects:
        return []

    first = next(iter(projects.values()))
    common = set(first.columns) - {label}

    for df in projects.values():
        common &= set(df.columns) - {label}

    return [c for c in first.columns if c in common]


def prepare_dssdpp_projects(projects, common_features, label="defect"):
    out = {}

    for name, df in projects.items():
        X = df[common_features].apply(pd.to_numeric, errors="coerce").fillna(0.0)
        X_scaled = StandardScaler().fit_transform(X)
        tmp = pd.DataFrame(X_scaled, columns=common_features, index=df.index)
        tmp["defect"] = df[label].astype(int).to_numpy()
        out[name] = tmp.reset_index(drop=True)

    return out


def safe_abs_spearman(x: np.ndarray, y: np.ndarray) -> float:
    x = np.asarray(x)
    y = np.asarray(y)
    if len(x) < 2 or np.std(x) <= 1e-12 or np.std(y) <= 1e-12:
        return 0.0
    rho, _ = spearmanr(x, y)
    if np.isnan(rho):
        return 0.0
    return float(abs(rho))


def corr_project_profile(X: np.ndarray, y: np.ndarray, top_k: int=3) -> np.ndarray:
    vals = np.array([safe_abs_spearman(X[:, j], y) for j in range(X.shape[1])], dtype=float)
    vals = np.sort(vals)[::-1]
    if len(vals) < top_k:
        vals = np.pad(vals, (0, top_k - len(vals)), constant_values=0.0)
    return vals[:top_k]


def corr_distance_from_profiles(source_profile: np.ndarray, target_profile: np.ndarray) -> float:
    return float(np.linalg.norm(source_profile - target_profile))


def mmd_distance(X: np.ndarray, Y: np.ndarray) -> float:
    Z = np.vstack([X, Y])
    pairwise = pdist(Z, metric='euclidean')
    sigma = float(np.median(pairwise)) if len(pairwise) else 1.0
    if not np.isfinite(sigma) or sigma <= 1e-12:
        sigma = 1.0
    gamma = 1.0 / (2.0 * sigma * sigma)
    Kxx = rbf_kernel(X, X, gamma=gamma)
    Kyy = rbf_kernel(Y, Y, gamma=gamma)
    Kxy = rbf_kernel(X, Y, gamma=gamma)
    m = X.shape[0]
    n = Y.shape[0]
    mmd2 = Kxx.sum() / (m * m) + Kyy.sum() / (n * n) - 2.0 * Kxy.sum() / (m * n)
    return float(np.sqrt(max(mmd2, 0.0)))


def select_single_source(source_names: List[str], X_sources: List[np.ndarray], y_sources: List[np.ndarray], Xt_full: np.ndarray, yt_full: np.ndarray, rng: np.random.Generator, method: str='corr', target_ratio: float=0.1, repeats: int=30, corr_top_k: int=3) -> int:
    method = method.lower().strip()
    if method not in {'corr', 'mmd'}:
        raise ValueError("SOURCE_SELECTION_METHOD must be 'corr' or 'mmd'.")
    n_target = Xt_full.shape[0]
    k = max(1, int(np.floor(target_ratio * n_target)))
    k = min(k, n_target)
    if method == 'corr':
        source_profiles = [corr_project_profile(Xs, ys, corr_top_k) for Xs, ys in zip(X_sources, y_sources)]
    else:
        source_profiles = [None for _ in X_sources]
    mean_distances: List[float] = []
    for source_idx, (source_name, Xs, ys) in enumerate(zip(source_names, X_sources, y_sources)):
        distances: List[float] = []
        for _ in range(repeats):
            idx = rng.choice(n_target, size=k, replace=False)
            Xt_sub = Xt_full[idx]
            yt_sub = yt_full[idx]
            if method == 'corr':
                target_profile = corr_project_profile(Xt_sub, yt_sub, corr_top_k)
                dist = corr_distance_from_profiles(source_profiles[source_idx], target_profile)
            else:
                dist = mmd_distance(Xs, Xt_sub)
            distances.append(float(dist))
        mean_distance = float(np.mean(distances))
        mean_distances.append(mean_distance)
    selected_idx = int(np.argmin(mean_distances))
    return selected_idx


def mpos(X: np.ndarray, y: np.ndarray, rng: np.random.Generator, minority_label: int=1) -> Tuple[np.ndarray, np.ndarray]:
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    X_min = X[y == minority_label]
    X_maj = X[y != minority_label]
    n_min = len(X_min)
    n_maj = len(X_maj)
    if n_min == 0:
        raise ValueError('MPOS cannot run because the selected source has no defective modules.')
    if n_min >= n_maj:
        return (X.copy(), y.copy())
    n_new = n_maj - n_min
    n_features = X.shape[1]
    synthetic = np.empty((n_new, n_features), dtype=float)
    if n_min == 1:
        nearest = np.zeros(1, dtype=int)
    else:
        D = cdist(X_min, X_min, metric='euclidean')
        np.fill_diagonal(D, np.inf)
        nearest = D.argmin(axis=1)
    for i in range(n_new):
        for j in range(n_features):
            idx = int(rng.integers(0, n_min))
            nn = int(nearest[idx])
            r = float(rng.random())
            synthetic[i, j] = X_min[idx, j] + r * (X_min[idx, j] - X_min[nn, j])
    X_out = np.vstack([X, synthetic])
    y_out = np.concatenate([y, np.full(n_new, minority_label, dtype=int)])
    return (X_out, y_out)


def cfs_merit(selected: List[int], class_corr: np.ndarray, feature_corr: np.ndarray) -> float:
    k = len(selected)
    if k == 0:
        return 0.0
    r_cf = float(np.mean(class_corr[selected]))
    if k == 1:
        r_ff = 0.0
    else:
        sub = feature_corr[np.ix_(selected, selected)]
        tri = np.triu_indices(k, k=1)
        r_ff = float(np.mean(sub[tri])) if len(tri[0]) else 0.0
    denom = np.sqrt(k + k * (k - 1) * r_ff)
    if denom <= 1e-12:
        return 0.0
    return float(k * r_cf / denom)


def cfs_select_mask(X: np.ndarray, y: np.ndarray, tol: float=1e-12) -> np.ndarray:
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    n_features = X.shape[1]
    nonzero = X.std(axis=0) > 1e-12
    if not np.any(nonzero):
        return np.ones(n_features, dtype=bool)
    Xnz = X[:, nonzero]
    p = Xnz.shape[1]
    class_corr = np.array([safe_abs_spearman(Xnz[:, j], y) for j in range(p)], dtype=float)
    feature_corr = np.eye(p, dtype=float)
    for i in range(p):
        for j in range(i + 1, p):
            val = safe_abs_spearman(Xnz[:, i], Xnz[:, j])
            feature_corr[i, j] = val
            feature_corr[j, i] = val
    selected: List[int] = []
    remaining = set(range(p))
    best_score = 0.0
    while remaining:
        candidate_scores = []
        for j in remaining:
            score = cfs_merit(selected + [j], class_corr, feature_corr)
            candidate_scores.append((score, j))
        candidate_scores.sort(key=lambda t: (t[0], -t[1]), reverse=True)
        candidate_score, candidate_j = candidate_scores[0]
        if candidate_score > best_score + tol:
            selected.append(candidate_j)
            remaining.remove(candidate_j)
            best_score = candidate_score
        else:
            break
    if not selected:
        selected = [int(np.argmax(class_corr))]
    global_mask = np.zeros(n_features, dtype=bool)
    original_indices = np.where(nonzero)[0]
    global_mask[original_indices[selected]] = True
    return global_mask


@dataclass
class DPPModel:
    classes: np.ndarray
    feature_mask: np.ndarray
    centres: np.ndarray
    scale: np.ndarray


def build_dpp_model(X_source: np.ndarray, y_source: np.ndarray, use_cfs: bool=True) -> DPPModel:
    Xs = np.asarray(X_source, dtype=float)
    ys = np.asarray(y_source, dtype=int)
    classes = np.array(sorted(np.unique(ys)), dtype=int)
    if len(classes) < 2:
        raise ValueError('DPP requires both defective and non-defective source modules.')
    if use_cfs:
        feature_mask = cfs_select_mask(Xs, ys)
    else:
        feature_mask = Xs.std(axis=0) > 1e-12
        if not np.any(feature_mask):
            feature_mask = np.ones(Xs.shape[1], dtype=bool)
    Xs_selected = Xs[:, feature_mask]
    scale = Xs_selected.std(axis=0)
    scale = np.where(scale <= 1e-12, 1.0, scale)
    centres = []
    for c in classes:
        centres.append(Xs_selected[ys == c].mean(axis=0))
    centres = np.vstack(centres)
    return DPPModel(classes=classes, feature_mask=feature_mask, centres=centres, scale=scale)


def dpp_assign(model: DPPModel, X_target: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    Xt = np.asarray(X_target, dtype=float)
    Xt = Xt[:, model.feature_mask]
    classes = model.classes
    D = np.vstack([np.linalg.norm((Xt - model.centres[class_idx]) / model.scale, axis=1) for class_idx in range(len(classes))])
    C, n = D.shape
    if n < C:
        raise ValueError('DPP LP class-coverage constraint requires at least one module per class.')
    c_vec = D.reshape(C * n, order='C')
    A_eq = np.zeros((n, C * n), dtype=float)
    for i in range(n):
        A_eq[i, i::n] = 1.0
    b_eq = np.ones(n, dtype=float)
    A_ub = np.zeros((C, C * n), dtype=float)
    for class_idx in range(C):
        A_ub[class_idx, class_idx * n:(class_idx + 1) * n] = -1.0
    b_ub = -np.ones(C, dtype=float)
    bounds = [(0.0, 1.0)] * (C * n)
    res = linprog(c=c_vec, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method='highs')
    if not res.success:
        raise RuntimeError('DPP linear program failed: ' + str(res.message))
    M = res.x.reshape((C, n), order='C')
    y_pred = classes[np.argmax(M, axis=0)]
    return (y_pred, M)


def defective_scores(M: np.ndarray, classes: np.ndarray) -> np.ndarray:
    if 1 in classes:
        defective_row = int(np.where(classes == 1)[0][0])
        return M[defective_row, :].astype(float)
    return np.zeros(M.shape[1], dtype=float)


def run_dssdpp(
    projects,
    seed=42,
    n_repeats=30,
    target_test_ratio=0.90,
    source_selection_method="corr",
    source_selection_target_ratio=0.10,
    source_selection_repeats=30,
    corr_top_k=3,
    use_cfs=True,
    label="defect",
    dataset_seed_offset=0,
):
    if len(projects) < 2:
        return []

    common_features = get_common_features(projects, label)
    if not common_features:
        return []

    data = prepare_dssdpp_projects(projects, common_features, label)
    project_names = list(data)
    rng = np.random.default_rng(seed + dataset_seed_offset)
    results = []

    for target_name in project_names:
        target_df = data[target_name]
        Xt_full = target_df[common_features].to_numpy(dtype=float)
        yt_full = target_df["defect"].to_numpy(dtype=int)

        source_names = [name for name in project_names if name != target_name]
        X_sources = [data[name][common_features].to_numpy(dtype=float) for name in source_names]
        y_sources = [data[name]["defect"].to_numpy(dtype=int) for name in source_names]

        selected_idx = select_single_source(
            source_names, X_sources, y_sources, Xt_full, yt_full, rng,
            method=source_selection_method,
            target_ratio=source_selection_target_ratio,
            repeats=source_selection_repeats,
            corr_top_k=corr_top_k,
        )

        selected_source_name = source_names[selected_idx]
        X_selected = X_sources[selected_idx]
        y_selected = y_sources[selected_idx]
        n_target = Xt_full.shape[0]
        n_test = min(max(1, int(np.floor(target_test_ratio * n_target))), n_target)

        for rep in range(1, n_repeats + 1):
            test_idx = rng.choice(n_target, size=n_test, replace=False)
            Xt_test = Xt_full[test_idx]
            yt_test = yt_full[test_idx]

            X_bal, y_bal = mpos(X_selected, y_selected, rng, minority_label=1)
            dpp_model = build_dpp_model(X_bal, y_bal, use_cfs=use_cfs)
            y_pred, M_target = dpp_assign(dpp_model, Xt_test)
            p_target = defective_scores(M_target, dpp_model.classes)

            results.append({
                "target_project": target_name,
                "source_project": selected_source_name,
                "repeat": rep,
                "test_indices": test_idx,
                "y_true": yt_test,
                "y_pred": y_pred,
                "y_score": p_target,
            })

    return results
