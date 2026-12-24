import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import type { NarrativeResponse } from "../../lib/ai";
import type { Outcome } from "../../lib/contract";
import { Result } from "./AiResult";

const response: NarrativeResponse = {
  status: "ok",
  provider: "ollama",
  model: "local-test",
  prompt_version: "test",
  bundle_hash: "test",
  cached: false,
  reason: null,
  notes: [],
  sources: ["Verdict only", "Match analysis", "History", "Scenario"].map((title) => ({
    source_id: title, kind: "engine", title, url: "",
  })),
  numbers: [{ id: "draw", label: "Draw chance", display: "27.4%", unit: "probability" }],
  narration: {
    schema_version: "0.3.0",
    verdict: {
      text: "Draw",
      source_ids: ["Verdict only", "Match analysis"],
      number_refs: ["draw"],
    },
    claims: [{ text: "The two models agree.", source_ids: ["Match analysis"], number_refs: [] }],
    scenarios: [],
    candidate_facts: [],
  },
};

function render(leadingOutcome: Outcome | null, data = response, isMatch = true) {
  return renderToStaticMarkup(createElement(Result, {
    data, isMatch, depth: isMatch ? "fast" : "deep",
    context: { homeTeam: "Aston Villa", awayTeam: "Leeds United", leadingOutcome },
    onRefresh: () => undefined,
    onRetry: () => undefined,
  }));
}

describe("AI verdict presentation", () => {
  it("shows one engine pick even if a cited Fast verdict says Draw", () => {
    const html = render("home");
    expect(html).toContain('aria-label="Engine pick: Aston Villa"');
    expect(html).toContain("<strong>Aston Villa</strong>");
    expect(html).toContain("Engine verdict · deterministic");
    expect(html).not.toContain(">Draw<");
    expect(html).not.toContain("27.4%");
    expect(html).not.toContain("Verdict only");
    expect(html).toContain('aria-label="cited by 1 claim"');
    expect(html).toContain("The two models agree.");
    expect(html).toContain('aria-label="Evidence 1: Match analysis"');
  });

  it("uses the sealed outcome when a cached Deep read names another team", () => {
    const narration = response.narration!;
    const verdict = { ...narration.verdict!, text: "Aston Villa are more likely to win." };
    const html = render("away", { ...response, cached: true, narration: { ...narration, verdict } }, false);
    expect(html).toContain('aria-label="Engine pick: Leeds United"');
    expect(html).toContain("<strong>Leeds United</strong>");
    expect(html).not.toContain(verdict.text);
    expect(html).toContain("cached");
  });

  it("shows a deterministic draw even without an analyst verdict", () => {
    const html = render("draw", { ...response, narration: { ...response.narration!, verdict: null } });
    expect(html).toContain('aria-label="Engine pick: Draw"');
    expect(html).toContain("<strong>Draw</strong>");
  });

  it("never promotes a model verdict if the engine has no pick", () => {
    const html = render(null);
    expect(html).not.toContain("ai-verdict");
    expect(html).toContain("The two models agree.");
    const empty = render(null, { ...response, narration: { ...response.narration!, claims: [] } });
    expect(empty).not.toContain("ai-evidence");
    expect(empty).toContain("nothing it could ground");
  });

  it("numbers scenario citations before extra notes and skips the model verdict", () => {
    const narration = response.narration!;
    const claim = narration.claims[0];
    const claims = [claim, claim, claim, claim, { ...claim, text: "Extra note", source_ids: ["History"] }];
    const scenarios = [{ ...claim, text: "A possible scenario", source_ids: ["Scenario"] }];
    const html = render("home", { ...response, narration: { ...narration, claims, scenarios } });
    expect(html).toContain('aria-label="Evidence 2: Scenario"');
    expect(html).toContain('aria-label="Evidence 3: History"');
  });
});
