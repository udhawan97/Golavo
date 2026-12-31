import { expect, test } from "@playwright/test";
import { debriefFixture } from "./fixtures/debrief";

test("open a shared debrief from search and change clubs on a narrow screen", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const id = "m_78edfba64a143e12";
  const { row, data } = debriefFixture(id);
  await page.addInitScript(() => {
    Object.assign(window, { __GOLAVO_RUNTIME__: { apiBase: location.origin } });
  });
  await page.route("**/health", route => route.fulfill({ json: { ok: true } }));
  await page.route("**/api/v1/**", route => route.fulfill({ status: 404 }));
  await page.route(`**/api/v1/matches/${id}`, route => route.fulfill({
    json: { schema_version: data.schema_version, match: row, linked_by: null },
  }));
  await page.route(`**/api/v1/matches/${id}/debrief`, route => route.fulfill({ json: data }));

  await page.goto("/#/matches");
  const shortcuts = page.getByRole("navigation", { name: "2018 match debriefs" });
  await expect(shortcuts.getByRole("link", { name: /Liverpool v Brighton/ })).toHaveAttribute("href", "#/match/m_00e972c3ad964f1a");
  await expect(shortcuts.getByRole("link", { name: /Manchester United v Watford/ })).toHaveAttribute("href", "#/match/m_ac2bcc2d5032549d");
  await shortcuts.getByRole("link", { name: /Brighton v Manchester United/ }).click();
  const panel = page.getByRole("region", { name: "Match debrief", exact: true });
  await panel.getByRole("button", { name: "Generate debrief" }).click();
  await expect(panel).toContainText("5 of 27");
  await panel.getByRole("combobox", { name: "Brighton & Hove Albion player" }).selectOption("P. Groß");
  await panel.getByRole("button", { name: "First half" }).click();
  await panel.getByRole("button", { name: "Manchester United" }).click();
  const players = panel.getByRole("combobox", { name: "Manchester United player" });
  await expect(players).toHaveValue("");
  await expect(panel.getByRole("button", { name: "Full match" })).toHaveAttribute("aria-pressed", "true");
  await expect(panel).toContainText("12 of 62");
  await expect(panel).not.toContainText("P. Groß");
  await panel.getByText("Earlier central entries · full match").click();
  await expect(panel.getByRole("link", { name: "Arsenal" })).toHaveAttribute("href", "#/match/m_000d529770309408");
  expect(await panel.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
  await players.selectOption("N. Matić");
  await expect(panel).toContainText("4 of 14");
});
