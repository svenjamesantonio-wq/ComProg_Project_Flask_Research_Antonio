import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "water_quality.csv"
TABLES_DIR = BASE_DIR / "outputs" / "tables"


class PipelineValidationError(Exception):
    """Raised when input files, required columns, or filtered subsets are invalid."""


def load_dataset(csv_path: Path = DATA_PATH) -> tuple[pd.DataFrame, dict]:
    if not csv_path.exists():
        raise PipelineValidationError(f"Dataset file not found at: {csv_path}")

    df = pd.read_csv(csv_path)
    df.columns = [str(c).strip() for c in df.columns]

    required_cols = ["station", "Date", "Time", "DO", "TEMP"]
    missing_cols = [c for c in required_cols if c not in df.columns]
    if missing_cols:
        raise PipelineValidationError(f"Missing required columns: {', '.join(missing_cols)}")

    audit = {
        "raw_rows": int(len(df)),
        "raw_columns": int(len(df.columns)),
        "missing_before_cleaning": {c: int(df[c].isna().sum()) for c in required_cols if c in df.columns},
    }
    return df, audit


def standardize_and_filter(df: pd.DataFrame, station_name: str = "Station3") -> tuple[pd.DataFrame, dict]:
    work = df.copy()
    work["station"] = work["station"].astype(str).str.strip()

    pre_filter_count = int(len(work))
    filtered = work[work["station"] == station_name].copy()
    if filtered.empty:
        available = sorted(work["station"].dropna().unique().tolist())
        raise PipelineValidationError(
            f"Filtered subset for station '{station_name}' is empty. Available stations: {available}"
        )

    raw_ts = filtered["Date"].astype(str).str.strip() + " " + filtered["Time"].astype(str).str.strip()
    filtered["timestamp"] = pd.to_datetime(raw_ts, errors="coerce")
    bad_timestamps = int(filtered["timestamp"].isna().sum())

    numeric_cols = [
        "NITRATE(PPM)",
        "PH",
        "AMMONIA(mg/l)",
        "TEMP",
        "DO",
        "TURBIDITY",
        "MANGANESE(mg/l)",
        "label",
    ]
    conversion_failures = {}
    for col in numeric_cols:
        if col in filtered.columns:
            before_na = int(filtered[col].isna().sum())
            converted = pd.to_numeric(filtered[col], errors="coerce")
            after_na = int(converted.isna().sum())
            conversion_failures[col] = int(max(0, after_na - before_na))
            filtered[col] = converted

    stage_info = {
        "station_filter": station_name,
        "rows_before_station_filter": pre_filter_count,
        "rows_after_station_filter": int(len(filtered)),
        "invalid_timestamps": bad_timestamps,
        "numeric_conversion_failures": conversion_failures,
    }
    return filtered, stage_info


