# Contributing to MCNX

**English** | [Português (BR)](CONTRIBUTING.pt-BR.md)

Contributions, suggestions, bug fixes, and improvements are very welcome!

## Running Locally

```powershell
git clone https://github.com/istefanexo/MCNX.git
cd MCNX
pip install -r requirements.txt
python mcnx_app.py
```

## Running Tests

Before opening a Pull Request, make sure the full test suite passes:

```powershell
python -m unittest discover -s tests -v
```

## Project Guidelines

- **Zero secret leaks:** never commit tokens, passwords, API keys, or personal paths in code or tests.
- **Safe UI rendering:** in the frontend (`web/`), avoid interpolating external data into `innerHTML` — use `textContent` and DOM element creation.
- **License & attribution (`Apache-2.0` + `NOTICE`):** all contributions fall under the **Apache License 2.0** (Section 5) and must preserve copyright headers as well as `LICENSE` and `NOTICE` crediting **[@istefanexo](https://github.com/istefanexo)**.
