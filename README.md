# Venture Investment Analysis

`investment_analysis.ipynb` explores where venture funding was most active and which markets and sectors had the most rounds in the $5 million to $15 million range. The notebook contains the full analysis, from loading the data to creating the charts.

## Data

| File | What it contains |
| --- | --- |
| `data/companies.txt` | Company names, country codes, categories, and company IDs |
| `data/rounds2.csv` | Funding round IDs, funding types, and amounts raised in USD |
| `data/mapping.csv` | The lookup table for grouping company categories into sectors |

## Notebook flow

```mermaid
flowchart TD
    A[Load company profiles and funding rounds] --> B[Clean company IDs and join the tables]
    B --> C[Compare funding types]
    C --> D[Rank countries and select eligible markets]
    D --> E[Map company categories to sectors]
    E --> F[Filter rounds by size and rank sectors and companies]
    F --> G[Build charts and summarize the results]
```

1. **Load and check the data.** Inspect missing values and duplicates. Clean the company IDs and join the profiles to the funding rounds. Check that the join preserves the round count and total amount raised.
2. **Compare funding types.** Compare the average and median amounts for angel, seed, venture, and private equity. Use the target range of $5 million to $15 million to select a funding type.
3. **Rank countries.** Rank the nine countries with the most venture funding by total dollars raised, then select the top three that meet the notebook’s country criteria.
4. **Rank sectors and companies.** Map each company’s first category to a sector. Keep rounds in the target range, rank sectors by round count, and identify the company that raised the most in each leading sector.
5. **Review the charts.** Compare funding types, see where venture capital was concentrated, and explore the round counts and dollar amounts by market and sector.

## What the data shows

Venture was the only funding type with an average round in the target range, at **$11.75 million**. The analysis found **13,012 eligible rounds** across the United States, United Kingdom, and India. **Others** was the most active sector in all three markets, followed by **Social, Finance, Analytics, and Advertising**. These results describe historical fundraising. Coverage varies by round amount, country, and sector.

## Run the notebook

```bash
python -m pip install pandas matplotlib seaborn jupyterlab
python -m jupyterlab investment_analysis.ipynb
```

Run all cells in order from the repository root.
