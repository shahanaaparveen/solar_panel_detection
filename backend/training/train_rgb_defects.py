"""Train the RGB defect YOLO detector."""
from training.train_common import run_training


if __name__ == "__main__":
    run_training("rgb_defect_detection", "Train Solar Inspect RGB defect detection", None)
