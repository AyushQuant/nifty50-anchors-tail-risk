import json, base64, io, contextlib
from pathlib import Path

cells = []
env = {}
count = 0


def md(s):
    cells.append(dict(cell_type="markdown", source=s, metadata={}))


def run(s, figure=None):
    global count
    count += 1
    with contextlib.redirect_stdout(io.StringIO()) as buf:
        exec(s, env)
    outputs = (
        [dict(output_type="stream", name="stdout", text=buf.getvalue())]
        if buf.getvalue()
        else []
    )
    if figure:
        outputs.append(
            dict(
                output_type="display_data",
                metadata={},
                data={
                    "image/png": base64.b64encode(
                        Path("results/figures/" + figure + ".png").read_bytes()
                    ).decode()
                },
            )
        )
        s += f"\nfrom IPython.display import Image,display\ndisplay(Image(filename=str(root/'results/figures/{figure}.png'),width=900))"
    cells.append(
        dict(
            cell_type="code",
            source=s,
            execution_count=count,
            metadata={},
            outputs=outputs,
        )
    )


md(
    "# Psychological anchors and financial tail risk\nQRD 2027 · Phase 1 · Indian equity markets\n\nRun from the project root or notebooks folder after building the data. This notebook displays saved figures and recomputes descriptive checks. No forecasting models are fitted."
)
run("""from pathlib import Path
import numpy as np
import pandas as pd
root = Path.cwd().parent if Path.cwd().name=='notebooks' else Path.cwd()
def table(name):
    return pd.read_csv(root/'results/tables'/f'{name}.csv')
x = pd.read_csv(root/'data/processed/master_dataset.csv',parse_dates=['date','next_date']).set_index('date')
assert x.index.is_unique and x.index.is_monotonic_increasing
assert (x.next_date.iloc[:-1].values == x.index[1:].values).all()
np.testing.assert_allclose(x.target_pct[:-1],100*np.diff(np.log(x.nifty)),atol=1e-10)
print(table('coverage').to_string(index=False))
print(table('samples').to_string(index=False))""")
md(
    "## Calendar and missingness\nKeep all NIFTY dates until the outcomes and predictors exist. Early blanks reflect lookback requirements. See the audit for the unresolved first India VIX close and the limits of the calendar cross-check."
)
run(
    """print(x.isna().sum().to_string())
print(x.groupby(x.index.year)[['nifty','vix','target_pct']].count())""",
    "market_history",
)
md(
    "## Return distribution\nKurtosis below uses the bias-corrected excess convention. A Gaussian distribution has excess kurtosis zero."
)
run(
    """r=x.return_pct.dropna()
print(r.describe(percentiles=[.01,.05,.5,.95,.99]))
print('Skew',r.skew(),'Excess kurtosis',r.kurt())""",
    "distribution",
)
md(
    "## States at the close and losses one session later\nThe cutoffs use the pooled outcome distribution within each eligible window. They serve only as retrospective descriptive thresholds."
)
run(
    """for w in [252,200,300]:
    a=x[x[f'eligible{w}']==1]
    q=a.target_pct.quantile(.05)
    for side in ['high','low']:
        for event in ['near','break']:
            col=f'{event}_{side}{w}'
            y=a.loc[a[col]==1,'target_pct']
            print(col,len(y),round(len(y)*.05,2),int((y<=q).sum()))
print(table('states').round(3).to_string(index=False))""",
    "anchors",
)
md(
    "## Correlations\nA positive high distance means a high breakout. A negative low distance means a low breakout. Correlations do not establish incremental forecasting value."
)
run(
    """a=x[x.eligible252==1]
print(a[['return_pct','target_pct','vix','hv20','mom20','mom60','log_high252','log_low252']].corr().round(3).to_string())""",
    "correlations",
)
md(
    "## Interpretation\nOnly 37 near-low origins occur in 27 runs. Separate lower-tail estimation would depend heavily on a few observations. The near-high sample offers more information, but consecutive observations can be dependent. Review the VIX discrepancies before inference."
)
Path("notebooks/exploratory_analysis.ipynb").write_text(
    json.dumps(
        dict(
            nbformat=4,
            nbformat_minor=4,
            metadata={
                "kernelspec": dict(
                    name="python3", display_name="Python 3", language="python"
                )
            },
            cells=cells,
        ),
        indent=1,
    )
)
