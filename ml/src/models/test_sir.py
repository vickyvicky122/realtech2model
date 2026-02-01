"""Tests for SIR classifier module."""

import numpy as np
import pandas as pd
import pytest

from src.models.sir import Compartment, LSOAClassification, SIRClassifier


@pytest.fixture
def sample_df():
    """Create sample transaction DataFrame with multiple LSOAs and years."""
    records = []

    # LSOA1: Stable prices (Susceptible)
    for year in [2021, 2022, 2023, 2024]:
        base_price = 300000
        for _ in range(10):
            records.append({
                "lsoa_code": "E01000001",
                "price": base_price + np.random.normal(0, 10000),
                "year": year,
            })

    # LSOA2: High growth (Infected)
    for year in [2021, 2022, 2023, 2024]:
        base_price = 300000 * (1.15 ** (year - 2021))  # 15% annual growth
        for _ in range(10):
            records.append({
                "lsoa_code": "E01000002",
                "price": base_price + np.random.normal(0, 10000),
                "year": year,
            })

    # LSOA3: Slowing growth (Recovered)
    # Strong historical growth but slowing in most recent year
    growth_rates = [1.0, 1.25, 1.50, 1.52]  # 25%, 20%, then only 1.3%
    for i, year in enumerate([2021, 2022, 2023, 2024]):
        base_price = 300000 * growth_rates[i]
        for _ in range(10):
            records.append({
                "lsoa_code": "E01000003",
                "price": base_price + np.random.normal(0, 10000),
                "year": year,
            })

    return pd.DataFrame(records)


class TestCompartment:
    """Tests for Compartment enum."""

    def test_compartment_values(self):
        """Should have S, I, R values."""
        assert Compartment.SUSCEPTIBLE.value == "S"
        assert Compartment.INFECTED.value == "I"
        assert Compartment.RECOVERED.value == "R"


class TestLSOAClassification:
    """Tests for LSOAClassification dataclass."""

    def test_create_classification(self):
        """Should create classification with all fields."""
        c = LSOAClassification(
            lsoa_code="E01000001",
            compartment=Compartment.SUSCEPTIBLE,
            transition_prob=0.3,
            price_growth_1y=0.02,
            price_growth_3y=0.05,
            market_heat=0.2,
            anomaly_score=-5.0,
        )

        assert c.lsoa_code == "E01000001"
        assert c.compartment == Compartment.SUSCEPTIBLE
        assert c.transition_prob == 0.3


class TestSIRClassifier:
    """Tests for SIRClassifier."""

    def test_not_fitted_initially(self):
        """Classifier should not be fitted before fit() is called."""
        clf = SIRClassifier()

        assert not clf.is_fitted
        assert clf.classifications_ is None

    def test_fit_creates_classifications(self, sample_df):
        """Fit should create classifications for all LSOAs."""
        clf = SIRClassifier()
        clf.fit(sample_df)

        assert clf.is_fitted
        assert len(clf.classifications_) == 3  # 3 LSOAs

    def test_fit_returns_self(self, sample_df):
        """Fit should return self for chaining."""
        clf = SIRClassifier()
        result = clf.fit(sample_df)

        assert result is clf

    def test_classifies_stable_as_susceptible(self, sample_df):
        """Stable prices should be classified as Susceptible."""
        clf = SIRClassifier()
        clf.fit(sample_df)

        classification = clf.get_classification("E01000001")

        assert classification is not None
        assert classification.compartment == Compartment.SUSCEPTIBLE

    def test_classifies_high_growth_as_infected(self, sample_df):
        """High growth should be classified as Infected."""
        clf = SIRClassifier()
        clf.fit(sample_df)

        classification = clf.get_classification("E01000002")

        assert classification is not None
        assert classification.compartment == Compartment.INFECTED

    def test_classifies_slowing_growth_as_recovered(self, sample_df):
        """Slowing growth after peak should be Recovered."""
        clf = SIRClassifier()
        clf.fit(sample_df)

        classification = clf.get_classification("E01000003")

        assert classification is not None
        assert classification.compartment == Compartment.RECOVERED

    def test_get_compartment_returns_string(self, sample_df):
        """get_compartment should return string value."""
        clf = SIRClassifier()
        clf.fit(sample_df)

        compartment = clf.get_compartment("E01000001")

        assert compartment in ["S", "I", "R"]

    def test_get_compartment_unknown_returns_s(self, sample_df):
        """Unknown LSOA should return Susceptible."""
        clf = SIRClassifier()
        clf.fit(sample_df)

        compartment = clf.get_compartment("UNKNOWN_LSOA")

        assert compartment == "S"

    def test_transition_prob_for_susceptible(self, sample_df):
        """Susceptible LSOAs should have transition probability."""
        clf = SIRClassifier()
        clf.fit(sample_df)

        prob = clf.get_transition_prob("E01000001")

        assert 0.0 <= prob <= 1.0

    def test_transition_prob_for_infected_is_zero(self, sample_df):
        """Infected LSOAs should have 0 transition probability."""
        clf = SIRClassifier()
        clf.fit(sample_df)

        prob = clf.get_transition_prob("E01000002")

        assert prob == 0.0  # Already transitioned

    def test_market_heat_in_range(self, sample_df):
        """Market heat should be between 0 and 1."""
        clf = SIRClassifier()
        clf.fit(sample_df)

        for lsoa_code in ["E01000001", "E01000002", "E01000003"]:
            heat = clf.get_market_heat(lsoa_code)
            assert 0.0 <= heat <= 1.0

    def test_to_dataframe(self, sample_df):
        """to_dataframe should return all classifications."""
        clf = SIRClassifier()
        clf.fit(sample_df)

        df = clf.to_dataframe()

        assert len(df) == 3
        assert "lsoa_code" in df.columns
        assert "compartment" in df.columns
        assert "transition_prob" in df.columns

    def test_get_summary(self, sample_df):
        """get_summary should return compartment counts."""
        clf = SIRClassifier()
        clf.fit(sample_df)

        summary = clf.get_summary()

        assert "total_lsoas" in summary
        assert "n_susceptible" in summary
        assert "n_infected" in summary
        assert "n_recovered" in summary
        assert summary["total_lsoas"] == 3

    def test_missing_columns_raises(self):
        """Missing required columns should raise error."""
        df = pd.DataFrame({"wrong_column": [1, 2, 3]})
        clf = SIRClassifier()

        with pytest.raises(ValueError, match="Missing required columns"):
            clf.fit(df)

    def test_custom_thresholds(self, sample_df):
        """Should accept custom growth thresholds."""
        clf = SIRClassifier(
            growth_threshold_s_to_i=0.20,  # Higher threshold
            growth_threshold_i_to_r=0.10,
        )
        clf.fit(sample_df)

        # With 20% threshold, the 15% growth LSOA might not be Infected
        assert clf.is_fitted
