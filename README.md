# Spark Funds Investment Analysis

The [investment analysis notebook](notebooks/investment_analysis.ipynb) explores where venture funding was most active and which markets and sectors had the most rounds in the $5 million to $15 million range. It loads the data, runs the analysis, and exports the charts and Excel reports.

## Data

| File | What it contains |
| --- | --- |
| `data/companies.txt` | Company names, country codes, categories, and company IDs |
| `data/rounds2.csv` | Funding round IDs, funding types, and amounts raised in USD |
| `data/mapping.csv` | The lookup table for grouping company categories into sectors |
| `data/english_speaking_countries.csv` | The country codes used to shortlist eligible markets |

## Project Architecture

```mermaid
flowchart TD
    subgraph Sources["Data Sources"]
        A[companies.txt]
        B[rounds2.csv]
        C[mapping.csv]
        D[english_speaking_countries.csv]
    end

    subgraph Processing["Data Processing - Python and pandas"]
        E["Data Cleaning and Validation"]
        F["Many-to-One Merge<br/>master_df"]
        G["Funding Type Analysis<br/>Mean and Median"]
        H["Venture Funding Selection"]
        I["Country Analysis<br/>Top 9 Countries"]
        J["Load and Validate Country Codes"]
        K["Top 3 Eligible Countries"]
        L["Primary Sector Extraction"]
        M["Mapping Data Cleaning<br/>Wide-to-Long Transformation"]
        N["Sector Mapping<br/>sector_df"]
        O["Investment Filtering<br/>USD 5M to 15M"]
    end

    subgraph Analytics["Investment Analytics"]
        P["D_USA"]
        Q["D_GBR"]
        R["D_IND"]
        S["Country and Sector Aggregations"]
        T["Top Sectors and Highest-Funded Companies"]
    end

    subgraph Outputs["Reporting and Visualization"]
        U["Matplotlib and Seaborn<br/>Four PNG Charts"]
        V["Two Excel Reports"]
        W["Business Insights and Conclusions"]
    end

    A --> E
    B --> E
    E --> F --> G --> H --> I
    D --> J --> K
    I --> K --> L --> N
    C --> M --> N
    N --> O
    O --> P & Q & R
    P & Q & R --> S
    S --> T
    G & I & K & T --> U
    G & I & S & T --> V
    T --> W

    classDef source fill:#E2E8F0,stroke:#64748B,color:#0F172A
    classDef process fill:#DBEAFE,stroke:#2563EB,color:#172554
    classDef reference fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef analytics fill:#CCFBF1,stroke:#0D9488,color:#134E4A
    classDef output fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class A,B,C source
    class D,J reference
    class E,F,G,H,I,K,L,M,N,O process
    class P,Q,R,S,T analytics
    class U,V,W output
```

## Notebook flow

1. **Load and check the data.** Inspect missing values and duplicates. Clean the company IDs and join the profiles to the funding rounds. Check that the join preserves the round count and total amount raised.
2. **Compare funding types.** Compare the average and median amounts for angel, seed, venture, and private equity. Use the target range of $5 million to $15 million to select a funding type.
3. **Rank countries.** Rank the nine countries with the most venture funding by total dollars raised, then select the top three that meet the notebook’s country criteria.
4. **Rank sectors and companies.** Map each company’s first category to a sector. Keep rounds in the target range, rank sectors by round count, and identify the company that raised the most in each leading sector.
5. **Review the charts.** Compare funding types, see where venture capital was concentrated, and explore the round counts and dollar amounts by market and sector.

## Output files

| File | What it shows |
| --- | --- |
| `outputs/visualizations/funding_type_analysis.png` | Share of disclosed capital and average round size by funding type |
| `outputs/visualizations/country_analysis.png` | Top nine countries by venture funding, with the shortlist highlighted |
| `outputs/visualizations/sector_analysis.png` | Round counts for the three leading sectors in each shortlisted market |
| `outputs/visualizations/investment_dashboard.png` | Eligible round counts, capital share, round sizes, and sector activity |
| `outputs/reports/Investments_Completed.xlsx` | Investment summary with market totals, leading sectors, and company leaders |
| `outputs/reports/investment_analysis_results.xlsx` | Funding, country, and sector results with data quality checks |

## What the data shows

Venture was the only funding type with an average round in the target range, at **$11.75 million**. The analysis found **13,012 eligible rounds** across the United States, United Kingdom, and India. **Others** was the most active sector in all three markets, followed by **Social, Finance, Analytics, and Advertising**. These results describe historical fundraising. Coverage varies by round amount, country, and sector.

## Run the notebook

```bash
python -m pip install -r requirements.txt
python -m jupyterlab notebooks/investment_analysis.ipynb
```

Run all cells to regenerate the PNG charts and Excel reports.
