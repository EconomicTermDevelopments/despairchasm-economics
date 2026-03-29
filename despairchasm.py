"""
Despairchasm: computational implementation for behavioral economics analysis.

Despairchasm refers to the widening economic and psychological gulf between population groups experiencing deaths of despair (suicide, drug overdose, alcohol-related mortality) and those maintaining stable life expectancy, characterized by diverging mortality rates, income trajectories, and social mobility outcomes. This module provides a reproducible calculator that validates the canonical channels, normalizes each series, computes a weighted index, and supports simple counterfactual policy simulation. The design is intentionally transparent so researchers can inspect how the concept moves from definition to code. Typical uses include comparative diagnostics, notebook-based scenario testing, and integration into empirical pipelines where consistent measurement matters as much as prediction.
"""
from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd

# Despairchasm channels track the observable anatomy of the canonical definition.
TERM_CHANNELS = [
    "mortality_gap",  # Mortality gap captures a distinct economic channel.
    "income_divergence",  # Income divergence captures a distinct economic channel.
    "employment_insecurity",  # Employment insecurity captures a distinct economic channel.
    "mental_health_burden",  # Mental health burden captures a distinct economic channel.
    "substance_use_risk",  # Substance use risk captures a distinct economic channel.
    "social_mobility_block",  # Social mobility block captures a distinct economic channel.
    "community_resilience",  # Community resilience mitigates exposure when it is high.
]

# Weighted channels preserve the repository's existing score logic.
WEIGHTED_CHANNELS = [
    "mortality_gap",
    "income_divergence",
    "employment_insecurity",
    "mental_health_burden",
    "substance_use_risk",
    "social_mobility_block",
    "community_resilience",
]

# Default weights encode the relative economic importance of each weighted channel.
DEFAULT_WEIGHTS: dict[str, float] = {
    "mortality_gap": 0.2,  # Mortality gap captures a distinct economic channel.
    "income_divergence": 0.16,  # Income divergence captures a distinct economic channel.
    "employment_insecurity": 0.16,  # Employment insecurity captures a distinct economic channel.
    "mental_health_burden": 0.16,  # Mental health burden captures a distinct economic channel.
    "substance_use_risk": 0.14,  # Substance use risk captures a distinct economic channel.
    "social_mobility_block": 0.1,  # Social mobility block captures a distinct economic channel.
    "community_resilience": 0.08,  # Community resilience mitigates exposure when it is high.
}


class DespairchasmCalculator:
    """
    Compute Despairchasm index scores from tabular data.

    Parameters
    ----------
    weights : dict[str, float] | None
        Optional weights overriding DEFAULT_WEIGHTS. Keys must match
        WEIGHTED_CHANNELS and values must sum to 1.0.
    """

    def __init__(self, weights: Optional[dict[str, float]] = None) -> None:
        # Alternative weights are useful for robustness checks across specifications.
        self.weights = weights or DEFAULT_WEIGHTS.copy()

        # Exact key matching prevents silent omission of economically relevant channels.
        if set(self.weights) != set(WEIGHTED_CHANNELS):
            raise ValueError(f"Weights must include exactly these channels: {WEIGHTED_CHANNELS}")

        # Unit-sum weights keep the index interpretable across datasets.
        if abs(sum(self.weights.values()) - 1.0) >= 1e-6:
            raise ValueError("Weights must sum to 1.0")

    @staticmethod
    def _normalise(series: pd.Series) -> pd.Series:
        """
        Return min-max normalized values on the unit interval.
        """
        lo = float(series.min())
        hi = float(series.max())
        if hi == lo:
            # Degenerate channels should not create spurious variation.
            return pd.Series(np.zeros(len(series)), index=series.index)
        return (series - lo) / (hi - lo)

    def calculate_despairchasm(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Compute normalized channels, composite scores, and qualitative bands.
        """
        # Full channel validation keeps the score tied to the canonical definition.
        missing = [channel for channel in TERM_CHANNELS if channel not in df.columns]
        if missing:
            raise ValueError(f"Missing Despairchasm channels: {missing}")

        out = df.copy()
        for channel in TERM_CHANNELS:
            out[f"{channel}_norm"] = self._normalise(out[channel])

        # Positive channels intensify the mechanism while negative channels offset it.
        out["despairchasm_index"] = (
            + self.weights["mortality_gap"] * out["mortality_gap_norm"]
            + self.weights["income_divergence"] * out["income_divergence_norm"]
            + self.weights["employment_insecurity"] * out["employment_insecurity_norm"]
            + self.weights["mental_health_burden"] * out["mental_health_burden_norm"]
            + self.weights["substance_use_risk"] * out["substance_use_risk_norm"]
            + self.weights["social_mobility_block"] * out["social_mobility_block_norm"]
            + self.weights["community_resilience"] * (1.0 - out["community_resilience_norm"])
        )

        # Three bands keep the metric usable in audits, papers, and dashboards.
        out["despairchasm_band"] = pd.cut(
            out["despairchasm_index"],
            bins=[-np.inf, 0.33, 0.66, np.inf],
            labels=["low", "moderate", "high"],
        )
        return out

    def simulate_policy(self, df: pd.DataFrame, channel: str, reduction: float = 0.2) -> pd.DataFrame:
        """
        Simulate a policy shock that reduces one observed channel.
        """
        if channel not in TERM_CHANNELS:
            raise ValueError(f"Unknown Despairchasm channel: {channel}")
        if reduction < 0.0 or reduction > 1.0:
            raise ValueError("reduction must be between 0.0 and 1.0")

        # Counterfactual shocks translate reforms into score movements.
        df_policy = df.copy()
        df_policy[channel] = df_policy[channel] * (1 - reduction)
        return self.calculate_despairchasm(df_policy)


if __name__ == "__main__":
    sample = pd.read_csv("despairchasm_dataset.csv")
    calc = DespairchasmCalculator()
    print(calc.calculate_despairchasm(sample)[["despairchasm_index", "despairchasm_band"]].head(10).to_string(index=False))

    scenario = calc.simulate_policy(sample, channel="mortality_gap", reduction=0.15)
    print("\nPolicy Scenario Mean Index:")
    print(float(scenario["despairchasm_index"].mean()))
