# Satisfactory energy grid

Satisfactory mod that exports live power grid data, with a Python pipeline and dashboard,
a load disaggregation evaluation and the recorded dataset.

Code and data for the chapter *Exploring the Satisfactory Grid for Applied Data Science and
Energy Education* by Emir Sinanović, Kai Schweighofer and Wilfried Elmenreich.

| Folder | Content |
|---|---|
| `mod/` | EnergyGridExporter, the game mod (C++) |
| `pipeline/` | logger (WebSocket to SQLite) and dashboard (Plotly Dash) |
| `evaluation/` | load disaggregation: script and results |
| `data/` | main dataset (SQLite) |

## Record and view your own factory

Install the mod (see `mod/README.md`), load a game, then:

```bash
pip install -r pipeline/requirements.txt
python pipeline/logger.py --db recording.sqlite
python pipeline/dashboard.py --db recording.sqlite   # second terminal, http://127.0.0.1:8050
```

The dashboard needs at least one recorded sample before it starts.

## Reproduce the evaluation

```bash
pip install -r evaluation/requirements.txt
gunzip -k data/satisfactory_energy_grid.sqlite.gz
python evaluation/evaluate.py data/satisfactory_energy_grid.sqlite out/
```

The run uses the CPU only. Results for the neural network can differ slightly between machines.

## Licences

Code: MIT (`LICENSE`). Dataset: CC BY 4.0 (`data/LICENSE.md`). Third-party code is listed in `mod/README.md`.

Satisfactory is a game by Coffee Stain Studios. This project is not affiliated with Coffee Stain.

## Use of generative AI

Most of the original machine-learning code was generated with AI tools. Claude (Anthropic) was used to
revise the code, to write the evaluation script and to draft the documentation.
