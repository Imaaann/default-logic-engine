

# Default Logic Engine


This is a default logic engine built primary in the python language :D


## Installation

To install and run this project you need

### Requirements

- `python` >= 3.12
- `pip` or any package manager (preferably `uv`)

### Steps

- **with uv**
```bash
    cd default-logic-engine
    uv sync
    uv run python -m default_logic_engine.main
```

- **with pip**
```bash
  cd default-logic-engine
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
  PYTHONPATH=src python3 -m default_logic_engine.main
```
