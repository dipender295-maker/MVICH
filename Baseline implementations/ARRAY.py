from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from sklearn.feature_selection import mutual_info_classif


SEED = 42


ALPHA = 0.45


N_THRESHOLD = 80


DEFECTIVE_PERCENTAGE = 50


N_BINS = 5


EFFORT_CANDIDATES = ['loc', 'sloc', 'nloc', 'lines', 'line', 'countline', 'countlinecode', 'loc_executable', 'number_of_lines', 'executablelines', 'size']


def get_common_features(projects):
    if not projects:
        return []
    first = next(iter(projects.values()))
    common = set(first.columns) - {"defect"}
    for df in projects.values():
        common &= set(df.columns) - {"defect"}
    return [c for c in first.columns if c in common]



def canonical_col(s: str) -> str:
    return re.sub('[^a-z0-9]+', '', str(s).strip().lower())


def find_effort_column(feature_names: Sequence[str]) -> Optional[str]:
    canon_to_name = {canonical_col(c): c for c in feature_names}
    for cand in EFFORT_CANDIDATES:
        cc = canonical_col(cand)
        if cc in canon_to_name:
            return canon_to_name[cc]
    for c in feature_names:
        cc = canonical_col(c)
        if 'loc' in cc or 'line' in cc or 'sloc' in cc or ('nloc' in cc):
            return c
    return None


def find_manualdown_loc_column(feature_names: Sequence[str]) -> Optional[str]:
    for c in feature_names:
        if canonical_col(c) == 'loc':
            return c
    return find_effort_column(feature_names)


def preprocess_data(df: pd.DataFrame) -> pd.DataFrame:
    return df.dropna().drop_duplicates().copy()


def compute_feature_importance(X: pd.DataFrame, y: pd.Series, seed: int) -> np.ndarray:
    mi = mutual_info_classif(X, y, random_state=seed)
    total = np.sum(mi)
    if total != 0:
        return mi / total
    return mi


def discretize_features(X: pd.DataFrame, n_bins: int=5) -> pd.DataFrame:
    X_disc = X.copy()
    for col in X.columns:
        try:
            X_disc[col] = pd.qcut(X[col], q=n_bins, duplicates='drop').cat.codes
        except Exception:
            X_disc[col] = np.round(X[col])
    return X_disc


def feature_weighted_similarity(source_instance: pd.Series, target_X: pd.DataFrame, theta: np.ndarray, feature_names: List[str]) -> float:
    s_fw = 0.0
    for i, feature in enumerate(feature_names):
        val = source_instance[feature]
        min_val = target_X[feature].min()
        max_val = target_X[feature].max()
        h = 1.0 if min_val <= val <= max_val else 0.0
        s_fw += h * theta[i]
    return float(s_fw)


def compute_instance_weights(source_X: pd.DataFrame, target_X: pd.DataFrame, theta: np.ndarray, feature_names: List[str]) -> np.ndarray:
    weights: List[float] = []
    for _, row in source_X.iterrows():
        s_fw = feature_weighted_similarity(row, target_X, theta, feature_names)
        denominator = (2.0 - s_fw) ** 2
        if denominator <= 1e-15:
            weight = 0.0
        else:
            weight = s_fw / denominator
        weights.append(float(weight))
    return np.asarray(weights, dtype=float)


def compute_prior_probability(source_y: pd.Series, weights: np.ndarray) -> Dict[int, float]:
    y_array = np.asarray(source_y, dtype=int)
    classes = np.unique(y_array)
    total_weight = np.sum(weights)
    n_classes = len(classes)
    prior: Dict[int, float] = {}
    for c in classes:
        indicator = (y_array == c).astype(int)
        prior[int(c)] = float((np.sum(weights * indicator) + 1.0) / (total_weight + n_classes))
    return prior


def compute_conditional_probability(source_X: pd.DataFrame, source_y: pd.Series, target_value: Any, weights: np.ndarray, feature: str, c: int) -> float:
    y_array = np.asarray(source_y, dtype=int)
    indicator_class = (y_array == c).astype(int)
    indicator_feature = (source_X[feature].to_numpy() == target_value).astype(int)
    numerator = np.sum(weights * indicator_class * indicator_feature) + 1.0
    unique_values = max(1, int(source_X[feature].nunique()))
    denominator = np.sum(weights * indicator_class) + unique_values
    if denominator <= 0:
        return 1e-12
    return float(numerator / denominator)


@dataclass
class ArraySupervisedModel:
    source_X: pd.DataFrame
    source_y: pd.Series
    weights: np.ndarray
    theta: np.ndarray
    feature_names: List[str]
    prior: Dict[int, float]


def feature_weighted_posterior(target_instance: pd.Series, model: ArraySupervisedModel) -> Tuple[int, Dict[int, float]]:
    log_posterior: Dict[int, float] = {}
    for c in model.prior.keys():
        prior_value = max(float(model.prior[c]), 1e-300)
        log_score = math.log(prior_value)
        for i, feature in enumerate(model.feature_names):
            cond_prob = compute_conditional_probability(model.source_X, model.source_y, target_instance[feature], model.weights, feature, c)
            exponent = math.exp(float(model.theta[i]))
            log_score += exponent * math.log(max(cond_prob, 1e-300))
        log_posterior[int(c)] = float(log_score)
    predicted_class = max(log_posterior, key=log_posterior.get)
    max_log = max(log_posterior.values())
    exp_scores = {c: math.exp(score - max_log) for c, score in log_posterior.items()}
    normalizer = sum(exp_scores.values())
    if normalizer <= 0:
        posterior = {c: 1.0 / len(exp_scores) for c in exp_scores}
    else:
        posterior = {c: value / normalizer for c, value in exp_scores.items()}
    return (int(predicted_class), posterior)


