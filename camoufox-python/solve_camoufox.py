import os

from camoufox.sync_api import Camoufox
from solvemoor import (
    PopularCaptchaTokenProxyLessTask,
    PopularCaptchaTokenTask,
    SolvemoorClient,
    TaskFailedError,
    redact_secrets,
)


def main() -> None:
    api_key = os.environ.get("SOLVEMOOR_API_KEY", "").strip()
    target_url = os.environ.get("TARGET_URL", "").strip()
    website_key = os.environ.get("TARGET_SITEKEY", "").strip()
    proxy_url = os.environ.get("PROXY_URL", "").strip()

    if not api_key or not target_url or not website_key:
        raise RuntimeError("Set SOLVEMOOR_API_KEY, TARGET_URL, and TARGET_SITEKEY in environment.")

    with SolvemoorClient(api_key=api_key) as client:
        browser_kwargs = {"headless": True}
        if proxy_url:
            browser_kwargs["proxy"] = {"server": proxy_url}

        with Camoufox(**browser_kwargs) as browser:
            page = browser.new_page()
            page.goto(target_url, wait_until="domcontentloaded")
            user_agent = page.evaluate("() => navigator.userAgent")

            if proxy_url:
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
                solved = client.solve(task)
            except TaskFailedError as exc:
                print(f"Solve failed cleanly (cost=0): code={exc.error_code} task_id={exc.task_id}")
                raise SystemExit(1) from exc
            except Exception as exc:
                print(redact_secrets(str(exc), [api_key, proxy_url]))
                raise

            print(f"Solved task_id={solved.task_id} cost_decimal={solved.cost_decimal}")
            page.evaluate(
                """(token) => {
                    for (const el of document.querySelectorAll('textarea[name$="captcha-response"]')) {
                        el.value = token;
                    }
                }""",
                solved.solution.token,
            )


if __name__ == "__main__":
    main()
