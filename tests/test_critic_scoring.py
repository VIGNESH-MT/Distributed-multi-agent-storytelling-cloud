from app.agents.schemas import CriticEvaluation


def test_single_digit_approved_score_is_rescaled_to_100_scale():
    evaluation = CriticEvaluation(
        approved=True,
        coherence_score=10,
        continuity_issues=[],
        causal_issues=[],
        revision_instructions=[],
        explanation=(
            "The proposals are coherent, continuous and ready to commit."
        ),
    )

    assert evaluation.coherence_score == 100
    assert evaluation.approved is True


def test_approved_below_threshold_is_demoted():
    evaluation = CriticEvaluation(
        approved=True,
        coherence_score=55,
        continuity_issues=[],
        causal_issues=[],
        revision_instructions=[],
        explanation="Some strengths exist but the draft still needs work.",
    )

    assert evaluation.approved is False
    assert evaluation.coherence_score == 55
    assert evaluation.revision_instructions


def test_high_score_approval_is_unchanged():
    evaluation = CriticEvaluation(
        approved=True,
        coherence_score=88,
        explanation="Strong continuity and clear causal progression throughout.",
    )

    assert evaluation.approved is True
    assert evaluation.coherence_score == 88
