"""Train the thermal defect YOLO detector."""
from training.train_common import run_training


if __name__ == "__main__":
    run_training("thermal_defect_detection", "Train Solar Inspect thermal defect detection", None)
