from pydantic import BaseModel, Field, field_validator, model_validator


# Minimum coherence_score required before a proposal may be committed.
CRITIC_APPROVAL_THRESHOLD = 70


class PlotProposal(BaseModel):
    central_conflict: str = Field(min_length=10)
    proposed_events: list[str] = Field(min_length=2, max_length=5)
    causal_logic: str = Field(min_length=10)
    unresolved_questions: list[str] = Field(default_factory=list)

    @field_validator("proposed_events")
    @classmethod
    def validate_events(cls, values: list[str]) -> list[str]:
        if any(not value.strip() for value in values):
            raise ValueError("Proposed events cannot be empty.")
        return values


class CharacterProposal(BaseModel):
    character_developments: list[str] = Field(min_length=1, max_length=5)
    dialogue: list[str] = Field(min_length=1, max_length=5)
    motivations: list[str] = Field(min_length=1, max_length=5)
    proposed_story_continuation: str = Field(min_length=20)

    @field_validator(
        "character_developments",
        "dialogue",
        "motivations",
    )
    @classmethod
    def validate_nonempty_entries(cls, values: list[str]) -> list[str]:
        if any(not value.strip() for value in values):
            raise ValueError("List entries cannot be empty.")
        return values


class CriticEvaluation(BaseModel):
    approved: bool = Field(
        description=(
            "True only when the proposal is coherent enough to commit. "
            f"Must be false when coherence_score is below "
            f"{CRITIC_APPROVAL_THRESHOLD}."
        )
    )
    coherence_score: int = Field(
        ge=0,
        le=100,
        description=(
            "Narrative coherence as an integer from 0 to 100 only "
            "(never a 0 to 10 scale). "
            f"Approve only when this value is at least "
            f"{CRITIC_APPROVAL_THRESHOLD}."
        ),
    )
    continuity_issues: list[str] = Field(default_factory=list)
    causal_issues: list[str] = Field(default_factory=list)
    revision_instructions: list[str] = Field(default_factory=list)
    explanation: str = Field(min_length=10)

    @model_validator(mode="after")
    def align_score_scale_and_approval(self) -> "CriticEvaluation":
        """Correct common model mistakes: 1-10 scoring and score/approval drift."""

        score = self.coherence_score
        issues = self.continuity_issues + self.causal_issues

        # Glowing approval with a single-digit score usually means a 1-10 scale.
        if (
            self.approved
            and 1 <= score <= 10
            and not issues
            and not self.revision_instructions
        ):
            score = score * 10

        approved = self.approved and score >= CRITIC_APPROVAL_THRESHOLD

        instructions = list(self.revision_instructions)
        if self.approved and not approved:
            if not instructions:
                instructions.append(
                    "Raise narrative coherence above "
                    f"{CRITIC_APPROVAL_THRESHOLD}/100 before commit."
                )

        self.coherence_score = score
        self.approved = approved
        self.revision_instructions = instructions
        return self
