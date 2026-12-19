import math

from .models import AIDependency, AnalysisResult, RiskFinding


VALID_CRITICALITY = {"low", "medium", "high", "critical"}


def _validate_dependency(dependency: AIDependency, index: int) -> None:
    """Reject malformed inventory records before producing risk conclusions."""
    required = {
        "application": dependency.application,
        "provider": dependency.provider,
        "model": dependency.model,
        "business_process": dependency.business_process,
        "criticality": dependency.criticality,
    }
    for field_name, value in required.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"dependency[{index}].{field_name} must be a non-empty string")

    if dependency.criticality.strip().lower() not in VALID_CRITICALITY:
        allowed = ", ".join(sorted(VALID_CRITICALITY))
        raise ValueError(
            f"dependency[{index}].criticality must be one of: {allowed}"
        )

    exposure = dependency.annual_revenue_exposure
    if isinstance(exposure, bool) or not isinstance(exposure, (int, float)):
        raise ValueError(
            f"dependency[{index}].annual_revenue_exposure must be a number"
        )
    if not math.isfinite(exposure) or exposure < 0:
        raise ValueError(
            f"dependency[{index}].annual_revenue_exposure cannot be negative"
        )

    if dependency.fallback_provider is not None:
        if (\n            not isinstance(dependency.fallback_provider, str)\n            or not dependency.fallback_provider.strip()\n        ):
            raise ValueError(
                f"dependency[{index}].fallback_provider must be a non-empty string or None"
            )
    if not isinstance(dependency.fallback_validated, bool):
        raise ValueError(
            f"dependency[{index}].fallback_validated must be a boolean"
        )
    if dependency.fallback_validated and not dependency.fallback_provider:
        raise ValueError(
            f"dependency[{index}].fallback_validated requires a fallback_provider"
        )


def analyze_dependencies(
    dependencies: list[AIDependency],
) -> AnalysisResult:
    """
    Produce a deterministic triage score and separate evidence-backed findings.

    The score reflects fallback readiness only. Financial exposure is reported
    as an operator-supplied impact field; it does not reduce the score because
    exposure magnitude is not evidence of provider-failure probability or
    continuity readiness.
    """
    if not dependencies:
        return AnalysisResult(
            continuity_score=100,
            total_dependencies=0,
            critical_dependencies=0,
            unvalidated_fallbacks=0,
            findings=[],
        )

    for index, dependency in enumerate(dependencies):
        _validate_dependency(dependency, index)

    score = 100
    findings: list[RiskFinding] = []
    critical_dependencies = 0
    unvalidated_fallbacks = 0

    for dependency in dependencies:
        criticality = dependency.criticality.strip().lower()

        if criticality in {"high", "critical"}:
            critical_dependencies += 1

        if criticality in {"high", "critical"} and not dependency.fallback_provider:
            deduction = 25 if criticality == "critical" else 15
            score -= deduction
            findings.append(
                RiskFinding(
                    severity="CRITICAL" if criticality == "critical" else "HIGH",
                    title="No fallback provider configured",
                    explanation=(
                        f"{dependency.application} depends on {dependency.provider} "
                        f"for a {criticality}-critical business process, but no "
                        "fallback provider is configured."
                    ),
                    financial_exposure=dependency.annual_revenue_exposure,
                )
            )
        elif dependency.fallback_provider and not dependency.fallback_validated:
            unvalidated_fallbacks += 1
            score -= 10
            findings.append(
                RiskFinding(
                    severity="HIGH",
                    title="Fallback exists but is unvalidated",
                    explanation=(
                        f"{dependency.application} has {dependency.fallback_provider} "
                        "configured as a fallback, but the fallback has not been "
                        "validated."
                    ),
                    financial_exposure=dependency.annual_revenue_exposure,
                )
            )

        if dependency.annual_revenue_exposure >= 1_000_000:
            findings.append(
                RiskFinding(
                    severity="HIGH",
                    title="High stated financial exposure",
                    explanation=(
                        f"{dependency.application} has operator-reported annual "
                        f"revenue exposure of "
                        f"${dependency.annual_revenue_exposure:,.0f}. This is an "
                        "impact indicator, not a continuity-readiness score input."
                    ),
                    financial_exposure=dependency.annual_revenue_exposure,
                )
            )

    return AnalysisResult(
        continuity_score=max(0, min(100, score)),
        total_dependencies=len(dependencies),
        critical_dependencies=critical_dependencies,
        unvalidated_fallbacks=unvalidated_fallbacks,
        findings=findings,
    )
