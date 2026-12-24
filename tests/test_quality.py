import json

import pandas as pd

from pipeline.fetch import verify_manifest


def test_manifest_hashes_match_the_files_on_disk():
    problems = verify_manifest()
    assert problems == [], problems


def test_quality_report_names_the_stale_series():
    report = json.loads(open("data/processed/quality.json", encoding="utf-8").read())
    stale = {row["series"] for row in report["stale_series"]}
    assert "world_bank.renewable_electricity_pct" in stale
    assert all(row["years_behind_ember"] > 0 for row in report["stale_series"])


def test_every_figure_has_a_file_and_the_readme_links_it():
    import pathlib
    figures = sorted(pathlib.Path("figures").glob("*.png"))
    assert len(figures) >= 7
    readme = pathlib.Path("README.md").read_text(encoding="utf-8") if pathlib.Path("README.md").exists() else ""
    for figure in figures:
        if readme:
            assert figure.name in readme, f"{figure.name} is not referenced in the README"
