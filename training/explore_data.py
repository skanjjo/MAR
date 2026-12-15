import numpy as np
from training.clean_data import NUMERIC

GROUPS = ["category_name", "shipping_mode", "department_name", "order_region"]


def aggregate(data):
    outcomes = data.dropna(subset=["actual_result"]).copy()
    outcomes["month"] = outcomes.order_datetime.dt.strftime("%Y-%m")
    distributions = {}
    for field in NUMERIC:
        counts, edges = np.histogram(data[field], bins=12)
        distributions[field] = {
            "histogram": {"counts": counts.tolist(), "edges": edges.tolist()},
            "quartiles": data[field].quantile([0, .25, .5, .75, 1]).tolist(),
        }

    def rates(field):
        values = outcomes.groupby(field)["actual_result"].agg(["size", "mean"]).reset_index()
        return values.rename(columns={field: "label", "size": "count", "mean": "rate"}).to_dict("records")

    return {
        "distributions": {"numeric": distributions, "categorical": {
            field: data[field].value_counts().to_dict() for field in GROUPS
        }},
        "correlation": data[NUMERIC].corr().to_dict(),
        "risks": {field: rates(field) for field in GROUPS},
        "trends": rates("month"),
        "summary": {"rows": len(data), "known_outcomes": len(outcomes),
                    "late": int(outcomes.actual_result.sum()), "late_rate": float(outcomes.actual_result.mean())},
    }
