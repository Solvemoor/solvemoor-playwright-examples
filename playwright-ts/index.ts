import { chromium } from "playwright";
import {
  SolvemoorClient,
  TaskFailedError,
  redactSecrets,
} from "@solvemoor/sdk";

/**
 * Playwright (TypeScript) example demonstrating:
 * 1. Proxy binding using the same proxy passed to Solvemoor.
 * 2. Fresh single-use `rqdata` extraction before invoking PopularCaptchaEnterpriseToken.
 * 3. Safe failure handling (failed tasks return cost: 0 and are never double-charged).
 * 4. Secret redaction before printing any error output.
 */
async function main(): Promise<void> {
  const apiKey = process.env.SOLVEMOOR_API_KEY?.trim();
  const targetUrl = process.env.TARGET_URL?.trim();
  const websiteKey = process.env.TARGET_SITEKEY?.trim();
  const proxyUrl = process.env.PROXY_URL?.trim();

  if (!apiKey || !targetUrl || !websiteKey) {
    throw new Error("Missing SOLVEMOOR_API_KEY, TARGET_URL, or TARGET_SITEKEY in environment.");
  }

  const client = new SolvemoorClient({ apiKey });

  const browser = await chromium.launch({
    headless: true,
    ...(proxyUrl ? { proxy: { server: proxyUrl } } : {}),
  });

  try {
    const context = await browser.newContext();
    const page = await context.newPage();

    // Capture fresh single-use rqdata from challenge configuration network traffic if present.
    let capturedRqdata: string | undefined;
    page.on("response", async (res) => {
      try {
        const ct = res.headers()["content-type"] ?? "";
        if (!ct.includes("application/json")) return;
        const text = await res.text();
        if (!text.includes("rqdata")) return;
        const parsed = JSON.parse(text) as { rqdata?: unknown };
        if (typeof parsed.rqdata === "string" && parsed.rqdata.length > 0) {
          capturedRqdata = parsed.rqdata;
        }
      } catch {
        // Ignore unrelated responses.
      }
    });

    await page.goto(targetUrl, { waitUntil: "domcontentloaded" });

    const solved = capturedRqdata && proxyUrl
      ? await client.solve({
          type: "PopularCaptchaEnterpriseToken",
          websiteURL: targetUrl,
          websiteKey,
          proxy: proxyUrl,
          rqdata: capturedRqdata,
          userAgent: await page.evaluate(() => navigator.userAgent),
        })
      : proxyUrl
        ? await client.solve({
            type: "PopularCaptchaToken",
            websiteURL: targetUrl,
            websiteKey,
            proxy: proxyUrl,
          })
        : await client.solve({
            type: "PopularCaptchaTokenProxyLess",
            websiteURL: targetUrl,
            websiteKey,
          });

    console.log(
      `Solved taskId=${solved.taskId} costDecimal=${solved.costDecimal} elapsedMs=${solved.elapsedMs}`,
    );

    // Inject solved token into the hidden captcha response field cleanly without logging the token.
    await page.evaluate((token: string) => {
      const fields = document.querySelectorAll<HTMLTextAreaElement | HTMLInputElement>(
        'textarea[name$="captcha-response"]',
      );
      for (const el of fields) {
        el.value = token;
      }
    }, solved.solution.token);
  } catch (err) {
    if (err instanceof TaskFailedError) {
      // Held balance is automatically released by the Solvemoor escrow ledger (cost: 0).
      console.error(`Solve failed cleanly (cost=0): code=${err.errorCode} taskId=${err.taskId}`);
      process.exitCode = 1;
      return;
    }
    const rawMsg = err instanceof Error ? err.message : String(err);
    console.error(redactSecrets(rawMsg, [apiKey, proxyUrl, capturedRqdataFallback(err)]));
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
}

function capturedRqdataFallback(_err: unknown): undefined {
  return undefined;
}

void main();
