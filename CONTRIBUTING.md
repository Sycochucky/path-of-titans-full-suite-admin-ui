# Contributing

## Development Setup

1. Install Python 3.12+
2. Install dependencies:

```powershell
python -m pip install -r .\requirements.txt
```

3. Run the app:

```powershell
python .\pot_server_gui_ctk.py
```

## Testing

Run tests before opening a PR:

```powershell
python -m pytest -q
```

## Coding Notes

- Keep token handling secure: never persist raw tokens.
- Preserve output compatibility for generated server files.
- Prefer small focused changes and add tests for behavior changes.

## Pull Requests

- Include a short summary, screenshots (if UI changes), and test results.
- Note any migration or config behavior changes clearly.

