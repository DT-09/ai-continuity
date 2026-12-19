from .models import AIDependency, AnalysisResult, RiskFinding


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

    score = 100
    findings: list[RiskFinding] = []
    critical_dependencies = 0
    unvalidated_fallbacks = 0

    for dependency in dependencies:
        criticality = dependency.criticality.lower()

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
