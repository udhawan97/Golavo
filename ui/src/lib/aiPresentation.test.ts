import { describe, expect, it } from "vitest";
import type { MatchAnalysis } from "./contract";
import type { NarrationClaim } from "./ai";
import {
  leadingOutcomeFromProbs,
  presentAiClaims,
  presentOutcome,
  matchLeadingOutcome,
} from "./aiPresentation";

const claim = (text: string): NarrationClaim => ({ text, source_ids: [], number_refs: [] });

describe("presentAiClaims", () => {
  it("keeps an empty response honestly empty", () => {
    expect(presentAiClaims([])).toEqual({ story: null, signals: [], notes: [] });
  });

  it("uses the original order without rewriting or duplicating claims", () => {
    const claims = ["story", "one", "two", "three", "four", "five"].map(claim);
    const result = presentAiClaims(claims);

    expect(result.story).toBe(claims[0]);
    expect(result.signals).toEqual(claims.slice(1, 4));
    expect(result.notes).toEqual(claims.slice(4));
    expect([result.story, ...result.signals, ...result.notes]).toEqual(claims);
  });
});

describe("engine picks in AI reads", () => {
  it("requires the same analysis and leading outcome as the match verdict", () => {
    const analysis = {
      abstained: false,
      score_matrix: {},
      council: { leading_outcome: "home" },
    } as MatchAnalysis;
    expect(matchLeadingOutcome(analysis)).toBe("home");
    expect(matchLeadingOutcome(null)).toBeNull();
    expect(matchLeadingOutcome({ ...analysis, abstained: true })).toBeNull();
    expect(matchLeadingOutcome({ ...analysis, score_matrix: null })).toBeNull();
    expect(matchLeadingOutcome({
      ...analysis, council: { ...analysis.council, leading_outcome: null, voices_agree: false },
    })).toBeNull();
  });

  it("turns engine outcomes into fixture labels", () => {
    expect(presentOutcome("home", "England", "Argentina")).toBe("England");
    expect(presentOutcome("away", "England", "Argentina")).toBe("Argentina");
    expect(presentOutcome("draw", "England", "Argentina")).toBe("Draw");
  });

  it("uses only the largest sealed probability and respects abstention", () => {
    expect(leadingOutcomeFromProbs({ home: 0.51, draw: 0.27, away: 0.22 })).toBe("home");
    expect(leadingOutcomeFromProbs({ home: 0.24, draw: 0.31, away: 0.45 })).toBe("away");
    expect(leadingOutcomeFromProbs({ home: 0.4, draw: 0.2, away: 0.4 })).toBeNull();
    expect(leadingOutcomeFromProbs(null)).toBeNull();
  });
});
