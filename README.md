# Solvemoor Playwright & Automation Examples

[![Claim $0.10 Test Credit](https://solvemoor.com/api/public/badge/GH_EX_TRIAL.svg)](https://solvemoor.com/go/GH_EX_TRIAL)

Runnable MIT reference integrations for the [Solvemoor PopularCaptcha Solving API](https://solvemoor.com/docs):

- **TypeScript + Playwright** (`playwright-ts/`) — intercepts fresh single-use `rqdata`, binds caller proxy, solves via [`@solvemoor/sdk`](https://www.npmjs.com/package/@solvemoor/sdk), handles `TaskFailedError` (`cost: 0`).
- **Python + Playwright** (`playwright-python/`) — async Playwright integration with [`solvemoor`](https://pypi.org/project/solvemoor/) (`AsyncSolvemoorClient`).
- **Python + Camoufox** (`camoufox-python/`) — anti-detect Firefox automation paired with Solvemoor proxy-bound solving.
- **n8n Workflow Template** (`n8n-workflow/`) — ready-to-import JSON workflow using [`n8n-nodes-solvemoor`](https://github.com/Solvemoor/n8n-nodes-solvemoor).

## Key API Guarantees

- **Strict scope:** Only the 6 `PopularCaptcha*` task types (`PopularCaptchaToken`, `PopularCaptchaTokenProxyLess`, `PopularCaptchaInvisibleToken`, `PopularCaptchaInvisibleTokenProxyLess`, `PopularCaptchaEnterpriseToken`, `PopularCaptchaEnterpriseInvisibleToken`).
- **Escrow billing (`$0` on failure):** Failed or expired tasks return `errorId: 1, status: "failed", cost: 0` and release held balance automatically.
- **Zero-log secrets:** Never log `SOLVEMOOR_API_KEY`, proxy credentials, `rqdata`, or solved tokens.
- **Live pricing & crypto deposits:** See live rates at `GET https://api.solvemoor.com/api/public/prices` (OxaPay crypto deposits from `$1`, `0%` platform fee).

## Quick Setup

```bash
cp .env.example .env
# Fill SOLVEMOOR_API_KEY, TARGET_URL, TARGET_SITEKEY, and optional PROXY_URL
```

## AI-Ready Documentation
- Docs MCP (`https://solvemoor.com/mcp`): `claude mcp add --transport http solvemoor-docs https://solvemoor.com/mcp`
- LLM Index: `https://solvemoor.com/llms.txt`
- Status: `https://status.solvemoor.com`

## License
MIT
