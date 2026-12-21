from __future__ import annotations

import copy
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split


N_CLUSTERS = 200

FCM_FUZZINESS = 2.0

FCM_MAX_ITER = 300

FCM_TOL = 0.0001

ATTENTION_DIM = 32

CNN_FILTERS = 64

CNN_KERNEL_SIZE = 3

LSTM_UNITS = 64

DENSE_UNITS = 32

DROPOUT_RATE = 0.2

BATCH_SIZE = 64

PREDICT_BATCH_SIZE = 128

EPOCHS = 50

VALIDATION_RATIO = 0.1

LEARNING_RATE = 0.001

EARLY_STOPPING_PATIENCE = 10



def set_seed(seed: int=42) -> None:
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    try:
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
    except Exception:
        pass

def log_transform_features(X: np.ndarray) -> np.ndarray:
    X_np = np.asarray(X, dtype=float).copy()
    X_np = np.where(np.isfinite(X_np), X_np, 0.0)
    X_np = np.clip(X_np, a_min=0.0, a_max=None)
    X_log = np.log1p(X_np)
    return np.where(np.isfinite(X_log), X_log, 0.0)

def initialize_fcm_centroids(X: np.ndarray, n_clusters: int, rng: np.random.Generator) -> np.ndarray:
    n_samples = X.shape[0]
    indices = rng.choice(n_samples, size=n_clusters, replace=False)
    return X[indices].copy()

def update_fcm_memberships(X: np.ndarray, C: np.ndarray, m: float, chunk_size: int=2048) -> np.ndarray:
    if m <= 1.0:
        raise ValueError('FCM fuzziness m must be > 1.')
    n_samples = X.shape[0]
    n_clusters = C.shape[0]
    U = np.zeros((n_samples, n_clusters), dtype=float)
    power = 2.0 / (m - 1.0)
    eps = 1e-12
    for start in range(0, n_samples, chunk_size):
        end = min(start + chunk_size, n_samples)
        X_chunk = X[start:end]
        distances = np.linalg.norm(X_chunk[:, None, :] - C[None, :, :], axis=2)
        zero_mask = distances <= eps
        normal_rows = ~np.any(zero_mask, axis=1)
        if np.any(normal_rows):
            d = distances[normal_rows]
            inv_power = (1.0 / np.maximum(d, eps)) ** power
            inv_power_sum = np.sum(inv_power, axis=1, keepdims=True)
            U_chunk_normal = inv_power / np.maximum(inv_power_sum, eps)
            U[start:end][normal_rows] = U_chunk_normal
        if np.any(~normal_rows):
            zero_rows = np.where(~normal_rows)[0]
            for local_row in zero_rows:
                matching = np.where(zero_mask[local_row])[0]
                U[start + local_row, matching] = 1.0 / len(matching)
    return U

def update_fcm_centroids(X: np.ndarray, U: np.ndarray, m: float) -> np.ndarray:
    membership_power = U ** m
    numerator = membership_power.T @ X
    denominator = np.sum(membership_power, axis=0)[:, None]
    return numerator / np.maximum(denominator, 1e-12)

def fuzzy_c_means(X: np.ndarray, n_clusters: int, m: float=2.0, max_iter: int=300, tol: float=0.0001, random_state: int=42) -> Tuple[np.ndarray, np.ndarray]:
    X = np.asarray(X, dtype=float)
    n_samples = X.shape[0]
    effective_clusters = min(int(n_clusters), int(n_samples))
    if effective_clusters < 3:
        raise ValueError('FEDL requires at least 3 effective clusters because the paper CNN uses kernel size 3.')
    rng = np.random.default_rng(random_state)
    C = initialize_fcm_centroids(X, effective_clusters, rng)
    U = update_fcm_memberships(X, C, m)
    for iteration in range(max_iter):
        C_new = update_fcm_centroids(X, U, m)
        U_new = update_fcm_memberships(X, C_new, m)
        difference = np.linalg.norm(C_new - C)
        C = C_new
        U = U_new
        if not np.isfinite(difference):
            break
        if difference < tol:
            break
    C = np.where(np.isfinite(C), C, 0.0)
    U = np.where(np.isfinite(U), U, 1.0 / effective_clusters)
    row_sums = np.sum(U, axis=1, keepdims=True)
    U = U / np.maximum(row_sums, 1e-12)
    return (U, C)

