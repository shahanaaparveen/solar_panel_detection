"""Validation-only confidence operating-point sweeps; NMS and IoU remain separate."""
from pathlib import Path

from .detection_metrics import compute_detection_metrics

DEFAULT_CONFIDENCE_THRESHOLDS = (0.10, 0.15, 0.20, 0.22, 0.25, 0.30, 0.40, 0.50)


def calibrate_confidence_thresholds(samples, predictions, class_names, thresholds=DEFAULT_CONFIDENCE_THRESHOLDS):
    values = sorted({float(value) for value in thresholds})
    if not values or any(not 0.0 <= value <= 1.0 for value in values):
        raise ValueError("Confidence thresholds must be a nonempty set in [0, 1]")
    rows = []
    for confidence in values:
        report = compute_detection_metrics(
            samples, predictions, class_names, confidence_threshold=confidence,
        )
        metrics = report.get("metrics") or {}
        rows.append({
            "confidence_threshold": confidence,
            "metrics": {key: metrics.get(key) for key in (
                "precision", "recall", "f1", "false_positive_count", "false_negative_count",
                "ground_truth_count", "prediction_count",
            )},
            "per_class": report.get("per_class", {}),
        })
    return rows


def write_threshold_plots(calibration, output_stem):
    """Write dependency-free SVG operating-point and precision-recall plots."""
    output_stem = Path(output_stem)
    output_stem.parent.mkdir(parents=True, exist_ok=True)
    rows = calibration["thresholds"]
    x_values = [row["confidence_threshold"] for row in rows]
    x_min, x_max = min(x_values), max(x_values)
    left, top, width, height = 58, 20, 520, 300

    def point(x, y):
        px = left + (0.5 * width if x_max == x_min else (x - x_min) / (x_max - x_min) * width)
        py = top + (1.0 - max(0.0, min(1.0, y))) * height
        return f"{px:.1f},{py:.1f}"

    def svg(title, series, x_label):
        lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="380" viewBox="0 0 800 380">',
                 '<rect width="800" height="380" fill="white"/>',
                 f'<text x="320" y="16" text-anchor="middle" font-family="sans-serif" font-size="14">{title}</text>',
                 f'<path d="M{left},{top} V{top+height} H{left+width}" fill="none" stroke="#475569"/>']
        for fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
            y = top + (1 - fraction) * height
            lines.append(f'<path d="M{left},{y:.1f} H{left+width}" stroke="#e2e8f0"/>')
            lines.append(f'<text x="{left-8}" y="{y+4:.1f}" text-anchor="end" font-family="sans-serif" font-size="10">{fraction:.2f}</text>')
        for index, (name, values, color) in enumerate(series):
            coords = " ".join(point(x, y) for x, y in values if y is not None)
            if coords:
                lines.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2"/>')
                legend_y = 36 + index * 17
                lines.append(f'<path d="M600,{legend_y} h18" stroke="{color}" stroke-width="2"/>')
                lines.append(f'<text x="623" y="{legend_y+4}" font-family="sans-serif" font-size="10">{name}</text>')
        lines.extend([
            f'<text x="{left+width/2}" y="365" text-anchor="middle" font-family="sans-serif" font-size="11">{x_label}</text>',
            '<text x="15" y="170" transform="rotate(-90 15 170)" text-anchor="middle" font-family="sans-serif" font-size="11">Score</text>',
            '</svg>',
        ])
        return "\n".join(lines)

    operating_series = []
    for key, label, color in (("precision", "Precision", "#2563eb"),
                              ("recall", "Recall", "#dc2626"), ("f1", "F1", "#059669")):
        operating_series.append((label, [(row["confidence_threshold"], row["metrics"].get(key)) for row in rows], color))
    confidence_path = output_stem.with_name(output_stem.name + "_confidence.svg")
    confidence_path.write_text(svg("Confidence operating points", operating_series, "Confidence threshold"), encoding="utf-8")

    class_ids = sorted({class_id for row in rows for class_id in row["per_class"]}, key=str)
    colors = ("#2563eb", "#dc2626", "#059669", "#9333ea", "#d97706", "#0891b2")
    pr_series = []
    for index, class_id in enumerate(class_ids):
        values = [(row["per_class"][class_id].get("recall"), row["per_class"][class_id].get("precision"))
                  for row in rows if class_id in row["per_class"]]
        class_name = next((row["per_class"][class_id].get("class_name") for row in rows
                           if class_id in row["per_class"]), class_id)
        pr_series.append((str(class_name), values, colors[index % len(colors)]))
    pr_path = output_stem.with_name(output_stem.name + "_precision_recall.svg")
    # PR curves use recall on x; map the points with a fixed [0,1] horizontal domain.
    old_min, old_max = x_min, x_max
    x_min, x_max = 0.0, 1.0
    pr_path.write_text(svg("Confidence-sweep precision-recall curve", pr_series, "Recall"), encoding="utf-8")
    x_min, x_max = old_min, old_max
    return {"confidence_plot": str(confidence_path), "precision_recall_plot": str(pr_path)}