def predict_with_array_model(model: ArraySupervisedModel, X: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    predictions: List[int] = []
    probabilities: List[float] = []
    for _, row in X.iterrows():
        pred, posterior = feature_weighted_posterior(row, model)
        predictions.append(int(pred))
        probabilities.append(float(posterior.get(1, 0.0)))
    return (np.asarray(predictions, dtype=int), np.asarray(probabilities, dtype=float))


def predict_unsupervised(target_df: pd.DataFrame, loc_column: Optional[str], defective_percentage: float=50.0) -> Tuple[np.ndarray, np.ndarray]:
    if loc_column is None or loc_column not in target_df.columns:
        predictions = np.zeros(len(target_df), dtype=int)
        return (predictions, predictions.astype(float))
    sorted_indices = target_df[loc_column].sort_values(ascending=False).index
    threshold = int(np.ceil(len(target_df) * defective_percentage / 100.0))
    predictions = pd.Series(0, index=target_df.index, dtype=int)
    predictions.loc[sorted_indices[:threshold]] = 1
    y_pred = predictions.to_numpy(dtype=int)
    y_score = y_pred.astype(float)
    return (y_pred, y_score)


def apply_array_smote(X_source: pd.DataFrame, y_source: pd.Series, seed: int) -> Tuple[pd.DataFrame, pd.Series]:
    y_array = np.asarray(y_source, dtype=int)
    classes, counts = np.unique(y_array, return_counts=True)
    if len(classes) < 2:
        return (X_source.reset_index(drop=True), y_source.reset_index(drop=True))
    minority_count = int(np.min(counts))
    if minority_count < 2:
        return (X_source.reset_index(drop=True), y_source.reset_index(drop=True))
    k_neighbors = min(5, minority_count - 1)
    smote = SMOTE(k_neighbors=k_neighbors, random_state=seed)
    try:
        X_resampled, y_resampled = smote.fit_resample(X_source, y_source)
        X_resampled = pd.DataFrame(X_resampled, columns=X_source.columns)
        y_resampled = pd.Series(np.asarray(y_resampled, dtype=int), name='defect')
        return (X_resampled, y_resampled)
    except Exception:
        return (X_source.reset_index(drop=True), y_source.reset_index(drop=True))


def array_predict(source_df: pd.DataFrame, target_df: pd.DataFrame, feature_names: List[str], loc_column: Optional[str], alpha: float=ALPHA, n_threshold: int=N_THRESHOLD, defective_percentage: float=DEFECTIVE_PERCENTAGE, n_bins: int=N_BINS, seed: int=SEED) -> Tuple[np.ndarray, np.ndarray]:
    source_df = preprocess_data(source_df)
    target_df = preprocess_data(target_df)
    if source_df.empty:
        raise ValueError('Source data are empty after ARRAY preprocessing.')
    if target_df.empty:
        raise ValueError('Target data are empty after ARRAY preprocessing.')
    defective_ratio = float(source_df['defect'].mean())
    supervised_feasible = source_df['defect'].nunique() >= 2
    use_unsupervised = defective_ratio > alpha or source_df.shape[0] < n_threshold or (not supervised_feasible)
    if use_unsupervised:
        y_pred, y_score = predict_unsupervised(target_df, loc_column, defective_percentage)
        return (y_pred, y_score)
    source_df_log = source_df.copy()
    target_df_log = target_df.copy()
    for feature in feature_names:
        source_df_log[feature] = np.log1p(source_df_log[feature].clip(lower=0.0))
        target_df_log[feature] = np.log1p(target_df_log[feature].clip(lower=0.0))
    X_source = source_df_log[feature_names].copy()
    y_source = source_df_log['defect'].astype(int).copy()
    X_target = target_df_log[feature_names].copy()
    X_source_res, y_source_res = apply_array_smote(X_source, y_source, seed)
    theta = compute_feature_importance(X_source_res, y_source_res, seed)
    X_source_disc = discretize_features(X_source_res, n_bins=n_bins)
    X_target_disc = discretize_features(X_target, n_bins=n_bins)
    weights = compute_instance_weights(X_source_disc, X_target_disc, theta, feature_names)
    prior = compute_prior_probability(y_source_res, weights)
    model = ArraySupervisedModel(source_X=X_source_disc, source_y=y_source_res, weights=weights, theta=theta, feature_names=feature_names, prior=prior)
    y_pred_target, p_target = predict_with_array_model(model, X_target_disc)
    return (y_pred_target, p_target)


def run_array(projects, alpha=ALPHA, n_threshold=N_THRESHOLD,
              defective_percentage=DEFECTIVE_PERCENTAGE, n_bins=N_BINS, seed=SEED):
    common_features = get_common_features(projects)
    if len(projects) < 2 or not common_features:
        return []
    loc_column = find_manualdown_loc_column(common_features)
    results = []
    for target_name in projects:
        source_names = [name for name in projects if name != target_name]
        target_df = preprocess_data(projects[target_name][common_features + ["defect"]])
        source_df = preprocess_data(pd.concat(
            [projects[name][common_features + ["defect"]] for name in source_names],
            ignore_index=True,
        ))
        if target_df.empty or source_df.empty:
            continue
        y_pred, p_target = array_predict(
            source_df, target_df, common_features, loc_column,
            alpha, n_threshold, defective_percentage, n_bins, seed,
        )
        results.append({
            "target_project": target_name,
            "source_projects": source_names,
            "y_true": target_df["defect"].astype(int).to_numpy(),
            "y_pred": y_pred,
            "y_prob": p_target,
        })
    return results