def compute_gaussian_widths(X: np.ndarray, U: np.ndarray, C: np.ndarray) -> np.ndarray:
    X = np.asarray(X, dtype=float)
    U = np.asarray(U, dtype=float)
    C = np.asarray(C, dtype=float)
    n_samples, n_features = X.shape
    n_clusters = C.shape[0]
    U_clipped = np.clip(U, 1e-12, 1.0 - 1e-12)
    delta = np.zeros_like(C, dtype=float)
    for cluster_index in range(n_clusters):
        log_membership_denominator = -2.0 * np.log(U_clipped[:, cluster_index])
        for feature_index in range(n_features):
            squared_difference = (X[:, feature_index] - C[cluster_index, feature_index]) ** 2
            ratio = squared_difference / np.maximum(log_membership_denominator, 1e-12)
            terms = np.sqrt(np.maximum(ratio, 0.0))
            delta[cluster_index, feature_index] = float(np.mean(terms))
    delta = np.where(np.isfinite(delta) & (delta > 1e-12), delta, 1e-06)
    return delta

def gaussian_membership(X: np.ndarray, C: np.ndarray, delta: np.ndarray) -> np.ndarray:
    X = np.asarray(X, dtype=float)
    X_expanded = X[:, None, :]
    C_expanded = C[None, :, :]
    delta_expanded = delta[None, :, :]
    squared_difference = (X_expanded - C_expanded) ** 2
    denominator = 4.0 * delta_expanded ** 2 + 1e-12
    exponent = -squared_difference / denominator
    membership = np.exp(np.clip(exponent, -80.0, 0.0))
    membership = np.where(np.isfinite(membership), membership, 0.0).astype(np.float32)
    return membership

class FuzzyDataset(Dataset):

    def __init__(self, X_embedding: np.ndarray, y: np.ndarray):
        self.X = torch.from_numpy(X_embedding).float()
        self.y = torch.from_numpy(np.asarray(y, dtype=np.float32))

    def __len__(self) -> int:
        return self.X.shape[0]

    def __getitem__(self, index: int) -> Tuple[torch.Tensor, torch.Tensor]:
        return (self.X[index], self.y[index])

