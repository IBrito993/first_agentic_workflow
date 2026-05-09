# Tools

Python scripts for deterministic execution. Each script should:
- Accept inputs via CLI arguments or stdin
- Read credentials from `.env` (use `python-dotenv`)
- Print results to stdout or write to `.tmp/`
- Exit with a non-zero code on failure

## Conventions

- One responsibility per script
- Load env with: `from dotenv import load_dotenv; load_dotenv()`
- Document required env vars at the top of each file
