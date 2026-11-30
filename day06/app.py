import csv
import io
import json
from flask import Flask, render_template_string, request, Response
from plaque_assay import analyze_plaque_assay

app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Plaque Assay Analyzer</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background-color: #f7f9fa; color: #222; }
        .container { max-width: 950px; margin: auto; background: #fff; padding: 30px; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        h1 { margin-top: 0; color: #1a365d; }
        label { display: block; font-weight: bold; margin-top: 15px; }
        input[type="text"], input[type="file"] { width: 100%; padding: 10px; margin-top: 6px; box-sizing: border-box; border: 1px solid #ccc; border-radius: 4px; }
        button { background-color: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 4px; font-size: 15px; margin-top: 20px; cursor: pointer; }
        button:hover { background-color: #0056b3; }
        .btn-export { background-color: #28a745; margin-top: 0; }
        .btn-export:hover { background-color: #218838; }
        .results-header { display: flex; justify-content: space-between; align-items: center; margin-top: 25px; }
        table { width: 100%; border-collapse: collapse; margin-top: 15px; }
        th, td { border: 1px solid #ddd; padding: 10px; text-align: left; }
        th { background-color: #edf2f7; color: #333; }
        .badge { padding: 4px 8px; border-radius: 12px; font-size: 12px; font-weight: bold; }
        .badge-control { background-color: #e2e8f0; color: #2d3748; }
        .badge-strong { background-color: #fed7d7; color: #9b2c2c; }
        .badge-moderate { background-color: #fefcbf; color: #975a16; }
        .badge-none { background-color: #c6f6d5; color: #22543d; }
        .chart-box { margin-top: 30px; padding: 20px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; }
        .bar-row { display: flex; align-items: center; margin-bottom: 10px; }
        .bar-label { width: 160px; font-weight: bold; font-size: 14px; }
        .bar-track { flex: 1; background: #e2e8f0; height: 22px; border-radius: 4px; overflow: hidden; margin-right: 12px; }
        .bar-fill { height: 100%; transition: width 0.3s; }
        .bar-val { width: 55px; font-weight: bold; font-size: 14px; text-align: right; }
        .error-box { background-color: #fed7d7; color: #9b2c2c; padding: 12px; border-radius: 4px; margin-top: 20px; }
    </style>
</head>
<body>
<div class="container">
    <h1>Plaque Assay Web Platform</h1>
    <p>Upload your experimental CSV file to calculate normalized plaque counts, infection yields, and inhibition phenotypes.</p>

    <form method="POST" enctype="multipart/form-data">
        <label for="control_name">Control Sample ID:</label>
        <input type="text" id="control_name" name="control_name" value="{{ control_name or 'siNT' }}" required>

        <label for="csv_file">Select CSV File:</label>
        <p style="margin-bottom: 15px;">
            Need a reference file?
            <a href="/download-template" style="color: #007bff; font-weight: bold; text-decoration: none;">
                📥 Download CSV Template
            </a>
        </p>
        <input type="file" id="csv_file" name="csv_file" accept=".csv" required>

        <button type="submit">Analyze Assay Data</button>
    </form>

    {% if error %}
        <div class="error-box"><strong>Error:</strong> {{ error }}</div>
    {% endif %}

    {% if results %}
        <hr style="margin-top: 30px;">
        <div class="results-header">
            <h2 style="margin: 0;">Analysis Results</h2>
            <form method="POST" action="/export-results" style="margin: 0;">
                <input type="hidden" name="results_json" value="{{ results_json }}">
                <button type="submit" class="btn-export">📤 Download Processed CSV</button>
            </form>
        </div>

        <table>
            <thead>
                <tr>
                    <th>Sample ID</th>
                    <th>Dilution</th>
                    <th>Mean ± SD</th>
                    <th>Cell Count</th>
                    <th>Norm Ratio</th>
                    <th>Corrected Mean</th>
                    <th>Yield (%)</th>
                    <th>Phenotype</th>
                </tr>
            </thead>
            <tbody>
                {% for sample, data in results.items() %}
                <tr>
                    <td><strong>{{ sample }}</strong></td>
                    <td>{{ data.dilution }}</td>
                    <td>{{ data.raw_mean }} ± {{ data.raw_sd }}</td>
                    <td>{{ "%.1e"|format(data.cell_count) }}</td>
                    <td>{{ data.cell_ratio }}</td>
                    <td>{{ data.corrected_mean }}</td>
                    <td><strong>{{ data.sample_ratio_pct }}%</strong></td>
                    <td>
                        {% if data.status == 'Control' %}
                            <span class="badge badge-control">{{ data.status }}</span>
                        {% elif data.status == 'Strong Inhibition' %}
                            <span class="badge badge-strong">{{ data.status }}</span>
                        {% elif data.status == 'Moderate Inhibition' %}
                            <span class="badge badge-moderate">{{ data.status }}</span>
                        {% else %}
                            <span class="badge badge-none">{{ data.status }}</span>
                        {% endif %}
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>

        <div class="chart-box">
            <h3 style="margin-top: 0;">Relative Infection Yield (%)</h3>
            {% for sample, data in results.items() %}
            <div class="bar-row">
                <div class="bar-label">{{ sample }}</div>
                <div class="bar-track">
                    {% set bar_width = [data.sample_ratio_pct, 100]|min %}
                    {% set bar_color = '#4a5568' if data.status == 'Control' else ('#e53e3e' if data.status == 'Strong Inhibition' else ('#d69e2e' if data.status == 'Moderate Inhibition' else '#38a169')) %}
                    <div class="bar-fill" style="width: {{ bar_width }}%; background-color: {{ bar_color }};"></div>
                </div>
                <div class="bar-val">{{ data.sample_ratio_pct }}%</div>
            </div>
            {% endfor %}
        </div>
    {% endif %}
</div>
</body>
</html>
"""


@app.route("/download-template")
def download_template():
    csv_template = (
        "sample_id,dilution,rep1,rep2,rep3,cell_count\n"
        "siNT,-4,52,48,50,200000\n"
        "siTarget_protein,-4,18,22,20,180000\n"
    )
    return Response(
        csv_template,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=plaque_assay_template.csv"},
    )


@app.route("/export-results", methods=["POST"])
def export_results():
    results_data = json.loads(request.form.get("results_json", "{}"))
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "sample_id", "dilution", "raw_mean", "raw_sd",
        "cell_count", "cell_ratio", "corrected_mean", "yield_pct", "phenotype"
    ])
    for sample, metrics in results_data.items():
        writer.writerow([
            sample,
            metrics["dilution"],
            metrics["raw_mean"],
            metrics["raw_sd"],
            metrics["cell_count"],
            metrics["cell_ratio"],
            metrics["corrected_mean"],
            metrics["sample_ratio_pct"],
            metrics["status"],
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=plaque_assay_results.csv"},
    )


@app.route("/", methods=["GET", "POST"])
def home():
    results = None
    results_json = ""
    error = None
    control_name = "siNT"

    if request.method == "POST":
        control_name = request.form.get("control_name", "siNT").strip()
        uploaded_file = request.files.get("csv_file")

        if not uploaded_file or uploaded_file.filename == "":
            error = "Please upload a valid CSV file."
        else:
            try:
                content_stream = io.StringIO(
                    uploaded_file.stream.read().decode("utf-8-sig"), newline=None
                )
                results = analyze_plaque_assay(
                    content_stream, control_sample=control_name
                )
                results_json = json.dumps(results)
            except Exception as exc:
                error = str(exc)

    return render_template_string(
        HTML_TEMPLATE,
        results=results,
        results_json=results_json,
        error=error,
        control_name=control_name,
    )


if __name__ == "__main__":
    app.run(port=5001)