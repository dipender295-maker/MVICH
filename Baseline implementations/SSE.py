from __future__ import annotations

import hashlib
import os
import re
from typing import Any, Dict, List

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import RobertaModel, RobertaTokenizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.svm import SVC


SEED = 42
TARGET_TEST_RATIO = 0.2
PRETRAINED_MODEL_NAME = 'microsoft/codebert-base'
NODE_VOCAB_SIZE = 500
NODE_EMBED_DIM = 128
ABS_GRU_HIDDEN_DIM = 768
SEMANTIC_DIM = 768
FUSED_DIM = 512
SUBTREE_GRU_HIDDEN_DIM = 384
BI_LSTM_HIDDEN_DIM = 384
NUM_CLASSES = 2
NUM_LEAVES = 50
PATH_LENGTH = 20
NUM_SUBTREES = 3
MAX_TOKEN_LENGTH = 512
SEMANTIC_BATCH_SIZE = 8
DEVICE = 'auto'


def stable_int_seed(text: str, base_seed: int) -> int:
    digest = hashlib.sha256(text.encode('utf-8')).hexdigest()
    value = int(digest[:16], 16)
    return int((value + base_seed) % (2 ** 31 - 1))


def get_device() -> torch.device:
    if DEVICE.lower() == 'auto':
        return torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    return torch.device(DEVICE)


def preprocess_code(code_str: str) -> str:
    code_str = re.sub('(?m)^\\s*#.*\\n?', '', code_str)
    code_str = re.sub('(?m)^\\s*import .*?\\n?', '', code_str)
    code_str = re.sub('(?m)^\\s*from .*? import .*?\\n?', '', code_str)
    code_str = os.linesep.join([s for s in code_str.splitlines() if s.strip()])
    return code_str


def row_to_code_string(row: pd.Series, feature_cols: List[str]) -> str:
    return ' '.join([str(row[col]) for col in feature_cols])


def split_ast_into_subtrees(abs_path_seq: torch.Tensor, num_subtrees: int=3) -> List[torch.Tensor]:
    num_leaves = abs_path_seq.size(0)
    indices = torch.arange(num_leaves, device=abs_path_seq.device)
    group_size = num_leaves // num_subtrees
    subtree_groupings = []
    for i in range(num_subtrees):
        start = i * group_size
        if i == num_subtrees - 1:
            subgroup = indices[start:]
        else:
            subgroup = indices[start:start + group_size]
        subtree_groupings.append(subgroup)
    return subtree_groupings


