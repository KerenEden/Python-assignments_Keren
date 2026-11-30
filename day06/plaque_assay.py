import csv
import os
import statistics


def analyze_plaque_assay(csv_source, control_sample: str = "siNT") -> dict:
    """Calculates normalized infection yields, SD, and phenotype status from a CSV file path or stream."""
    if isinstance(csv_source, str):
        with open(csv_source, mode="r", encoding="utf-8-sig") as f:
            return _parse_and_calculate(f, control_sample)
    else:
        return _parse_and_calculate(csv_source, control_sample)


def _classify_yield(sample: str, control_sample: str, yield_pct: int) -> str:
    """Classifies the biological effect relative to the control sample."""
    if sample == control_sample:
        return "Control"
    if yield_pct < 50:
        return "Strong Inhibition"
    if yield_pct <= 80:
        return "Moderate Inhibition"
    return "No Reduction"


def _parse_and_calculate(file_object, control_sample: str) -> dict:
    """Internal helper that performs data parsing, math calculations, and phenotype classification."""
    reader = csv.DictReader(file_object)
    samples_data = {}

    for row in reader:
        sample = row["sample_id"].strip()
        replicates = [
            float(row["rep1"]),
            float(row["rep2"]),
            float(row["rep3"]),
        ]
        cell_count = float(row["cell_count"])

        raw_mean = statistics.mean(replicates)
        raw_sd = statistics.stdev(replicates) if len(replicates) > 1 else 0.0
        samples_data[sample] = {
            "dilution": row["dilution"].strip(),
            "raw_mean": raw_mean,
            "raw_sd": raw_sd,
            "cell_count": cell_count,
        }

    if control_sample not in samples_data:
        raise ValueError(
            f"Control sample '{control_sample}' not found in the dataset."
        )

    control_cells = samples_data[control_sample]["cell_count"]
    control_mean = samples_data[control_sample]["raw_mean"]

    results = {}
    for sample, data in samples_data.items():
        cell_ratio = (
            control_cells / data["cell_count"]
            if data["cell_count"] > 0
            else 0.0
        )
        corrected_mean = data["raw_mean"] * cell_ratio
        sample_ratio_pct = (
            (corrected_mean / control_mean) * 100 if control_mean > 0 else 0.0
        )
        rounded_pct = round(sample_ratio_pct)

        results[sample] = {
            "dilution": data["dilution"],
            "raw_mean": round(data["raw_mean"], 1),
            "raw_sd": round(data["raw_sd"], 1),
            "cell_count": data["cell_count"],
            "cell_ratio": round(cell_ratio, 2),
            "corrected_mean": round(corrected_mean),
            "sample_ratio_pct": rounded_pct,
            "status": _classify_yield(sample, control_sample, rounded_pct),
        }

    return results


def display_results(results: dict) -> None:
    """Prints the normalized plaque assay table to the terminal."""
    print("=" * 92)
    print(
        f"{'Sample':<18} | {'Dil':<4} | {'Mean±SD':<11} | {'Cells':<8} | {'Norm':<5} | {'Corr':<5} | {'Yield':<6} | {'Status'}"
    )
    print("-" * 92)

    for sample, data in results.items():
        mean_sd = f"{data['raw_mean']:.1f}±{data['raw_sd']:.1f}"
        print(
            f"{sample:<18} | "
            f"{data['dilution']:<4} | "
            f"{mean_sd:<11} | "
            f"{data['cell_count']:<8.1e} | "
            f"{data['cell_ratio']:<5.2f} | "
            f"{data['corrected_mean']:<5} | "
            f"{data['sample_ratio_pct']:<5}% | "
            f"{data['status']}"
        )
    print("=" * 92)


if __name__ == "__main__":
    data_file = os.path.join(os.path.dirname(__file__), "data.csv")
    print(f"Reading data from: {data_file}")
    output = analyze_plaque_assay(data_file)
    display_results(output)