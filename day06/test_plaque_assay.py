import io
import json
import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(__file__))

from plaque_assay import analyze_plaque_assay
from app import app


def test_standard_calculations_and_classification():
    """Verify mean, SD, cell normalization ratio, yield percentage, and phenotype status."""
    csv_data = io.StringIO(
        "sample_id,dilution,rep1,rep2,rep3,cell_count\n"
        "siNT,-4,40,50,60,200000\n"
        "siGeneX,-4,10,15,20,100000\n"
        "siStrong,-4,5,5,5,200000\n"
    )

    results = analyze_plaque_assay(csv_data)

    assert results["siNT"]["raw_mean"] == 50.0
    assert results["siNT"]["raw_sd"] == 10.0
    assert results["siNT"]["sample_ratio_pct"] == 100
    assert results["siNT"]["status"] == "Control"

    assert results["siGeneX"]["raw_mean"] == 15.0
    assert results["siGeneX"]["raw_sd"] == 5.0
    assert results["siGeneX"]["cell_ratio"] == 2.0
    assert results["siGeneX"]["corrected_mean"] == 30
    assert results["siGeneX"]["sample_ratio_pct"] == 60
    assert results["siGeneX"]["status"] == "Moderate Inhibition"

    assert results["siStrong"]["sample_ratio_pct"] == 10
    assert results["siStrong"]["status"] == "Strong Inhibition"


def test_custom_control_sample():
    """Verify that a custom control sample name works properly instead of 'siNT'."""
    csv_data = io.StringIO(
        "sample_id,dilution,rep1,rep2,rep3,cell_count\n"
        "Mock,-3,80,80,80,100000\n"
        "Treated,-3,20,20,20,100000\n"
    )

    results = analyze_plaque_assay(csv_data, control_sample="Mock")

    assert results["Mock"]["sample_ratio_pct"] == 100
    assert results["Mock"]["status"] == "Control"
    assert results["Treated"]["sample_ratio_pct"] == 25
    assert results["Treated"]["status"] == "Strong Inhibition"


def test_missing_control_raises_error():
    """Verify that a ValueError is raised when the specified control sample is missing."""
    csv_data = io.StringIO(
        "sample_id,dilution,rep1,rep2,rep3,cell_count\n"
        "SampleA,-4,30,30,30,150000\n"
    )

    with pytest.raises(ValueError, match="not found"):
        analyze_plaque_assay(csv_data, control_sample="siNT")


def test_zero_cell_count():
    """Verify that a cell count of zero does not cause a ZeroDivisionError."""
    csv_data = io.StringIO(
        "sample_id,dilution,rep1,rep2,rep3,cell_count\n"
        "siNT,-4,50,50,50,200000\n"
        "DeadCells,-4,10,10,10,0\n"
    )

    results = analyze_plaque_assay(csv_data)

    assert results["DeadCells"]["cell_ratio"] == 0.0
    assert results["DeadCells"]["corrected_mean"] == 0
    assert results["DeadCells"]["sample_ratio_pct"] == 0


def test_export_results_endpoint():
    """Verify that the /export-results Flask endpoint returns a downloadable CSV."""
    client = app.test_client()
    sample_results = {
        "siNT": {
            "dilution": "-4",
            "raw_mean": 50.0,
            "raw_sd": 2.0,
            "cell_count": 200000.0,
            "cell_ratio": 1.0,
            "corrected_mean": 50,
            "sample_ratio_pct": 100,
            "status": "Control",
        }
    }
    response = client.post(
        "/export-results", data={"results_json": json.dumps(sample_results)}
    )
    assert response.status_code == 200
    assert "text/csv" in response.content_type
    assert b"sample_id,dilution,raw_mean,raw_sd" in response.data
    assert b"siNT,-4,50.0,2.0" in response.data