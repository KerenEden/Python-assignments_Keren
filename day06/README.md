# Day 06 - Plaque Assay Calculator & Web App

This project analyzes viral plaque assay experiment data. It calculates replicate plaque averages and standard deviations, normalizes them according to cell counts, classifies inhibition phenotypes, and visualizes relative infection yields compared to a control sample.

You can run this project in two ways:
1. In your web browser (interactive visual interface with bar chart and CSV export).
2. Directly in the terminal.

---

## CSV File Requirements

To run the analysis, your CSV file must include these column headers:
- `sample_id`: The name of your sample (e.g., `siNT`, `siTarget_protein`).
- `dilution`: The dilution factor (e.g., `-4`).
- `rep1`, `rep2`, `rep3`: Raw plaque counts for the 3 experimental replicates.
- `cell_count`: Number of cells counted for the condition.

> **Note:** The default control sample is `siNT`. If your control has a different name, enter it into the **Control Sample ID** box on the web page.

---

## Setup & Installation

Navigate to the `day06` folder and install the required dependencies:
```bash
cd day06
pip install -r requirements.txt
