# Inequality Lab

Inequality Lab v0.2.0 freezes the headless research model at Phase 2A. The local
Russian-language interface supports fixed, heterogeneous ownership. See the
[verification and factorial report](reports/PHASE_2A.md), the
[parameter reference](docs/PARAMETER_REFERENCE.md), and the [roadmap](docs/ROADMAP.md).

## Run the local application

Use the existing named Python 3.12 Conda environment. From this project directory:

~~~sh
conda run --no-capture-output -n inequality-lab streamlit run app.py --server.address 127.0.0.1
~~~

Open [Inequality Lab](http://127.0.0.1:8501). The server binds to the local
loopback address. Native Streamlit theme settings define the light palette.
The configuration page confirms a snapshot, and the simulation page launches it.
Results and saved scenarios persist across browser sessions under
`runs/research`. Set `INEQUALITY_LAB_DATA` to use a different local directory.
Keep the Streamlit process running while using the interface.

On a fresh installation choose the [Conda declaration](environment.yml) or the
[exact Apple Silicon package list](conda-osx-arm64.lock).

~~~sh
conda env create -f environment.yml
# Alternatively, on osx-arm64
conda create -n inequality-lab --file conda-osx-arm64.lock
~~~

## Headless execution and tests

~~~sh
conda run -n inequality-lab python -m pytest -q
PYTHONPATH=src conda run -n inequality-lab python -m inequality_lab defaults --output example.json
PYTHONPATH=src conda run -n inequality-lab python -m inequality_lab preview --config example.json
PYTHONPATH=src conda run -n inequality-lab python -m inequality_lab run --config example.json --output example-result.json
~~~

Use a new output filename for each headless run. The
local Phase 1B reference archive (`reference/phase1b.zip`) contains the pre-extension sources,
tests, controls, local comparison results and exact package list. Scenario JSON
without a version, or marked version 1, opens as schema 2 with equal shares.

## Reference

- [Minimal economy](docs/MODEL_SPECIFICATION.md) and [accounts](docs/ACCOUNTING.md)
- [Parameters](docs/PARAMETERS.md) and [generated registry](docs/PARAMETER_REFERENCE.md)
- [Assumptions](docs/ASSUMPTIONS.md), [architecture](docs/ARCHITECTURE.md),
  [verification plan](docs/VALIDATION.md) and [development rules](AGENTS.md)
- The mathematical page exports Markdown and XeLaTeX source. The LaTeX export
  uses a font with Cyrillic characters.

Refresh the generated parameter reference after schema edits.

~~~sh
PYTHONPATH=src conda run --no-capture-output -n inequality-lab python -m inequality_lab.registry > docs/PARAMETER_REFERENCE.md
~~~

## Release packaging

Keep the ZIP files in `reference/` locally. Attach
`reference/inequality-lab-v0.2.0.zip` as a separate asset on the GitHub Release
for tag `v0.2.0` after publication approval. The archive includes its own
file checksum manifest. Regression tests use checksums generated from the
archived Phase 1B trajectories and verify the archive directly when available.

## Streamlit Community Cloud

Deploy from the private GitHub repository using `main` and `app.py`. Select
Python 3.12 and set `INEQUALITY_LAB_CLOUD = "1"` in deployment secrets. The
platform resolves the existing Conda declaration for Linux. Keep app visibility
private unless public access has been approved.

Each browser session has its own temporary store. Export results before
closing the session. The cloud interface limits single runs to 2,000 households,
40 firms, 120 months, 120,000 household-months and 30,000 household snapshot
records. Limits also cover input dimensions, 12 runs and 450,000 household-months
per experiment, one compute task at a time, and 30 saved records or 64 MiB
per session. These limits do not affect local runs or economic rules.
