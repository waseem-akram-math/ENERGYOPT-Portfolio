# ENERGYOPT
## Battery Asset Optimisation and Predictive Analytics

An independent applied-mathematics and scientific-computing prototype exploring the relationship between energy storage dynamics, predictive control, constrained optimisation, price forecasting and downside risk.

### Results at a glance

| Experiment | Method | Result |
| --- | --- | --- |
| Synthetic dispatch (14 days) | 24-hour rolling-horizon LP | €4,614.37 net objective; 88.1% of the perfect-foresight bound |
| Synthetic forecasting (14-day chronological holdout) | Histogram gradient boosting vs seasonal persistence | MAE 4.51 vs 6.68 EUR/MWh; net objective €4,808.75 vs €4,425.45 |
| Synthetic risk experiment | Mean–CVaR open-loop scenario optimisation | Lower-tail CVaR €36.92 vs €24.52 at maximum vs zero risk aversion |
| Historical German–Luxembourg price benchmark (168 hours) | Exclusive-mode mixed-integer dispatch, independently verified against LP relaxation | €1,016.42 net objective; 0 MW simultaneous charge/discharge; terminal energy 5 MWh |

The experiments are separate, not a single integrated market backtest. The historical benchmark assumes perfect foresight. All objectives are simulated, not realised trading returns.

![Synthetic dispatch benchmark](results/benchmark.png)

### Historical market data

The data ingestion module (market_validation.py) identifies the source as Open Power System Data, Time Series package (2020-10-06), variable DE_LU_price_day_ahead, UTC timestamps from 1–7 January 2020 inclusive. See [dataset record](https://doi.org/10.25832/time_series/2020-10-06).

Historical source prices and price-dependent exports, figures, dashboards and the compiled historical report are intentionally excluded from this public distribution pending confirmation of redistribution rights. The historical result above is a previously reported benchmark; the original prices have not been independently re-downloaded. Users may retrieve the data directly from the provider subject to its terms.

### Mathematical model

Each hour, the storage state evolves as

```
E[k+1] = E[k] + 0.95 * charge[k] - discharge[k] / 0.95
```

Battery capacity is 10 MWh and power limit is 3 MW. Both initial and terminal energy equal 5 MWh for the complete benchmarks. The objective maximises sale revenue minus purchase costs and a EUR 3/MWh throughput penalty. The historical mixed-integer benchmark explicitly prohibits simultaneous charge and discharge. The synthetic rolling-horizon controller and stochastic open-loop experiments use the positive-price LP formulation.

### Reproduce locally (Python)

From the repository root:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python energyopt.py
python forecasting.py
python risk.py
python market_validation.py
python dashboard.py
```

Open `dashboard.html` for the synthetic experiments. To reproduce the historical benchmark locally, subject to the provider’s terms, run:

```bash
python market_validation.py --live
python -c "import shutil; shutil.copyfile('results/market_oracle.csv', 'market_oracle.csv')"
python market_analysis.py
python build_dashboard.py
```

The generated historical files are excluded from Git. Do not redistribute them without confirming applicable permissions.

### Repository guide

- energyopt.py — deterministic battery dynamics, LP and rolling-horizon control
- forecasting.py — chronological synthetic forecasting and MPC benchmark
- risk.py — synthetic scenario generation and CVaR optimisation
- market_validation.py — historical data ingestion and physically exclusive offline optimisation
- market_analysis.py — independent numerical validation and scientific figure
- dashboard.py / build_dashboard.py — synthetic and historical interactive dashboards
- tests/ — initial automated physical-constraint tests
- results/ — computed synthetic outputs and optional market-ingestion outputs
- report/ — original synthetic technical report and LaTeX source
- market_report.tex / build_report.py — historical benchmark report sources; compiled historical report excluded

### Verification and limitations

All five automated tests pass, covering battery dispatch, invalid price handling, negative-price exclusivity, positive-price optimisation agreement and risk-aware scheduling. The historical schedule satisfies energy conservation and physical constraints; its objective agrees with the independent linear relaxation to floating-point tolerance. This is a research prototype, not a production energy-trading system. Real-price causal MPC, negative-price rolling-horizon control, longer chronological ML evaluation, scenario recourse, battery degradation calibration and market-specific transaction costs remain future extensions.

### Development transparency

AI-assisted tools were used during code development and documentation.

### Method references

- Rawlings, Mayne & Diehl, *Model Predictive Control: Theory, Computation, and Design*.
- Rockafellar & Uryasev, *Optimization of Conditional Value-at-Risk*, Journal of Risk (2000).
- Open Power System Data, [Time series (2020-10-06)](https://doi.org/10.25832/time_series/2020-10-06).
