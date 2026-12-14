"""Turn company, round, and sector data into a ranked market screen."""

from dataclasses import dataclass
from math import isfinite
from pathlib import Path
import re

import pandas as pd


FUNDING_TYPES = ("angel", "seed", "venture", "private_equity")
DEFAULT_MARKETS = ("AUS", "CAN", "GBR", "IND", "IRL", "NZL", "SGP", "USA", "ZAF")
ROUND_COLUMNS = (
    "company_permalink", "funding_round_permalink", "funding_round_type", "raised_amount_usd",
)
COMPANY_COLUMNS = ("permalink", "name", "country_code", "category_list")


@dataclass(frozen=True)
class ScreenConfig:
    min_round_usd: float = 5_000_000
    max_round_usd: float = 15_000_000
    markets: tuple[str, ...] = DEFAULT_MARKETS
    market_pool_size: int = 9
    market_limit: int = 3

    def __post_init__(self) -> None:
        if not (
            isfinite(self.min_round_usd)
            and isfinite(self.max_round_usd)
            and 0 <= self.min_round_usd <= self.max_round_usd
        ):
            raise ValueError("Round bounds must be finite, non-negative, and in ascending order.")
        if not 0 < self.market_limit <= self.market_pool_size:
            raise ValueError("Market limit must be between 1 and the market pool size.")
        if not self.markets or any(re.fullmatch(r"[A-Z]{3}", code) is None for code in self.markets):
            raise ValueError("Supply at least one market as an uppercase three-letter country code.")


@dataclass
class ScreenResult:
    funding_types: pd.DataFrame
    markets: pd.DataFrame
    market_summary: pd.DataFrame
    sectors: pd.DataFrame
    company_leaders: pd.DataFrame
    quality: dict[str, int]
    selected_funding_type: str
    config: ScreenConfig


def read_table(path: Path, required: tuple[str, ...], **options: str) -> pd.DataFrame:
    data = pd.read_csv(path, dtype="string", encoding="latin-1", **options)
    missing = set(required).difference(data.columns)
    if missing:
        raise ValueError(f"{path.name} is missing columns: {', '.join(sorted(missing))}.")
    return data


def normalized_key(values: pd.Series) -> pd.Series:
    return values.str.strip().str.lower().replace("", pd.NA)


def require_unique_key(values: pd.Series, source: str) -> None:
    if values.isna().any() or values.duplicated().any():
        raise ValueError(f"{source} contains missing or duplicate identifiers after normalization.")


def load_rounds(data_dir: Path) -> pd.DataFrame:
    rounds = read_table(data_dir / "rounds2.csv", ROUND_COLUMNS).loc[:, list(ROUND_COLUMNS)]
    companies = read_table(data_dir / "companies.txt", COMPANY_COLUMNS, sep="\t").loc[:, list(COMPANY_COLUMNS)]
    companies = companies.rename(columns={"permalink": "company_permalink", "name": "company_name"})
    companies["company_permalink"] = normalized_key(companies["company_permalink"])
    require_unique_key(companies["company_permalink"], "companies.txt company key")
    countries = companies["country_code"].str.strip().str.upper()
    companies["country_code"] = countries.where(countries.str.fullmatch(r"[A-Z]{3}", na=False))
    companies["primary_category"] = normalized_key(companies.pop("category_list").str.partition("|")[0])

    rounds["company_permalink"] = normalized_key(rounds["company_permalink"])
    rounds["funding_round_permalink"] = normalized_key(rounds["funding_round_permalink"])
    require_unique_key(rounds["funding_round_permalink"], "rounds2.csv round key")
    rounds["funding_round_type"] = normalized_key(rounds["funding_round_type"])
    amounts = pd.to_numeric(rounds["raised_amount_usd"], errors="coerce").astype("float64")
    rounds["raised_amount_usd"] = amounts.where(amounts.ge(0) & amounts.lt(float("inf")))

    return rounds.merge(companies, on="company_permalink", how="left", validate="many_to_one", indicator=True)


def load_sector_mapping(data_dir: Path) -> pd.DataFrame:
    mapping = read_table(data_dir / "mapping.csv", ("category_list",))
    categories = normalized_key(mapping.pop("category_list"))
    # The source taxonomy encodes "na" as "0" in some labels, such as "A0lytics".
    categories = categories.str.replace(r"0(?=[a-z])", "na", regex=True)
    categories = categories.dropna()
    flags = mapping.loc[categories.index].drop(columns="Blanks", errors="ignore")
    if flags.empty or not flags.isin(["0", "1"]).all().all():
        raise ValueError("mapping.csv must contain binary sector flags for each named category.")
    memberships = flags.eq("1")
    if not memberships.sum(axis=1).eq(1).all():
        raise ValueError("mapping.csv must assign exactly one sector to each named category.")
    require_unique_key(categories, "mapping.csv category key")
    return pd.DataFrame({"primary_category": categories, "sector": memberships.idxmax(axis=1)})


