import numpy as np
import pandas as pd

from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


def prepare_cfps_projects(projects):

    global_features = sorted({
        c for df in projects.values()
        for c in df.columns if c != "bug"
    })

    prepared_projects = {}

    for name, df in projects.items():
        X = df.reindex(columns=global_features)
        X = X.apply(pd.to_numeric, errors="coerce").fillna(0.0)
        X["bug"] = df["bug"].astype(int).to_numpy()
        prepared_projects[name] = X

    return prepared_projects, global_features


def get_meta_features(df, global_features):

    X = df[global_features]

    means = X.mean().to_numpy(dtype=float)
    stds = X.std().fillna(0.0).to_numpy(dtype=float)

    return np.concatenate([means, stds])


def compute_similarity(meta_target, meta_source):

    distance = np.linalg.norm(meta_target - meta_source)

    return 1.0 / (1.0 + distance)


def make_classifiers(seed=42, applicability=False):

    mlp = (
        MLPClassifier(
            hidden_layer_sizes=(64,),
            max_iter=1000,
            random_state=seed
        )
        if applicability else
        MLPClassifier(
            max_iter=1000,
            random_state=seed
        )
    )

    return {
        "LR": LogisticRegression(
            max_iter=1000, random_state=seed
        ),
        "RF": RandomForestClassifier(random_state=seed),
        "KNN": KNeighborsClassifier(),
        "NB": GaussianNB(),
        "SVM": SVC(probability=True, random_state=seed),
        "DNN": mlp
    }


def compute_applicability_matrix(projects, global_features, seed=42):

    classifiers = make_classifiers(seed, applicability=True)

    applicability_matrix = {
        target: {source: 0.0 for source in projects}
        for target in projects
    }

    for target, target_df in projects.items():

        X_target = target_df[global_features]
        y_target = target_df["bug"].to_numpy()

        for source, source_df in projects.items():

            if source == target:
                continue

            X_source = source_df[global_features]
            y_source = source_df["bug"].to_numpy()

            scaler = StandardScaler()

            try:
                X_source_scaled = scaler.fit_transform(X_source)
                X_target_scaled = scaler.transform(X_target)
            except Exception:
                continue

            f1_scores = []

            for clf in classifiers.values():

                model = clone(clf)

                try:
                    model.fit(X_source_scaled, y_source)
                    y_pred = model.predict(X_target_scaled)

                    score = f1_score(
                        y_target, y_pred, zero_division=0
                    )
                except Exception:
                    score = 0.0

                f1_scores.append(score)

            applicability_matrix[target][source] = np.mean(f1_scores)

    return applicability_matrix


def get_recommended_scores(
    similarity_scores,
    applicability_matrix,
    historical_projects
):

    rec_scores = {}

    for i in historical_projects:

        rec_scores[i] = sum(
            similarity_scores[j] * applicability_matrix[j][i]
            for j in historical_projects
            if i != j
        )

    return rec_scores


def safe_predict_proba(model, X):

    try:
        classes = list(model.classes_)
        probabilities = model.predict_proba(X)

        if 1 in classes:
            return probabilities[:, classes.index(1)]

        return np.full(X.shape[0], float(classes[0] == 1))

    except Exception:
        try:
            return model.predict(X).astype(float)
        except Exception:
            return np.full(X.shape[0], 0.5)


def run_cfps(projects, n_sources=5, seed=42):

    projects, global_features = prepare_cfps_projects(projects)

    if len(projects) < 2 or not global_features:
        return []

    meta_features = {
        name: get_meta_features(df, global_features)
        for name, df in projects.items()
    }

    applicability_matrix = compute_applicability_matrix(
        projects, global_features, seed
    )

    results = []

    for target in projects:

        historical_projects = [
            p for p in projects if p != target
        ]

        similarity_scores = {
            source: compute_similarity(
                meta_features[target],
                meta_features[source]
            )
            for source in historical_projects
        }

        rec_scores = get_recommended_scores(
            similarity_scores,
            applicability_matrix,
            historical_projects
        )

        recommended_sources = sorted(
            rec_scores,
            key=rec_scores.get,
            reverse=True
        )

        n_select = min(
            max(1, n_sources),
            len(recommended_sources)
        )

        selected_sources = recommended_sources[:n_select]

        train_df = pd.concat(
            [projects[p] for p in selected_sources],
            ignore_index=True
        )

        test_df = projects[target]

        X_train = train_df[global_features]
        y_train = train_df["bug"].to_numpy()

        X_test = test_df[global_features]
        y_test = test_df["bug"].to_numpy()

        scaler = StandardScaler()

        try:
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
        except Exception:
            continue

        classifiers = make_classifiers(seed)

        for clf_name, clf in classifiers.items():

            model = clone(clf)

            try:
                model.fit(X_train_scaled, y_train)

                p_target = safe_predict_proba(
                    model, X_test_scaled
                )

                results.append({
                    "target_project": target,
                    "classifier": clf_name,
                    "source_projects": selected_sources,
                    "y_true": y_test,
                    "y_prob": p_target
                })

            except Exception:
                continue

    return results
