# OpenErrorPro

This project extends the original OpenErrorPro with support for parallel processes. It analyzes the reliability of systems described as DEPMs (dual-graph error propagation models). A model can contain several processes that run in parallel.

## Requirements

```bash
sudo apt install graphviz libgraphviz-dev
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # stormpy, pyyaml, pygraphviz
pip install matplotlib numpy pandas      # only for the plotting scripts
```

## Running

Run every script from the repository root with the root on `PYTHONPATH`:

```bash
export PYTHONPATH=.
```

**Render a model to PNG**

```bash
python gui/gui.py models/simple.json -o simple.png
python gui/gui.py --mode mttf -o random.png    # generate a random model instead (probability | mttf | random)
```

**Generate random models**

```bash
python generator/generate.py --config mttf -n 10 --output generated_models
python generator/generate.py --config-path generator/configs/default.yaml -n 10
```

**Compare Storm and Monte Carlo**

```bash
python validation/validate.py --mttf-count 100 --prob-count 100 --output-dir data
python plot.py data/results_mttf.csv data/results_prob.csv
```

This writes `results_mttf.csv`, `results_prob.csv` and `summary.json` to the output directory.

**Translate a model to PRISM and check it with Storm**

```bash
python core/errorpro.py models/simple.json
```