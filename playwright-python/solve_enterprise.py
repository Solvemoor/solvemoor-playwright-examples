import asyncio
import os
from typing import Optional

from playwright.async_api import async_playwright
from solvemoor import (
    AsyncSolvemoorClient,
    PopularCaptchaEnterpriseTokenTask,
    PopularCaptchaTokenProxyLessTask,
    PopularCaptchaTokenTask,
    TaskFailedError,
    redact_secrets,
)


async def main() -> None:
    api_key = os.environ.get("SOLVEMOOR_API_KEY", "").strip()
    target_url = os.environ.get("TARGET_URL", "").strip()
    website_key = os.environ.get("TARGET_SITEKEY", "").strip()
    proxy_url = os.environ.get("PROXY_URL", "").strip()

    if not api_key or not target_url or not website_key:
        raise RuntimeError("Set SOLVEMOOR_API_KEY, TARGET_URL, and TARGET_SITEKEY in environment.")

    captured_rqdata: Optional[str] = None

    async with AsyncSolvemoorClient(api_key=api_key) as client:
        async with async_playwright() as p:
            launch_kwargs = {"headless": True}
            if proxy_url:
                launch_kwargs["proxy"] = {"server": proxy_url}

            browser = await p.chromium.launch(**launch_kwargs)
            try:
                page = await browser.new_page()

                async def on_response(res) -> None:
                    nonlocal captured_rqdata
                    try:
                        if "application/json" not in res.headers.get("content-type", ""):
                            return
                        data = await res.json()
                        if isinstance(data, dict) and isinstance(data.get("rqdata"), str) and data["rqdata"]:
                            captured_rqdata = data["rqdata"]
                    except Exception:
                        return

                page.on("response", on_response)
                await page.goto(target_url, wait_until="domcontentloaded")
                user_agent = await page.evaluate("() => navigator.userAgent")

                if captured_rqdata and proxy_url:
                    task = PopularCaptchaEnterpriseTokenTask(
                        website_url=target_url,
                        website_key=website_key,
                        proxy=proxy_url,
                        rqdata=captured_rqdata,
                        user_agent=user_agent,
                    )
                elif proxy_url:
                    task = PopularCaptchaTokenTask(
                        website_url=target_url,
                        website_key=website_key,
                        proxy=proxy_url,
                        user_agent=user_agent,
                    )
                else:
                    task = PopularCaptchaTokenProxyLessTask(
                        website_url=target_url,
                        website_key=website_key,
                        user_agent=user_agent,
                    )

                try:
                    solved = await client.solve(task)
                except TaskFailedError as exc:
                    print(f"Solve failed cleanly (cost=0): code={exc.error_code} task_id={exc.task_id}")
                    raise SystemExit(1) from exc

                print(f"Solved task_id={solved.task_id} cost_decimal={solved.cost_decimal} elapsed={solved.elapsed_seconds:.2f}s")
                await page.evaluate(
                    """(token) => {
                        for (const el of document.querySelectorAll('textarea[name$="captcha-response"]')) {
                            el.value = token;
                        }
                    }""",
                    solved.solution.token,
                )
            except Exception as exc:
                print(redact_secrets(str(exc), [api_key, proxy_url, captured_rqdata]))
                raise
            finally:
                await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
