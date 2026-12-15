from time import perf_counter

from sklearn.calibration import calibration_curve
from sklearn.metrics import (accuracy_score, brier_score_loss, confusion_matrix, f1_score,
                             precision_recall_curve, precision_score, recall_score, roc_auc_score, roc_curve)


def pairs(first, second):
    return [[float(first[i]), float(second[i])] for i in range(len(first))]


def evaluate(model, x, y, threshold):
    start = perf_counter()
    p = model.predict_proba(x)[:, 1]
    seconds = perf_counter() - start
    predicted = p >= threshold
    fpr, tpr, _ = roc_curve(y, p, drop_intermediate=True)
    precision, recall, _ = precision_recall_curve(y, p, drop_intermediate=True)
    observed, expected = calibration_curve(y, p, n_bins=10)
    return dict(
        accuracy=accuracy_score(y, predicted), precision=precision_score(y, predicted, zero_division=0),
        recall=recall_score(y, predicted, zero_division=0), f1_score=f1_score(y, predicted, zero_division=0),
        roc_auc=roc_auc_score(y, p), brier_score=brier_score_loss(y, p),
        confusion_matrix=confusion_matrix(y, predicted, labels=[0, 1]).tolist(),
        roc=pairs(fpr, tpr), pr=pairs(recall, precision), calibration=pairs(expected, observed),
        prediction_seconds=seconds,
    )
