import { test } from "@playwright/test";

// The walkthrough the README shows: register, send a message, and watch the reply stream in token by
// token. Paced with small pauses so the recorded GIF is easy to follow; it is not an assertion test
// (the e2e suite covers correctness), so it only drives the UI and lets the video capture the result.
test("register, send a message, and watch the reply stream in", async ({ page }) => {
  const pause = (ms: number) => page.waitForTimeout(ms);

  await page.goto("/");
  await pause(700);

  const username = "ada-" + Math.random().toString(36).slice(2, 6);
  await page.getByPlaceholder("username").pressSequentially(username, { delay: 70 });
  await page.getByPlaceholder("password").pressSequentially("hunter2", { delay: 70 });
  await pause(400);
  await page.getByRole("button", { name: "Register" }).click();
  await page.getByText("Signed in.").waitFor();
  await pause(700);

  await page.getByPlaceholder("Message…").pressSequentially("Explain SSE streaming in one line.", { delay: 45 });
  await pause(400);
  await page.getByRole("button", { name: "Send" }).click();
  await page.locator(".msg.assistant").last().waitFor();
  await pause(1500);

  await page.getByPlaceholder("Message…").pressSequentially("Thanks!", { delay: 70 });
  await page.getByRole("button", { name: "Send" }).click();
  await page.locator(".msg.assistant").last().waitFor();
  await pause(1600);
});
