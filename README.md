# ArtBotClark
Art bots for Clark

## Dev Setup

```cmdline
py -m venv .venv
.venv/Scripts/activate   # Windows: .venv\Scripts\activate

pip install uv
py -m uv pip install -e ".[dev]"
```

## Install

```cmdline
pyinstaller ArtBotClark.spec
```