class AttentionConvLSTM(nn.Module):

    def __init__(self, n_clusters: int, n_features: int, attention_dim: int=32, cnn_filters: int=64, cnn_kernel_size: int=3, lstm_units: int=64, dense_units: int=32, dropout_rate: float=0.2):
        super().__init__()
        self.n_clusters = n_clusters
        self.n_features = n_features
        self.attention_hidden = nn.Linear(n_features, attention_dim)
        self.attention_score = nn.Linear(attention_dim, 1)
        self.conv1d = nn.Conv1d(in_channels=n_features, out_channels=cnn_filters, kernel_size=cnn_kernel_size, stride=1)
        self.lstm = nn.LSTM(input_size=cnn_filters, hidden_size=lstm_units, batch_first=True)
        self.fc1 = nn.Linear(lstm_units, dense_units)
        self.dropout = nn.Dropout(dropout_rate)
        self.fc_out = nn.Linear(dense_units, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch_size, n_clusters, n_features = x.shape
        flattened = x.reshape(batch_size * n_clusters, n_features)
        attention_hidden = torch.tanh(self.attention_hidden(flattened))
        attention_scores = self.attention_score(attention_hidden)
        attention_scores = attention_scores.view(batch_size, n_clusters, 1)
        attention_weights = torch.softmax(attention_scores, dim=1)
        attended = x * attention_weights
        convolution_input = attended.permute(0, 2, 1)
        convolution_output = torch.relu(self.conv1d(convolution_input))
        lstm_input = convolution_output.permute(0, 2, 1)
        lstm_output, (hidden_state, cell_state) = self.lstm(lstm_input)
        final_state = hidden_state[-1]
        dense = torch.relu(self.fc1(final_state))
        dense = self.dropout(dense)
        logits = self.fc_out(dense).squeeze(1)
        return logits

class FEDL_C200:

    def __init__(self, n_clusters: int=200, m_fuzziness: float=2.0, max_fcm_iter: int=300, fcm_tol: float=0.0001, random_state: int=42, device: Optional[str]=None):
        self.requested_n_clusters = int(n_clusters)
        self.n_clusters = int(n_clusters)
        self.m_fuzziness = float(m_fuzziness)
        self.max_fcm_iter = int(max_fcm_iter)
        self.fcm_tol = float(fcm_tol)
        self.random_state = int(random_state)
        if device is None:
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        else:
            self.device = torch.device(device)
        self.C: Optional[np.ndarray] = None
        self.delta: Optional[np.ndarray] = None
        self.n_features: Optional[int] = None
        self.model: Optional[AttentionConvLSTM] = None

    def fit_fuzzy_model(self, X_train_log: np.ndarray) -> None:
        set_seed(self.random_state)
        effective_clusters = min(self.requested_n_clusters, X_train_log.shape[0])
        if effective_clusters < CNN_KERNEL_SIZE:
            raise ValueError(f'Not enough source instances to create {CNN_KERNEL_SIZE} effective fuzzy clusters.')
        U, C = fuzzy_c_means(X_train_log, n_clusters=effective_clusters, m=self.m_fuzziness, max_iter=self.max_fcm_iter, tol=self.fcm_tol, random_state=self.random_state)
        delta = compute_gaussian_widths(X_train_log, U, C)
        self.C = C
        self.delta = delta
        self.n_features = X_train_log.shape[1]
        self.n_clusters = C.shape[0]

    def transform_to_fuzzy_embedding(self, X_log: np.ndarray) -> np.ndarray:
        if self.C is None or self.delta is None:
            raise RuntimeError('Fuzzy model has not been fitted.')
        return gaussian_membership(X_log, self.C, self.delta)

    def build_dl_model(self) -> None:
        if self.n_features is None:
            raise RuntimeError('n_features is unknown. Fit the fuzzy model first.')
        self.model = AttentionConvLSTM(n_clusters=self.n_clusters, n_features=self.n_features, attention_dim=ATTENTION_DIM, cnn_filters=CNN_FILTERS, cnn_kernel_size=CNN_KERNEL_SIZE, lstm_units=LSTM_UNITS, dense_units=DENSE_UNITS, dropout_rate=DROPOUT_RATE).to(self.device)

    def _make_train_val_split(self, X_embedding: np.ndarray, y_train: np.ndarray, validation_ratio: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        y_train = np.asarray(y_train, dtype=int)
        classes, counts = np.unique(y_train, return_counts=True)
        can_stratify = len(classes) == 2 and np.min(counts) >= 2 and (len(y_train) >= 10)
        try:
            return train_test_split(X_embedding, y_train, test_size=validation_ratio, random_state=self.random_state, stratify=y_train if can_stratify else None)
        except Exception:
            rng = np.random.default_rng(self.random_state)
            indices = np.arange(len(y_train))
            rng.shuffle(indices)
            n_validation = max(1, int(round(validation_ratio * len(indices))))
            n_validation = min(n_validation, len(indices) - 1)
            validation_indices = indices[:n_validation]
            training_indices = indices[n_validation:]
            return (X_embedding[training_indices], X_embedding[validation_indices], y_train[training_indices], y_train[validation_indices])

    def fit(self, X_train_raw: np.ndarray, y_train: np.ndarray, batch_size: int=64, epochs: int=50, validation_ratio: float=0.1) -> None:
        set_seed(self.random_state)
        X_train_raw = np.asarray(X_train_raw, dtype=float)
        y_train = np.asarray(y_train, dtype=int)
        if len(np.unique(y_train)) < 2:
            raise ValueError('FEDL training requires both defect classes in the source data.')
        X_train_log = log_transform_features(X_train_raw)
        self.fit_fuzzy_model(X_train_log)
        X_embedding = self.transform_to_fuzzy_embedding(X_train_log)
        X_training, X_validation, y_training, y_validation = self._make_train_val_split(X_embedding, y_train, validation_ratio)
        training_dataset = FuzzyDataset(X_training, y_training)
        validation_dataset = FuzzyDataset(X_validation, y_validation)
        loader_generator = torch.Generator()
        loader_generator.manual_seed(self.random_state)
        training_loader = DataLoader(training_dataset, batch_size=batch_size, shuffle=True, generator=loader_generator)
        validation_loader = DataLoader(validation_dataset, batch_size=batch_size, shuffle=False)
        self.build_dl_model()
        assert self.model is not None
        criterion = nn.BCEWithLogitsLoss()
        optimizer = torch.optim.Adam(self.model.parameters(), lr=LEARNING_RATE)
        best_validation_auc = -np.inf
        best_validation_loss = np.inf
        best_state = None
        no_improvement = 0
        for epoch in range(epochs):
            self.model.train()
            for X_batch, y_batch in training_loader:
                X_batch = X_batch.to(self.device)
                y_batch = y_batch.to(self.device)
                optimizer.zero_grad()
                logits = self.model(X_batch)
                loss = criterion(logits, y_batch)
                if not torch.isfinite(loss):
                    continue
                loss.backward()
                optimizer.step()
            self.model.eval()
            validation_probabilities: List[float] = []
            validation_labels: List[float] = []
            validation_loss_sum = 0.0
            validation_seen = 0
            with torch.no_grad():
                for X_batch, y_batch in validation_loader:
                    X_batch = X_batch.to(self.device)
                    y_batch_device = y_batch.to(self.device)
                    logits = self.model(X_batch)
                    loss = criterion(logits, y_batch_device)
                    probabilities = torch.sigmoid(logits)
                    batch_n = X_batch.size(0)
                    validation_loss_sum += float(loss.item()) * batch_n
                    validation_seen += batch_n
                    validation_probabilities.extend(probabilities.cpu().numpy().tolist())
                    validation_labels.extend(y_batch.numpy().tolist())
            validation_probabilities_array = np.asarray(validation_probabilities, dtype=float)
            validation_labels_array = np.asarray(validation_labels, dtype=int)
            average_validation_loss = validation_loss_sum / max(validation_seen, 1)
            if len(np.unique(validation_labels_array)) >= 2:
                try:
                    validation_auc = float(roc_auc_score(validation_labels_array, validation_probabilities_array))
                except Exception:
                    validation_auc = float('nan')
            else:
                validation_auc = float('nan')
            improved = False
            if np.isfinite(validation_auc):
                if validation_auc > best_validation_auc + 0.0001:
                    best_validation_auc = validation_auc
                    improved = True
            elif average_validation_loss < best_validation_loss - 1e-06:
                best_validation_loss = average_validation_loss
                improved = True
            if improved:
                best_state = copy.deepcopy(self.model.state_dict())
                no_improvement = 0
            else:
                no_improvement += 1
                if no_improvement >= EARLY_STOPPING_PATIENCE:
                    break
        if best_state is not None:
            self.model.load_state_dict(best_state)

    def predict_proba(self, X_raw: np.ndarray) -> np.ndarray:
        if self.model is None:
            raise RuntimeError('FEDL deep-learning model has not been trained.')
        X_raw = np.asarray(X_raw, dtype=float)
        X_log = log_transform_features(X_raw)
        X_embedding = self.transform_to_fuzzy_embedding(X_log)
        dummy_labels = np.zeros(X_embedding.shape[0], dtype=np.float32)
        dataset = FuzzyDataset(X_embedding, dummy_labels)
        loader = DataLoader(dataset, batch_size=PREDICT_BATCH_SIZE, shuffle=False)
        self.model.eval()
        probabilities_all: List[float] = []
        with torch.no_grad():
            for X_batch, _ in loader:
                X_batch = X_batch.to(self.device)
                logits = self.model(X_batch)
                probabilities = torch.sigmoid(logits)
                probabilities_all.extend(probabilities.cpu().numpy().tolist())
        return np.asarray(probabilities_all, dtype=float).ravel()

def get_common_features(projects, label="defect"):
    if not projects:
        return []
    frames = list(projects.values())
    common = set(frames[0].columns) - {label}
    for df in frames[1:]:
        common &= set(df.columns) - {label}
    return [feature for feature in frames[0].columns if feature in common]


def prepare_fedl_project(df, common_features, label="defect"):
    frame = df[common_features + [label]].copy()
    frame = frame.replace([np.inf, -np.inf], np.nan).dropna().copy()
    if frame.empty:
        return None
    frame = frame.drop_duplicates(keep="first").copy()
    try:
        conflicts = frame.groupby(common_features, dropna=False)[label].nunique()
        bad = conflicts[conflicts > 1].index
        if len(bad):
            mask = frame.set_index(common_features).index.isin(bad)
            frame = frame[~mask].copy()
    except Exception:
        pass
    frame = frame.reset_index(drop=True)
    if frame.empty:
        return None
    return (frame[common_features].to_numpy(dtype=float),
            frame[label].to_numpy(dtype=int))


def run_fedl(projects, label="defect", seed=42, dataset_seed_offset=0,
             device=None, n_clusters=N_CLUSTERS, epochs=EPOCHS):
    if len(projects) < 2:
        return []
    common_features = get_common_features(projects, label)
    if not common_features:
        return []
    prepared_projects = {}
    for name, df in projects.items():
        prepared = prepare_fedl_project(df, common_features, label)
        if prepared is not None:
            prepared_projects[name] = prepared
    if len(prepared_projects) < 2:
        return []
    results = []
    for target_index, target_name in enumerate(prepared_projects):
        source_names = [name for name in prepared_projects if name != target_name]
        X_source = np.vstack([prepared_projects[name][0] for name in source_names])
        y_source = np.concatenate([prepared_projects[name][1] for name in source_names])
        X_target, y_target = prepared_projects[target_name]
        if len(np.unique(y_source)) < 2:
            continue
        run_seed = seed + dataset_seed_offset + target_index * 1000
        set_seed(run_seed)
        model = FEDL_C200(n_clusters=n_clusters, m_fuzziness=FCM_FUZZINESS,
                          max_fcm_iter=FCM_MAX_ITER, fcm_tol=FCM_TOL,
                          random_state=run_seed, device=device)
        model.fit(X_source, y_source, batch_size=BATCH_SIZE, epochs=epochs,
                  validation_ratio=VALIDATION_RATIO)
        p_target = model.predict_proba(X_target)
        results.append({"target_project": target_name,
                        "source_projects": source_names,
                        "y_true": y_target, "y_prob": p_target})
    return results

