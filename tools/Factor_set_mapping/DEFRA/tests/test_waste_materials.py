"""
Tests for waste disposal and material use decision point rules.
Covers: Material (rule 5), Disposal Route (rule 6).
"""

import sys
from pathlib import Path
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from rules.rule_05_material import apply_material
from rules.rule_06_disposal_route import apply_disposal_route


def make_row(**kwargs) -> pd.Series:
    defaults = {
        "Level 1": "", "Level 2": "", "Level 3": "", "Level 4": "",
        "Column Text": "", "UOM (Simple)": "",
    }
    defaults.update(kwargs)
    return pd.Series(defaults)


class TestMaterial:
    def test_paper(self):
        row = make_row(**{"Level 1": "Material use", "Level 2": "Paper", "Level 3": ""})
        assert apply_material(row) == "Paper"

    def test_plastics(self):
        row = make_row(**{"Level 1": "Material use", "Level 2": "Plastics", "Level 3": ""})
        assert apply_material(row) == "Plastics"

    def test_metals(self):
        row = make_row(**{"Level 1": "Material use", "Level 2": "Metals", "Level 3": ""})
        assert apply_material(row) == "Metals"

    def test_construction_uses_level3(self):
        row = make_row(**{"Level 1": "Material use", "Level 2": "Construction", "Level 3": "Concrete"})
        assert apply_material(row) == "Concrete"

    def test_non_material_returns_na(self):
        row = make_row(**{"Level 1": "Waste disposal", "Level 2": "Landfill"})
        assert apply_material(row) == "N/A"


class TestDisposalRoute:
    def test_landfill(self):
        row = make_row(**{"Level 1": "Waste disposal", "Level 2": "Landfill"})
        assert apply_disposal_route(row) == "Landfill"

    def test_incineration(self):
        row = make_row(**{"Level 1": "Waste disposal", "Level 2": "Incineration with Energy Recovery"})
        assert apply_disposal_route(row) == "Incineration"

    def test_closed_loop_recycling(self):
        row = make_row(**{"Level 1": "Waste disposal", "Level 2": "Closed-loop recycling"})
        assert apply_disposal_route(row) == "Closed-loop recycling"

    def test_open_loop_recycling(self):
        row = make_row(**{"Level 1": "Waste disposal", "Level 2": "Open-loop recycling"})
        assert apply_disposal_route(row) == "Open-loop recycling"

    def test_composting(self):
        row = make_row(**{"Level 1": "Waste disposal", "Level 2": "Composting"})
        assert apply_disposal_route(row) == "Composting"

    def test_anaerobic_digestion(self):
        row = make_row(**{"Level 1": "Waste disposal", "Level 2": "Anaerobic digestion"})
        assert apply_disposal_route(row) == "Anaerobic Digestion"

    def test_non_waste_returns_na(self):
        row = make_row(**{"Level 1": "Material use", "Level 2": "Paper"})
        assert apply_disposal_route(row) == "N/A"

    def test_fuel_returns_na(self):
        row = make_row(**{"Level 1": "Fuel", "Level 2": "Diesel"})
        assert apply_disposal_route(row) == "N/A"
