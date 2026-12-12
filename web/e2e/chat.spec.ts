import { expect, test } from "@playwright/test";

// End-to-end: register, send a message, and watch the reply stream in. Requires the backend (echo
// provider) and the web app running — see the repo README's e2e section.
test("register, send a message, and see a streamed reply", async ({ page }) => {
  await page.goto("/");

  const username = "e2e-" + Math.random().toString(36).slice(2, 8);
  await page.getByPlaceholder("username").fill(username);
  await page.getByPlaceholder("password").fill("hunter2");
  await page.getByRole("button", { name: "Register" }).click();
  await expect(page.getByText("Signed in.")).toBeVisible();

  await page.getByPlaceholder("Message…").fill("hello world");
  await page.getByRole("button", { name: "Send" }).click();

  await expect(page.locator(".msg.user").last()).toContainText("hello world");
  await expect(page.locator(".msg.assistant").last()).toContainText("You said: hello world");
});
