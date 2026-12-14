# Venture Market Screening

A reproducible research pipeline for deal sourcing teams. It uses disclosed funding rounds to identify which funding type fits a target round size, which markets have attracted the most capital, and where eligible deal activity is concentrated by sector.

## Historical findings

In a historical Crunchbase snapshot with records through 2015, **venture** was the only funding type with a mean round size inside the **$5M to $15M** mandate. Its mean was **$11.75M**, compared with a **$5.00M** median. The United States, United Kingdom, and India led the market shortlist under the default coverage policy.

| Shortlisted market | Eligible rounds | Capital raised in eligible rounds | Most active sector |
| --- | ---: | ---: | --- |
| United States | 12,063 | $107.76B | Others (2,950 rounds) |
| United Kingdom | 621 | $5.38B | Others (147 rounds) |
| India | 328 | $2.95B | Others (110 rounds) |

The broad **Others** category led by round count in all three markets. **Social, Finance, Analytics, Advertising** ranked second in each market and offers a more specific starting point for sector research. The dashboard below uses aggregate results from the historical run.

![Historical funding comparison, global market rankings, and the three most active sectors by shortlisted market](docs/historical-screen.png)

## Architecture

```mermaid
flowchart LR
    Rounds[Funding rounds] --> Ingest[Normalize and validate inputs]
    Companies[Company profiles] --> Ingest
    Taxonomy[Sector mapping] --> Ingest
    Ingest --> Join[Join company profiles to rounds]
    Join --> Screen[Select funding type and shortlist markets]
    Mandate[Round size and market mandate] --> Screen
    Screen --> Rank[Filter rounds and rank sectors and companies]
    Ingest -->|Normalized taxonomy| Rank
    Rank --> Reports[CSV tables, audit JSON, dashboard]
    Rank --> Notebook[Jupyter analysis]
```

## Screening process

1. **Validate and join.** Normalize company and round IDs, validate key uniqueness, and left-join the company profiles onto funding rounds. Records without a usable amount stay in the audit and are excluded from dollar-based summaries.
2. **Compare funding types.** Calculate round count, mean, median, and total disclosed capital for angel, seed, venture, and private equity. Select the type whose mean falls in the inclusive target band. When several qualify, use the one with the most disclosed rounds, then use alphabetical order to break ties. Each funding type’s capital share uses disclosed amounts across all funding types as the denominator.
3. **Shortlist markets.** Rank countries by capital raised for the selected funding type across all round sizes. Apply the market allowlist within the top nine by default and retain up to three countries. The allowlist is an editable operating constraint for the research team.
4. **Rank sectors and identify company leads.** Use the first company category and the supplied taxonomy to classify each round. Within shortlisted markets, retain mapped rounds in the inclusive target band. Rank sectors by round count, then capital raised and sector name. Report the top-funded company in each market’s two leading sectors using only qualifying rounds.
5. **Audit and publish results.** Export the rankings, run settings, and coverage counts. In the historical run, 7 of 114,949 rounds lacked a company match, 19,990 lacked a valid amount, and 96 of the 13,108 shortlisted rounds inside the target band lacked a sector classification. Coverage counts can overlap.

## Run the analysis

Run these commands from the repository root with Python 3.10 or newer. The bundled dataset is synthetic, so it can be run without access to historical data.

```bash
python -m pip install -e .
python -m venture_screening --data-dir data/demo --output-dir output/demo
```

The demo selects venture and produces 10 eligible rounds. To change the market mandate and use your own source tables, pass a directory containing the three input files.

```bash
python -m venture_screening --data-dir path/to/source --output-dir output/research --markets USA,GBR,IND,CAN
```

Use `python -m venture_screening --help` to see the round bounds and market ranking options. For interactive exploration, install `python -m pip install -e ".[notebook]"` and open [the analysis notebook](notebooks/market_screen.ipynb) in JupyterLab or an IDE. Run the regression checks with `python -m unittest discover -s tests`.

### Input contract

| Input | Format | Required columns |
| --- | --- | --- |
| `rounds2.csv` | CSV | `company_permalink`, `funding_round_permalink`, `funding_round_type`, `raised_amount_usd` |
| `companies.txt` | Tab-separated | `permalink`, `name`, `country_code`, `category_list` |
| `mapping.csv` | CSV | `category_list` and one binary column per sector. Each named category needs exactly one active sector. |

Inputs use Latin-1 for compatibility with the historical extracts. Countries use three-letter codes, source IDs are case-insensitive, and multiple company categories are separated by `|`. The taxonomy importer repairs the snapshot’s `0`-for-`na` encoding error in labels such as `A0lytics`.

### Report files

| Output | Contents |
| --- | --- |
| `funding_types.csv` | Funding-type statistics, target-band fit, and the selected type |
| `markets.csv` | Global market ranks, disclosed capital, and shortlist flags |
| `market_summary.csv` | Eligible round counts and capital by shortlisted market |
| `sectors.csv` | Ranked sectors and eligible activity by market |
| `company_leaders.csv` | Highest-funded company in each of the two leading sectors per market |
| `audit.json` | Run settings, missing-data counts, and eligible round total |
| `dashboard.png` | Funding, market, and sector charts for the run |

## Project layout

```text
data/demo/             Synthetic funding rounds, company profiles, and sector mapping
docs/                  Historical dashboard preview
notebooks/             Research walkthrough using the shared pipeline
src/venture_screening/ Data preparation, screening, CLI, and reporting
tests/                Screening and data validation checks
pyproject.toml         Package metadata and dependencies
```

## Data and interpretation

The historical snapshot is attributed to Crunchbase. This repository contains the synthetic demo and aggregate historical results. To replicate the historical run, supply source files you have permission to use.

Reported amounts describe entire funding rounds across investors. The screen measures observed fundraising activity and depends on disclosure and sector coverage. Broad categories and outlier rounds can affect rankings. Use the results to prioritize market research and validate market conditions, company fit, and the investor’s likely allocation independently.