def summarize_amounts(rows: pd.DataFrame, group_by: str | list[str]) -> pd.DataFrame:
    return rows.groupby(group_by, as_index=False)["raised_amount_usd"].agg(
        round_count="count", total_raised_usd="sum",
    )


def run_screen(data_dir: Path, config: ScreenConfig = ScreenConfig()) -> ScreenResult:
    rounds = load_rounds(data_dir)
    taxonomy = load_sector_mapping(data_dir)
    disclosed = rounds.dropna(subset=["raised_amount_usd"])
    comparable = disclosed[disclosed["funding_round_type"].isin(FUNDING_TYPES)]
    funding = comparable.groupby("funding_round_type", as_index=False)["raised_amount_usd"].agg(
        round_count="count", total_raised_usd="sum", mean_raised_usd="mean", median_raised_usd="median",
    )
    disclosed_total = disclosed["raised_amount_usd"].sum()
    funding["share_of_disclosed_capital"] = (
        funding["total_raised_usd"] / disclosed_total if disclosed_total else 0.0
    )
    funding["mean_in_target_range"] = funding["mean_raised_usd"].between(
        config.min_round_usd, config.max_round_usd, inclusive="both",
    )
    funding = funding.sort_values(["round_count", "funding_round_type"], ascending=[False, True])
    candidates = funding.loc[funding["mean_in_target_range"], "funding_round_type"]
    if candidates.empty:
        raise ValueError("No funding type has an average round size inside the configured range.")
    selected_type = str(candidates.iloc[0])
    funding["selected"] = funding["funding_round_type"].eq(selected_type)

    selected_rounds = comparable[comparable["funding_round_type"].eq(selected_type)]
    markets = summarize_amounts(selected_rounds, "country_code").sort_values(
        ["total_raised_usd", "country_code"], ascending=[False, True],
    ).reset_index(drop=True)
    markets.insert(0, "global_rank", markets.index + 1)
    markets["in_market_pool"] = markets["global_rank"].le(config.market_pool_size)
    markets["within_mandate"] = markets["country_code"].isin(config.markets)
    shortlist = markets.loc[markets["in_market_pool"] & markets["within_mandate"], "country_code"].head(
        config.market_limit,
    )
    markets["shortlisted"] = markets["country_code"].isin(shortlist)

    in_range = selected_rounds.loc[
        selected_rounds["country_code"].isin(shortlist)
        & selected_rounds["raised_amount_usd"].between(config.min_round_usd, config.max_round_usd)
    ].merge(taxonomy, on="primary_category", how="left", validate="many_to_one")
    eligible = in_range.dropna(subset=["sector"])
    market_summary = summarize_amounts(eligible, "country_code").set_index("country_code").reindex(
        shortlist.tolist(), fill_value=0,
    ).reset_index()

    sectors = summarize_amounts(eligible, ["country_code", "sector"]).sort_values(
        ["country_code", "round_count", "total_raised_usd", "sector"],
        ascending=[True, False, False, True],
    )
    sectors.insert(1, "sector_rank", sectors.groupby("country_code").cumcount() + 1)
    top_sectors = sectors.loc[sectors["sector_rank"].le(2), ["country_code", "sector"]]
    company_rounds = eligible.merge(top_sectors, on=["country_code", "sector"], validate="many_to_one")
    leaders = summarize_amounts(
        company_rounds, ["country_code", "sector", "company_permalink"],
    ).sort_values(
        ["country_code", "sector", "total_raised_usd", "company_permalink"],
        ascending=[True, True, False, True],
    ).drop_duplicates(["country_code", "sector"])
    company_names = eligible[["company_permalink", "company_name"]].drop_duplicates()
    leaders = leaders.merge(company_names, on="company_permalink", validate="many_to_one")

    quality = {
        "source_rounds": len(rounds),
        "rounds_without_valid_amount": len(rounds) - len(disclosed),
        "rounds_without_company_match": int(rounds["_merge"].eq("left_only").sum()),
        "selected_type_rounds_without_country": int(selected_rounds["country_code"].isna().sum()),
        "shortlisted_in_range_rounds": len(in_range),
        "shortlisted_in_range_rounds_without_sector": len(in_range) - len(eligible),
        "eligible_rounds": len(eligible),
    }
    return ScreenResult(funding, markets, market_summary, sectors, leaders, quality, selected_type, config)
