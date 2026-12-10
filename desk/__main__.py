"""Command-line interface (works without a browser, a GPU or an API key).

    python -m desk run      [--data mock] [--llm offline|gemini] [--light]
    python -m desk card     HDFCBANK [--lang en|hi] [--level simple|detailed] [--format text|json]
    python -m desk glossary [--lang en|hi]
    python -m desk shock    --text "..." --source-type social [--company INFY] [--source NAME] [--format json]
    python -m desk llm-check   (needs GEMINI_API_KEY: lists usable models and makes one tiny call)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

from desk import config
from desk.data.loader import DatasetError, load
from desk.explain.guardrails import DISCLAIMER, DISCLAIMER_HI, with_disclaimer
from desk.explain.i18n import GLOSSARY, pct
from desk.pipeline import Desk, card_for, write_outputs
from desk.validation import LANGS, LEVELS, SOURCE_TYPES, ValidationError, validate_live_item


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--data", default=config.default_dataset(),
                        help="dataset folder inside data/ (default: live snapshot, else mock)")
    common.add_argument("--llm", default=None, choices=["offline", "gemini"], help="default: DESK_LLM or offline")
    ap = argparse.ArgumentParser(prog="desk", description="Signal in the Noise: AI research desk (paper trading only).")
    sub = ap.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", parents=[common], help="run the full desk and write outputs/")
    run.add_argument("--light", action="store_true", help="skip the policy backtest (faster on slow machines)")

    card = sub.add_parser("card", parents=[common], help="print one company's research card")
    card.add_argument("company")
    card.add_argument("--lang", default="en", choices=LANGS)
    card.add_argument("--level", default="simple", choices=LEVELS)
    card.add_argument("--format", default="text", choices=["text", "json"])

    gl = sub.add_parser("glossary", help="plain-language glossary")
    gl.add_argument("--lang", default="en", choices=LANGS)

    sh = sub.add_parser("shock", parents=[common], help="add an item to the feed and show what changes")
    sh.add_argument("--text", required=True)
    sh.add_argument("--source-type", required=True, choices=SOURCE_TYPES)
    sh.add_argument("--company", default="")
    sh.add_argument("--source", default="cli")
    sh.add_argument("--format", default="text", choices=["text", "json"])
    sub.add_parser("llm-check", help="check the Gemini key and which configured models it can use")
    return ap


_SKIP = ("preview", "exp", "tts", "image", "audio", "live", "embedding", "thinking", "learnlm", "gemma")


def cmd_llm_check(provider=None) -> int:
    """Ask the API itself which models exist (docs and defaults go stale); never prints the key."""
    from desk.agents.llm import LLM, GeminiProvider, ProviderError
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if provider is None and not key:
        print("error: GEMINI_API_KEY is not set (put it in .env or the environment; never in code)", file=sys.stderr)
        return 2
    provider = provider or GeminiProvider(key)
    llm = LLM(provider, use_cache=False, max_calls=1)
    try:
        models = provider.list_models()
    except ProviderError as exc:
        print(f"error: could not list models: {exc} (403 usually means a wrong key)", file=sys.stderr)
        return 1
    stable = [m for m in models if not any(w in m for w in _SKIP)]
    print(f"key works: {len(models)} models available")
    ok = True
    for role, name in (("fast", llm.fast_model), ("smart", llm.smart_model)):
        found = name in models
        ok &= found
        print(f"  {role:5} model {name}: {'available' if found else 'NOT AVAILABLE'}")
    flash = [m for m in stable if "flash" in m]
    pro = [m for m in stable if "pro" in m]
    print(f"  stable flash models: {', '.join(flash) or 'none'}")
    print(f"  stable pro models:   {', '.join(pro) or 'none'}")
    if not ok:
        print("  fix: set GEMINI_FAST_MODEL / GEMINI_SMART_MODEL to names listed above "
              "(a missing smart model already falls back to the fast one)")
    reply = llm.json("Reply with JSON only.", 'Return {"ok": true}.', fallback=lambda: {"ok": False})
    print(f"test call to {llm.fast_model}: {'ok' if reply.get('ok') is True else 'FAILED ' + '; '.join(llm.errors)}")
    return 0 if reply.get("ok") is True else 1


def cmd_run(desk: Desk, light: bool) -> int:
    t0 = time.perf_counter()
    res = desk.run(policy_backtest=not light)
    write_outputs(res, desk.ds)
    bt = res.backtest
    print(f"dataset={desk.ds.name} T={desk.ds.as_of.date()} companies={len(desk.ds.company_ids)} llm={res.llm}")
    print(f"walk-forward Brier {bt['brier_model']} (coin flip 0.25, base rate {bt['brier_base_rate']}) "
          f"over {bt['n_forecasts']} forecasts")
    print(f"portfolio: {len(res.portfolio)} positions, cash {res.limits['cash']:.0%}; "
          f"facts cited: {len(res.store.facts)}; LLM calls {desk.llm.calls}, cache hits {desk.llm.cache_hits}")
    if desk.ds.skipped_lines:
        print(f"warning: skipped {desk.ds.skipped_lines} malformed line(s) in documents.jsonl")
    print(f"wrote outputs/ in {time.perf_counter() - t0:.1f}s")
    return 0


def cmd_card(desk: Desk, cid: str, lang: str, level: str, fmt: str) -> int:
    if cid not in desk.ds.sectors:
        print(f"error: company '{cid}' is not in this dataset", file=sys.stderr)
        return 2
    res = desk.run(companies=[cid], policy_backtest=False)
    if fmt == "json":
        v = res.verdicts[cid]
        print(json.dumps({"company_id": cid, "sector": desk.ds.sector_of(cid), "p_quant": v.p_quant,
                          "p_final": v.p_final, "probability_text": pct(v.p_final), "stance": v.stance,
                          "card_markdown": card_for(res, desk.ds, cid, lang, level),
                          "disclaimer": DISCLAIMER_HI if lang == "hi" else DISCLAIMER}, ensure_ascii=False, indent=1))
    else:
        print(with_disclaimer(card_for(res, desk.ds, cid, lang, level), hindi=lang == "hi"))
    return 0


def cmd_glossary(lang: str) -> int:
    for g in GLOSSARY:
        print(f"{g['term_' + lang]}: {g[lang]}")
    return 0


def cmd_shock(desk: Desk, args: argparse.Namespace) -> int:
    from desk.shock import simulate_shock
    try:
        item = validate_live_item(desk.ds, args.text, args.company, args.source, args.source_type)
    except ValidationError as exc:
        for p in exc.problems:
            print(f"error: {p}", file=sys.stderr)
        return 2
    base = desk.run(policy_backtest=False)
    out = simulate_shock(desk, base, item)
    summary = {"doc_id": out.doc.doc_id, "firewall_verdict": out.screening.verdict,
               "reasons": out.screening.reasons, "influenced_forecasts": out.influenced,
               "changes": out.changes.reset_index().to_dict(orient="records")}
    if args.format == "json":
        print(json.dumps(summary, indent=1, default=float))
    else:
        print(f"firewall verdict: {out.screening.verdict} ({'; '.join(out.screening.reasons)})")
        if not out.influenced:
            print("no forecast changed: the item was not allowed to influence the desk")
        else:
            print(f"{len(out.changes)} forecast(s) changed; largest moves:")
            print(out.changes.reindex(out.changes["change"].abs().sort_values(ascending=False).index).head(10)
                  .to_string())
    return 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # Hindi output on Windows consoles
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = _parser().parse_args(argv)
    config.load_env()
    if args.cmd == "glossary":
        return cmd_glossary(args.lang)
    if args.cmd == "llm-check":
        return cmd_llm_check()
    if args.llm:
        os.environ["DESK_LLM"] = args.llm
    try:
        desk = Desk(load(args.data))
    except (DatasetError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.cmd == "run":
        return cmd_run(desk, args.light)
    if args.cmd == "card":
        return cmd_card(desk, args.company, args.lang, args.level, args.format)
    return cmd_shock(desk, args)


if __name__ == "__main__":
    sys.exit(main())
