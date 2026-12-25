import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";

test("an experiment is run, saved, repeated, compared and exported", async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto("/login");
  await page.getByLabel("Email").fill("operations@demo.example.com");
  await page.getByLabel("Password").fill("Demo-Pass-2026!");
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByRole("link", { name: "Digital twin" }).first().click();

  const form = page.getByRole("form", { name: "New experiment" });
  const stamp = Date.now();
  for (const [name, technicians] of [[`Baseline ${stamp}`, "1"], [`Two technicians ${stamp}`, "2"]]) {
    await form.getByLabel("Name").fill(name);
    await form.getByLabel("Laboratory technicians").fill(technicians);
    await form.getByLabel("Repeats (5 to 50)").fill("5");
    await form.getByRole("button", { name: "Run and save" }).click();
    await expect(page.getByRole("region", { name: `Result: ${name}` })).toContainText("Sensitivity");
  }
  await expect(page.getByRole("region", { name: /^Result:/ })).toHaveCount(2);

  const item = page.getByRole("region", { name: "Saved experiments" }).getByRole("listitem").filter({ hasText: `Baseline ${stamp}` });
  await item.getByRole("button", { name: "Repeat" }).click();
  await expect(page.getByText("the result is identical")).toBeVisible();

  const download = page.waitForEvent("download");
  await page.getByRole("region", { name: `Result: Baseline ${stamp}` }).getByRole("link", { name: "CSV" }).click();
  expect(readFileSync(await (await download).path(), "utf-8")).toContain("Simulated stages");
});
