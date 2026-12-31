"""Run from repo root with python -m backend.launch [--rules-only] [--verify]."""
import argparse
import os
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument("--warmup", action="store_true", help="Preload local models before serving requests")
    profile.add_argument("--rules-only", action="store_true", help="Disable optional inference")
    parser.add_argument("--verify", action="store_true", help="Run core checks and replay, then exit")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT","8000")))
    args = parser.parse_args()
    if args.verify:
        # Run the test suite in its default profile including stubbed model failures.
        env = dict(os.environ, BRIEFREADY_RULES_ONLY="0")
        for command in (["-m","pytest","backend/tests","-q"],
                        ["eval/scope_replay.py","--pairs"], ["eval/approval_replay.py"]):
            subprocess.run([sys.executable, *command], check=True, env=env)
        return
    if args.rules_only:
        os.environ["BRIEFREADY_RULES_ONLY"]="1"
    if args.warmup:
        from backend.app.engine.pipeline import warmup_models

        ml, llm = warmup_models()
        print(f"Warmup MiniLM={ml} Ollama={llm}", flush=True)
        if not (ml and llm):
            print("Optional model unavailable. Rules and templates remain active.", flush=True)
    import uvicorn
    uvicorn.run("backend.app.main:app", host=args.host, port=args.port, access_log=False)


if __name__ == "__main__":
    main()
