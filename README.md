# Inequality Lab

Inequality Lab v0.2.0 freezes the headless research model at Phase 2A. The local
Russian-language interface supports fixed, heterogeneous ownership. See the
[verification and factorial report](reports/PHASE_2A.md), the
[parameter reference](docs/PARAMETER_REFERENCE.md), and the [roadmap](docs/ROADMAP.md).

## Run the local application

Use the existing named Python 3.12 Conda environment. From this project directory:

~~~sh
conda run --no-capture-output -n inequality-lab streamlit run app.py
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
