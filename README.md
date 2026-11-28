

# Default Logic Engine


This is a default logic engine built primary in the python language :D


## Installation

To install and run this project you need

### Requirements

- `python` >= 3.12
- `pip` or any package manager (preferably `uv` as it is the superior tool)



### Installing uv

*Linux / macOS*
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

*Windows (PowerShell)*
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

*Any platform, via pip*
```bash
pip install uv
```

Restart your terminal afterwards so `uv` is on your PATH, then check it with:
```bash
uv --version
```




### Steps

- **with uv**
```bash
    cd default-logic-engine
    uv sync
    uv run default-logic-engine
```

- **with pip**

  *Linux / macOS*
  ```bash
  cd default-logic-engine
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -e .
  python -m default_logic_engine.main
  ```

  *Windows (PowerShell)*
  ```powershell
  cd default-logic-engine
  py -m venv .venv
  .venv\Scripts\Activate.ps1
  pip install -e .
  python -m default_logic_engine.main
  ```

  *Windows (cmd)*
  ```bat
  cd default-logic-engine
  py -m venv .venv
  .venv\Scripts\activate.bat
  pip install -e .
  python -m default_logic_engine.main
  ```


INCASE FOR DEPENDENCY PROBLEMS ON LINUX, attempt:
```
sudo apt install libxcb-cursor0       
```