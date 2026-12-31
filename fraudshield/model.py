"""Reproducible training and transparent model explanations, on synthetic data."""

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    average_precision_score,
    roc_auc_score,
    confusion_matrix,
)

FEATURES = [
    "log_amount",
    "amount_ratio",
    "new_device",
    "new_location",
    "attempts",
    "night",
    "international",
]
LABELS = dict(
    zip(
        FEATURES,
        [
            "Transaction amount",
            "Amount vs usual spend",
            "New device",
            "Unusual location",
            "Recent attempts",
            "Night transaction",
            "International transaction",
        ],
    )
)


def generate_dataset(n=12000, seed=42):
    rng = np.random.default_rng(seed)
    amounts = np.clip(rng.lognormal(8.15, 1.15, n), 20, 500000)
    usual = np.clip(rng.lognormal(8.35, 0.55, n), 300, 50000)
    X = pd.DataFrame(
        {
            "log_amount": np.log1p(amounts),
            "amount_ratio": np.minimum(amounts / usual, 25),
            "new_device": rng.binomial(1, 0.16, n),
            "new_location": rng.binomial(1, 0.14, n),
            "attempts": 1 + rng.poisson(0.9, n),
            "night": rng.binomial(1, 0.22, n),
            "international": rng.binomial(1, 0.09, n),
        }
    )
    logits = (
        -7.7
        + 0.22 * X.log_amount
        + 0.35 * X.amount_ratio
        + 1.65 * X.new_device
        + 1.55 * X.new_location
        + 0.46 * X.attempts
        + 0.65 * X.night
        + 1.0 * X.international
    )
    y = rng.binomial(1, 1 / (1 + np.exp(-logits)))
    return X, y


def feature_row(
    amount, usual, new_device, new_location, attempts, night, international
):
    return pd.DataFrame(
        [
            [
                np.log1p(amount),
                min(amount / max(usual, 1), 25),
                int(new_device),
                int(new_location),
                attempts,
                int(night),
                int(international),
            ]
        ],
        columns=FEATURES,
    )


class FraudModel:
    def __init__(self):
        X, y = generate_dataset()
        train, test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, stratify=y, random_state=42
        )
        models = {
            "Logistic regression": make_pipeline(
                StandardScaler(), LogisticRegression(max_iter=500)
            ),
            "Random forest": RandomForestClassifier(
                n_estimators=80,
                max_depth=10,
                min_samples_leaf=8,
                random_state=42,
                n_jobs=2,
            ),
        }
        models["Gradient boosting"] = GradientBoostingClassifier(
            n_estimators=60, max_depth=3, random_state=42
        )
        self.models = models
        self.metrics = []
        for name, model in models.items():
            model.fit(train, y_train)
            probs = model.predict_proba(test)[:, 1]
            pred = (probs >= 0.4).astype(int)
            self.metrics.append(
                {
                    "model": name,
                    "accuracy": float(accuracy_score(y_test, pred)),
                    "precision": float(precision_score(y_test, pred, zero_division=0)),
                    "recall": float(recall_score(y_test, pred, zero_division=0)),
                    "f1": float(f1_score(y_test, pred, zero_division=0)),
                    "pr_auc": float(average_precision_score(y_test, probs)),
                    "roc_auc": float(roc_auc_score(y_test, probs)),
                    "confusion_matrix": confusion_matrix(
                        y_test, pred, labels=[0, 1]
                    ).tolist(),
                }
            )
        self.model = models["Logistic regression"]
        self.dataset = {
            "rows": len(X),
            "test_rows": len(test),
            "fraud_rate": float(np.mean(y)),
            "threshold": 0.4,
            "source": "Generated synthetic data, seed 42",
        }

    def predict(self, X):
        probability = float(self.model.predict_proba(X)[0, 1])
        scaler = self.model.named_steps["standardscaler"]
        clf = self.model.named_steps["logisticregression"]
        contributions = scaler.transform(X)[0] * clf.coef_[0]
        explanation = sorted(
            [
                {
                    "feature": LABELS[f],
                    "value": round(float(X.iloc[0][f]), 3),
                    "impact": round(float(c), 4),
                }
                for f, c in zip(FEATURES, contributions)
            ],
            key=lambda x: abs(x["impact"]),
            reverse=True,
        )
        return round(probability * 100, 2), explanation
