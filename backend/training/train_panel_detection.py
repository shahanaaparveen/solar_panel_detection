"""Train the panel-localization YOLO detector."""
from training.train_common import run_training


if __name__ == "__main__":
    run_training("panel_detection", "Train Solar Inspect panel detection", None)
