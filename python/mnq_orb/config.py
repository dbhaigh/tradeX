from pathlib import Path
import yaml

def load_config(directory="config"):
    p = Path(directory)
    return tuple(yaml.safe_load((p / f).read_text()) for f in
                 ("strategy.yaml", "risk.yaml", "execution.yaml"))
