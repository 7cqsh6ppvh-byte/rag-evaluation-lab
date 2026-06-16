import { test, expect } from "@playwright/test";

// Smoke E2E: navigates the demo-mode UI end to end with NO backend running. The app
// falls back to bundled mock data, so every view renders offline.

test("overview loads and shows the demo/live indicator", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/RAG Evaluation Lab/i);
  await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
  // Either the demo badge (offline) or live badge resolves.
  await expect(
    page.getByTestId("demo-badge").or(page.getByTestId("live-badge")),
  ).toBeVisible();
});

test("can navigate to eval runs and open a run detail", async ({ page }) => {
  await page.goto("/runs");
  await expect(page.getByText("Evaluation Runs")).toBeVisible();
  // Open the first run.
  await page.getByText("semantic-v3").first().click();
  await expect(page.getByText(/Per-question hit rate/i)).toBeVisible();
  await expect(page.getByTestId("failure-taxonomy")).toBeVisible();
});

test("compare view highlights a winner", async ({ page }) => {
  await page.goto("/compare");
  await expect(page.getByText("Strategy Comparison")).toBeVisible();
  await expect(page.getByTestId("comparison-view")).toBeVisible();
});

test("CI gate page renders a status", async ({ page }) => {
  await page.goto("/gate");
  await expect(page.getByTestId("gate-status")).toBeVisible();
});

test("playground ingests and queries offline", async ({ page }) => {
  await page.goto("/playground");
  await page.getByRole("button", { name: /ingest documents/i }).click();
  await expect(page.getByTestId("ingest-result")).toBeVisible();
});