class SemanticEncoder(nn.Module):

    def __init__(self, pretrained_model_name: str):
        super().__init__()
        self.model = RobertaModel.from_pretrained(pretrained_model_name)

    def forward(self, input_ids: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
        outputs = self.model(input_ids=input_ids, attention_mask=attention_mask)
        return outputs.last_hidden_state[:, 0, :]


class AbsolutePathEncoder(nn.Module):

    def __init__(self, node_vocab_size: int, embed_dim: int, gru_hidden_dim: int):
        super().__init__()
        self.embedding = nn.Embedding(node_vocab_size, embed_dim)
        self.gru = nn.GRU(embed_dim, gru_hidden_dim, batch_first=True)

    def forward(self, path_seq: torch.Tensor) -> torch.Tensor:
        embedded = self.embedding(path_seq)
        _, hidden = self.gru(embedded)
        return hidden.squeeze(0)


class SubtreeEncoder(nn.Module):

    def __init__(self, fused_dim: int, subtree_gru_hidden_dim: int):
        super().__init__()
        self.bi_gru = nn.GRU(fused_dim, subtree_gru_hidden_dim, batch_first=True, bidirectional=True)

    def forward(self, fused_features: torch.Tensor) -> torch.Tensor:
        fused_features = fused_features.unsqueeze(0)
        gru_out, _ = self.bi_gru(fused_features)
        pooled, _ = torch.max(gru_out, dim=1)
        return pooled.squeeze(0)


class WholeTreeEncoder(nn.Module):

    def __init__(self, subtree_dim: int, lstm_hidden_dim: int):
        super().__init__()
        self.bi_lstm = nn.LSTM(subtree_dim, lstm_hidden_dim, batch_first=True, bidirectional=True)

    def forward(self, subtree_reps: torch.Tensor) -> torch.Tensor:
        subtree_reps = subtree_reps.unsqueeze(0)
        lstm_out, _ = self.bi_lstm(subtree_reps)
        pooled, _ = torch.max(lstm_out, dim=1)
        return pooled.squeeze(0)


class SSEModel(nn.Module):

    def __init__(self, config: Dict[str, Any]):
        super().__init__()
        self.semantic_encoder = SemanticEncoder(pretrained_model_name=config['pretrained_model_name'])
        self.abs_path_encoder = AbsolutePathEncoder(node_vocab_size=config['node_vocab_size'], embed_dim=config['node_embed_dim'], gru_hidden_dim=config['abs_gru_hidden_dim'])
        self.fuse_semantic = nn.Linear(config['semantic_dim'], config['fused_dim'])
        self.fuse_syntactic = nn.Linear(config['abs_gru_hidden_dim'], config['fused_dim'])
        self.subtree_encoder = SubtreeEncoder(fused_dim=config['fused_dim'], subtree_gru_hidden_dim=config['subtree_gru_hidden_dim'])
        self.whole_tree_encoder = WholeTreeEncoder(subtree_dim=2 * config['subtree_gru_hidden_dim'], lstm_hidden_dim=config['bi_lstm_hidden_dim'])
        self.classifier = nn.Linear(2 * config['bi_lstm_hidden_dim'], config['num_classes'])

    def extract_representation_from_semantic(self, semantic_global: torch.Tensor, abs_path_seq: torch.Tensor, subtree_groupings: List[torch.Tensor]) -> torch.Tensor:
        if semantic_global.dim() == 1:
            semantic_global = semantic_global.unsqueeze(0)
        num_leaves = abs_path_seq.size(0)
        semantic_leaves = semantic_global.repeat(num_leaves, 1)
        syntactic_leaves = self.abs_path_encoder(abs_path_seq)
        fused_sem = self.fuse_semantic(semantic_leaves)
        fused_syn = self.fuse_syntactic(syntactic_leaves)
        fused_leaves = F.relu(fused_sem + fused_syn)
        subtree_reps = []
        for indices in subtree_groupings:
            if indices.numel() == 0:
                continue
            leaf_feats_sub = fused_leaves[indices]
            subtree_rep = self.subtree_encoder(leaf_feats_sub)
            subtree_reps.append(subtree_rep)
        if not subtree_reps:
            raise ValueError('No subtree representations generated.')
        subtree_reps_tensor = torch.stack(subtree_reps)
        return self.whole_tree_encoder(subtree_reps_tensor)


def build_sse_config() -> Dict[str, Any]:
    return {'pretrained_model_name': PRETRAINED_MODEL_NAME, 'node_vocab_size': NODE_VOCAB_SIZE, 'node_embed_dim': NODE_EMBED_DIM, 'abs_gru_hidden_dim': ABS_GRU_HIDDEN_DIM, 'semantic_dim': SEMANTIC_DIM, 'fused_dim': FUSED_DIM, 'subtree_gru_hidden_dim': SUBTREE_GRU_HIDDEN_DIM, 'bi_lstm_hidden_dim': BI_LSTM_HIDDEN_DIM, 'num_classes': NUM_CLASSES}


def extract_project_sse_features(model: SSEModel, tokenizer: RobertaTokenizer, project_name: str, df: pd.DataFrame, feature_cols: List[str], config: Dict[str, Any], device: torch.device, base_seed: int) -> np.ndarray:
    code_strings = [preprocess_code(row_to_code_string(row, feature_cols)) for _, row in df[feature_cols].iterrows()]
    all_reps: List[np.ndarray] = []
    model.eval()
    with torch.no_grad():
        for batch_start in range(0, len(code_strings), SEMANTIC_BATCH_SIZE):
            batch_end = min(batch_start + SEMANTIC_BATCH_SIZE, len(code_strings))
            batch_text = code_strings[batch_start:batch_end]
            inputs = tokenizer(batch_text, return_tensors='pt', max_length=MAX_TOKEN_LENGTH, truncation=True, padding='max_length')
            input_ids = inputs['input_ids'].to(device)
            attention_mask = inputs['attention_mask'].to(device)
            semantic_batch = model.semantic_encoder(input_ids, attention_mask)
            for local_idx in range(semantic_batch.size(0)):
                global_idx = batch_start + local_idx
                instance_seed = stable_int_seed(f'{project_name}:{global_idx}', base_seed)
                generator = torch.Generator(device=device)
                generator.manual_seed(instance_seed)
                abs_path_seq = torch.randint(low=0, high=config['node_vocab_size'], size=(NUM_LEAVES, PATH_LENGTH), generator=generator, device=device)
                subtree_groupings = split_ast_into_subtrees(abs_path_seq, num_subtrees=NUM_SUBTREES)
                rep = model.extract_representation_from_semantic(semantic_batch[local_idx:local_idx + 1], abs_path_seq, subtree_groupings)
                all_reps.append(rep.detach().cpu().numpy().astype(np.float32))
    return np.vstack(all_reps)


def make_classifiers(seed: int) -> Dict[str, Any]:
    return {'LogisticRegression': LogisticRegression(solver='saga', max_iter=2000, random_state=seed), 'RandomForest': RandomForestClassifier(random_state=seed), 'KNN': KNeighborsClassifier(), 'NaiveBayes': GaussianNB(), 'SVM': SVC(probability=True, random_state=seed), 'DNN': MLPClassifier(hidden_layer_sizes=(64,), max_iter=1000, random_state=seed)}


def safe_predict_proba(model: Any, X: np.ndarray) -> np.ndarray:
    try:
        classes = list(model.classes_)
        p = model.predict_proba(X)
        if 1 in classes:
            return p[:, classes.index(1)]
        return np.full(X.shape[0], float(classes[0] == 1))
    except Exception:
        try:
            decision_values = model.decision_function(X)
            decision_values = np.asarray(decision_values, dtype=float)
            minv = np.min(decision_values)
            maxv = np.max(decision_values)
            return (decision_values - minv) / (maxv - minv + 1e-08)
        except Exception:
            return model.predict(X).astype(float)


def get_common_features(projects):
    frames = list(projects.values())
    if not frames:
        return []

    common = set(frames[0].columns) - {"defect"}

    for df in frames[1:]:
        common &= set(df.columns) - {"defect"}

    return [c for c in frames[0].columns if c in common]


def run_sse(projects, dataset, seed=SEED):
    if len(projects) < 2:
        return []

    common_features = get_common_features(projects)

    if not common_features:
        return []

    np.random.seed(seed)
    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

    config = build_sse_config()
    device = get_device()
    tokenizer = RobertaTokenizer.from_pretrained(config["pretrained_model_name"])
    model = SSEModel(config).to(device)
    model.eval()

    project_names = list(projects)
    feature_cache = {}
    label_cache = {}

    for project_idx, (project_name, df) in enumerate(projects.items()):
        project_frame = (
            df[common_features].apply(pd.to_numeric, errors="coerce").fillna(0.0)
        )

        feature_cache[project_name] = extract_project_sse_features(
            model=model,
            tokenizer=tokenizer,
            project_name=f"{dataset}:{project_name}",
            df=project_frame,
            feature_cols=common_features,
            config=config,
            device=device,
            base_seed=seed + project_idx * 10000,
        )

        label_cache[project_name] = df["defect"].astype(int).to_numpy()

    results = []

    for target_idx, target_name in enumerate(project_names):
        source_names = [name for name in project_names if name != target_name]

        X_source = np.vstack([feature_cache[name] for name in source_names])
        y_source = np.concatenate([label_cache[name] for name in source_names])

        X_target_full = feature_cache[target_name]
        y_target_full = label_cache[target_name]
        n_target = len(y_target_full)

        if n_target < 2:
            continue

        rng = np.random.default_rng(seed + target_idx * 1000)
        test_size = max(1, int(round(TARGET_TEST_RATIO * n_target)))
        test_size = min(test_size, n_target - 1)

        classes, counts = np.unique(y_target_full, return_counts=True)
        test_indices = []

        if len(classes) == 2 and np.all(counts >= 2):
            for class_value, class_count in zip(classes, counts):
                class_idx = np.where(y_target_full == class_value)[0]
                class_test_n = max(1, int(round(TARGET_TEST_RATIO * class_count)))
                class_test_n = min(class_test_n, class_count - 1)
                chosen = rng.choice(class_idx, size=class_test_n, replace=False)
                test_indices.extend(chosen.tolist())

            test_idx_array = np.array(sorted(test_indices), dtype=int)

        else:
            test_idx_array = rng.choice(n_target, size=test_size, replace=False)
            test_idx_array = np.sort(test_idx_array)

        X_test = X_target_full[test_idx_array]
        y_test = y_target_full[test_idx_array]

        for clf_name, clf in make_classifiers(seed).items():
            try:
                clf.fit(X_source, y_source)
                p_target = safe_predict_proba(clf, X_test)
                results.append({
                    "target_project": target_name,
                    "classifier": clf_name,
                    "source_projects": source_names,
                    "test_indices": test_idx_array,
                    "y_true": y_test,
                    "y_prob": p_target,
                })
            except Exception:
                continue

    return results