def clean_and_flag_outliers(filtered_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    cleaned = filtered_df.dropna(subset=["timestamp", "DO", "TEMP"]).copy()
    before_dedup = int(len(cleaned))
    cleaned = cleaned.sort_values("timestamp").drop_duplicates().reset_index(drop=True)
    duplicates_removed = int(before_dedup - len(cleaned))

    if len(cleaned) < 2:
        raise PipelineValidationError("Insufficient valid observations after cleaning (fewer than 2 rows).")

    # IQR outlier flagging on DO and TEMP (retained in dataset with explicit flag columns)
    do_arr = cleaned["DO"].to_numpy(dtype=float)
    q1_do, q3_do = np.percentile(do_arr, [25, 75])
    iqr_do = float(q3_do - q1_do)
    low_fence_do = float(q1_do - 1.5 * iqr_do)
    high_fence_do = float(q3_do + 1.5 * iqr_do)
    do_outlier_mask = (do_arr < low_fence_do) | (do_arr > high_fence_do)

    temp_arr = cleaned["TEMP"].to_numpy(dtype=float)
    q1_t, q3_t = np.percentile(temp_arr, [25, 75])
    iqr_t = float(q3_t - q1_t)
    low_fence_t = float(q1_t - 1.5 * iqr_t)
    high_fence_t = float(q3_t + 1.5 * iqr_t)
    temp_outlier_mask = (temp_arr < low_fence_t) | (temp_arr > high_fence_t)

    cleaned["do_outlier_iqr"] = do_outlier_mask
    cleaned["temp_outlier_iqr"] = temp_outlier_mask
    cleaned["low_do_flag"] = np.where(cleaned["DO"] < 5.0, "Low DO (<5.0 mg/L)", "Normal DO (>=5.0 mg/L)")

    cleaning_summary = {
        "final_cleaned_rows": int(len(cleaned)),
        "duplicates_removed": duplicates_removed,
        "missing_after_cleaning": {
            "DO": int(cleaned["DO"].isna().sum()),
            "TEMP": int(cleaned["TEMP"].isna().sum()),
            "timestamp": int(cleaned["timestamp"].isna().sum()),
        },
        "do_iqr_bounds": {"q1": float(q1_do), "q3": float(q3_do), "iqr": iqr_do, "lower": low_fence_do, "upper": high_fence_do},
        "do_outliers_flagged": int(np.sum(do_outlier_mask)),
        "temp_iqr_bounds": {"q1": float(q1_t), "q3": float(q3_t), "iqr": iqr_t, "lower": low_fence_t, "upper": high_fence_t},
        "temp_outliers_flagged": int(np.sum(temp_outlier_mask)),
    }
    return cleaned, cleaning_summary


def analyze_statistics(cleaned_df: pd.DataFrame, metadata: dict) -> dict:
    do_vals = cleaned_df["DO"].dropna().to_numpy(dtype=float)
    temp_vals = cleaned_df["TEMP"].dropna().to_numpy(dtype=float)

    def var_stats(arr: np.ndarray, unit: str) -> dict:
        n = int(len(arr))
        q25, q75 = np.percentile(arr, [25, 75])
        return {
            "n": n,
            "unit": unit,
            "mean": float(np.mean(arr)),
            "median": float(np.median(arr)),
            "sample_std_ddof1": float(np.std(arr, ddof=1)) if n > 1 else 0.0,
            "sample_var_ddof1": float(np.var(arr, ddof=1)) if n > 1 else 0.0,
            "iqr": float(q75 - q25),
            "min": float(np.min(arr)),
            "max": float(np.max(arr)),
            "skewness_fisher": float(stats.skew(arr, bias=False)) if n > 2 else 0.0,
        }

    group_col = "label" if "label" in cleaned_df.columns and cleaned_df["label"].nunique(dropna=True) == 2 else "low_do_flag"
    groups = cleaned_df.dropna(subset=[group_col, "DO", "TEMP"])

    summary_rows = []
    group_arrays = []
    for g_val, g_df in groups.groupby(group_col):
        g_do = g_df["DO"].dropna().to_numpy(dtype=float)
        g_temp = g_df["TEMP"].dropna().to_numpy(dtype=float)
        group_arrays.append(g_do)
        q25, q75 = np.percentile(g_do, [25, 75])
        summary_rows.append(
            {
                "group_column": group_col,
                "group": str(g_val),
                "n": int(len(g_do)),
                "do_mean": float(np.mean(g_do)),
                "do_std": float(np.std(g_do, ddof=1)) if len(g_do) > 1 else 0.0,
                "do_var": float(np.var(g_do, ddof=1)) if len(g_do) > 1 else 0.0,
                "do_median": float(np.median(g_do)),
                "do_iqr": float(q75 - q25),
                "do_min": float(np.min(g_do)),
                "do_max": float(np.max(g_do)),
                "temp_mean": float(np.mean(g_temp)),
                "temp_std": float(np.std(g_temp, ddof=1)) if len(g_temp) > 1 else 0.0,
            }
        )

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(summary_rows).to_csv(TABLES_DIR / "aqu01_group_summary.csv", index=False)

    if len(do_vals) > 1 and np.std(do_vals, ddof=1) > 0 and np.std(temp_vals, ddof=1) > 0:
        corr_r, corr_p = stats.pearsonr(temp_vals, do_vals)
        r_val, p_val = float(corr_r), float(corr_p)
    else:
        r_val, p_val = None, None

    test_stat = None
    test_p = None
    test_name = "Insufficient groups"
    if len(group_arrays) == 2 and all(len(g) > 1 for g in group_arrays):
        test_name = "Welch's t-test (DO across groups)"
        t_res = stats.ttest_ind(group_arrays[0], group_arrays[1], equal_var=False)
        test_stat = float(t_res.statistic)
        test_p = float(t_res.pvalue)

    report = {
        "topic_id": "AQU-01",
        "project_title": "Anoxic Event Prediction in Aquaculture Water Quality Monitoring",
        "station_selected": str(cleaned_df["station"].iloc[0]),
        "total_filtered_rows": int(len(cleaned_df)),
        "date_start": str(cleaned_df["timestamp"].min()),
        "date_end": str(cleaned_df["timestamp"].max()),
        "group_column": group_col,
        "ddof_convention": "Sample variance and sample standard deviation use ddof=1; Fisher skewness uses bias=False.",
        "descriptive_do": var_stats(do_vals, "mg/L"),
        "descriptive_temp": var_stats(temp_vals, "deg C"),
        "temp_do_pearson_r": r_val,
        "temp_do_p_value": p_val,
        "comparison_test": test_name,
        "comparison_stat": test_stat,
        "comparison_p_value": test_p,
        "pipeline_audit": metadata,
    }
    with open(TABLES_DIR / "aqu01_summary.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report


def export_outputs(cleaned_df: pd.DataFrame) -> Path:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    out_csv = TABLES_DIR / "aqu01_filtered_data.csv"
    cleaned_df.to_csv(out_csv, index=False)
    return out_csv


def run_pipeline(csv_path: Path = DATA_PATH, station_name: str = "Station3") -> dict:
    raw_df, load_audit = load_dataset(csv_path)
    filtered_df, filter_audit = standardize_and_filter(raw_df, station_name=station_name)
    cleaned_df, clean_audit = clean_and_flag_outliers(filtered_df)
    export_outputs(cleaned_df)
    combined_audit = {**load_audit, **filter_audit, **clean_audit}
    return analyze_statistics(cleaned_df, combined_audit)


if __name__ == "__main__":
    result = run_pipeline()
    print(json.dumps(result, indent=2))
