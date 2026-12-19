from app.engine import analyze_dependencies
from app.models import AIDependency


def dependency(**overrides):
    values = {
        "application": "Customer Support AI",
        "provider": "Provider A",
        "model": "Model X",
        "business_process": "Customer Support",
        "annual_revenue_exposure": 0,
        "criticality": "critical",
        "fallback_provider": None,
        "fallback_validated": False,
    }
    values.update(overrides)
    return AIDependency(**values)


def test_critical_dependency_without_fallback_is_high_risk():
    result = analyze_dependencies([dependency()])
    assert result.total_dependencies == 1
    assert result.critical_dependencies == 1
    assert result.continuity_score == 75
    assert any(f.title == "No fallback provider configured" for f in result.findings)


def test_unvalidated_fallback_is_detected():
    result = analyze_dependencies([
        dependency(criticality="high", fallback_provider="Provider B")
    ])
    assert result.unvalidated_fallbacks == 1
    assert result.continuity_score == 90
    assert any(f.title == "Fallback exists but is unvalidated" for f in result.findings)


def test_validated_fallback_reduces_no_readiness_points():
    result = analyze_dependencies([
        dependency(criticality="medium", fallback_provider="Provider B", fallback_validated=True)
    ])
    assert result.continuity_score == 100
    assert result.findings == []


def test_empty_dependency_list_returns_neutral_baseline():
    result = analyze_dependencies([])
    assert result.continuity_score == 100
    assert result.total_dependencies == 0
    assert result.findings == []


def test_financial_exposure_does_not_change_continuity_score():
    low = analyze_dependencies([dependency(annual_revenue_exposure=10_000)])
    high = analyze_dependencies([dependency(annual_revenue_exposure=10_000_000)])
    assert low.continuity_score == high.continuity_score == 75
    assert any(f.title == "High stated financial exposure" for f in high.findings)
    assert not any(f.title == "High stated financial exposure" for f in low.findings)


def test_exposure_is_reported_as_impact_not_probability():
    result = analyze_dependencies([dependency(annual_revenue_exposure=2_000_000)])
    finding = next(f for f in result.findings if f.title == "High stated financial exposure")
    assert finding.financial_exposure == 2_000_000
    assert "not a continuity-readiness score input" in finding.explanation


import pytest


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("application", "   ", "application must be a non-empty string"),
        ("provider", "", "provider must be a non-empty string"),
        ("criticality", "urgent", "criticality must be one of"),
        ("annual_revenue_exposure", -1, "cannot be negative"),
        ("annual_revenue_exposure", float("nan"), "must be a number"),
        ("fallback_provider", "   ", "fallback_provider must be a non-empty string"),
        ("fallback_validated", True, "requires a fallback_provider"),
    ],
)
def test_invalid_inventory_records_are_rejected(field, value, message):
    with pytest.raises(ValueError, match=message):
        analyze_dependencies([dependency(**{field: value})])


def test_criticality_is_case_and_whitespace_insensitive():
    result = analyze_dependencies([dependency(criticality=" CRITICAL ")])
    assert result.criticality_score if hasattr(result, "criticality_score") else result.continuity_score == 75


def test_medium_dependency_without_fallback_does_not_claim_high_risk():
    result = analyze_dependencies([dependency(criticality="medium")])
    assert result.continuity_score == 100
    assert result.findings == []
