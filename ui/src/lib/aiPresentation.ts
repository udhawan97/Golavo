import type { NarrationClaim } from "./ai";
import type { MatchAnalysis, Outcome, Probs } from "./contract";

/**
 * A deterministic reading order for the AI response. The server owns every
 * word; this helper only places the existing ordered claims into progressively
 * deeper UI shelves. It never infers meaning from prose or manufactures copy.
 */
export interface AiPresentation {
  story: NarrationClaim | null;
  signals: NarrationClaim[];
  notes: NarrationClaim[];
}

/** Mirror the match verdict's eligibility. A split council has no leader. */
export function matchLeadingOutcome(analysis: MatchAnalysis | null): Outcome | null {
  if (!analysis || analysis.abstained || !analysis.score_matrix) return null;
  return analysis.council.leading_outcome;
}

/** Turn a deterministic engine outcome into reader-facing fixture copy. */
export function presentOutcome(outcome: Outcome, homeTeam: string, awayTeam: string): string {
  if (outcome === "home") return homeTeam;
  if (outcome === "away") return awayTeam;
  return "Draw";
}

/** Pick the largest sealed probability without introducing an AI judgement. */
export function leadingOutcomeFromProbs(probs: Probs | null): Outcome | null {
  if (!probs) return null;
  const ranked: Array<[Outcome, number]> = [
    ["home", probs.home],
    ["draw", probs.draw],
    ["away", probs.away],
  ];
  ranked.sort((left, right) => right[1] - left[1]);
  return ranked[0][1] > ranked[1][1] ? ranked[0][0] : null;
}

export function presentAiClaims(claims: NarrationClaim[]): AiPresentation {
  return {
    story: claims[0] ?? null,
    signals: claims.slice(1, 4),
    notes: claims.slice(4),
  };
}
