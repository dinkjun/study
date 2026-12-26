#!/usr/bin/env python3
"""
re-mod-study deterministic helper:
1. locate:     Find exact 1-indexed physical line numbers for code snippets (zero LLM mental counting).
2. dump-lines: Print numbered source lines for a specific range.
3. check:      Validate HTML companion file for Antigravity iframe sandbox safety + 100% source line accuracy.
4. reanchor:   Automatically refresh { line: N, code: '...' } line numbers after user adds inline comments in VS Code.
"""
import argparse
import json
import re
import sys
from pathlib import Path


def read_source_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def cmd_locate(args: argparse.Namespace) -> int:
    lines = read_source_lines(Path(args.source))
    rc = 0
    for q in args.snippets:
        q_norm = q.strip()
        hits = [idx + 1 for idx, line in enumerate(lines) if q_norm in line]
        if not hits:
            print(f"[MISS] {q_norm!r} -> NOT FOUND")
            rc = 1
        else:
            preview = lines[hits[0] - 1].strip()[:90]
            print(f"[HIT]  lines={hits} | {q_norm!r} -> L{hits[0]}: {preview}")
    return rc


def cmd_dump(args: argparse.Namespace) -> int:
    lines = read_source_lines(Path(args.source))
    start = max(1, args.start)
    end = min(len(lines), args.end)
    for ln in range(start, end + 1):
        print(f"{ln:5d}: {lines[ln - 1]}")
    return 0


def unescape_js_single(s: str) -> str:
    return s.replace("\\'", "'").replace("\\\\", "\\").strip()


def cmd_check(args: argparse.Namespace) -> int:
    html_path = Path(args.html)
    html = html_path.read_text(encoding="utf-8")
    errors: list[str] = []

    # 1. Check allowlisted Tailwind script & forbidden external CDNs
    for m in re.finditer(r'<script[^>]+src=["\']([^"\']+)["\']', html, flags=re.I):
        src = m.group(1)
        if src != "https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js":
            errors.append(f"Disallowed external script CDN (blocked by CSP): {src}")

    # 2. Check :root CSS override ban
    for style_m in re.finditer(r"<style[^>]*>([\s\S]*?)</style>", html, flags=re.I):
        if ":root" in style_m.group(1):
            errors.append("Found ':root' inside <style> (violates generative_ui host theme rule).")

    # 3. Check scrollIntoView ban (causes outer viewport jump)
    if ".scrollIntoView(" in html:
        errors.append("Found '.scrollIntoView(' (causes outer viewport jump; use container-local scrollTo).")

    # 4. Check bare localStorage/sessionStorage outside try-catch
    for sc_m in re.finditer(r"<script[^>]*>([\s\S]*?)</script>", html, flags=re.I):
        body = sc_m.group(1)
        for storage_kw in ("localStorage", "sessionStorage"):
            for hit in re.finditer(rf"\b{storage_kw}\b", body):
                window_around = body[max(0, hit.start() - 140) : min(len(body), hit.end() + 140)]
                # Allow inside comments or inside try { ... } catch wrapper
                line_start = body.rfind("\n", 0, hit.start()) + 1
                line_prefix = body[line_start : hit.start()].lstrip()
                if line_prefix.startswith("//") or line_prefix.startswith("*"):
                    continue
                if "try" not in window_around or "catch" not in window_around:
                    errors.append(
                        f"Unguarded '{storage_kw}' detected (throws SecurityError in sandboxed iframe): "
                        f"...{body[max(0, hit.start()-30):hit.end()+30].strip()}..."
                    )

    # 5. Optional physical source line check (supports both JS { line: N, code: '...' } and JSON {"line": N, "code": "..."})
    checked_anchors = 0
    if args.source:
        src_lines = read_source_lines(Path(args.source))
        pairs_single = [
            (int(ln_s), unescape_js_single(raw_code))
            for ln_s, raw_code in re.findall(r"\{\s*line:\s*(\d+),\s*code:\s*'((?:\\'|[^'])*)'", html)
        ]
        pairs_json = [
            (int(m.group(1)), json.loads('"' + m.group(2) + '"').strip())
            for m in re.finditer(r'"line"\s*:\s*(\d+)\s*,\s*"code"\s*:\s*"((?:\\.|[^"\\])*)"', html)
        ]
        for ln, snippet in (pairs_single + pairs_json):
            checked_anchors += 1
            if ln < 1 or ln > len(src_lines):
                errors.append(f"Line out of range L{ln} (file has {len(src_lines)} lines): {snippet}")
                continue
            disk_line = src_lines[ln - 1].strip()
            # Normalize accidental inline whitespace edits when checking identifier prefix
            norm_disk = re.sub(r"\s+", "", disk_line)
            norm_snip = re.sub(r"\s+", "", snippet)
            if snippet not in disk_line and norm_snip not in norm_disk:
                errors.append(
                    f"Line drift at L{ln}:\n    HTML expects: {snippet}\n    Source has  : {disk_line}"
                )

    if errors:
        print(f"[FAIL] {html_path.name} failed {len(errors)} check(s):")
        for e in errors:
            print(f"  - {e}")
        return 1

    msg = f"[PASS] {html_path.name}: sandbox-safe, theme-safe, zero scrollIntoView"
    if args.source:
        msg += f", and all {checked_anchors} source anchors matched 100%!"
    print(msg)
    return 0


def cmd_reanchor(args: argparse.Namespace) -> int:
    html_path = Path(args.html)
    src_lines = read_source_lines(Path(args.source))
    html = html_path.read_text(encoding="utf-8")
    updated = 0

    def repl(match: re.Match) -> str:
        nonlocal updated
        old_ln = int(match.group(1))
        raw_code = match.group(2)
        snippet = unescape_js_single(raw_code)
        candidates = [i + 1 for i, l in enumerate(src_lines) if snippet in l.strip()]
        if not candidates:
            print(f"[WARN] Could not relocate snippet (keeping L{old_ln}): {snippet}")
            return match.group(0)
        best_ln = min(candidates, key=lambda x: abs(x - old_ln))
        if best_ln != old_ln:
            updated += 1
            print(f"[REANCHOR] L{old_ln} -> L{best_ln}: {snippet[:60]}")
        return f"{{ line: {best_ln}, code: '{raw_code}'"

    new_html = re.sub(r"\{\s*line:\s*(\d+),\s*code:\s*'((?:\\'|[^'])*)'", repl, html)
    if updated > 0:
        html_path.write_text(new_html, encoding="utf-8")
    print(f"[DONE] Updated {updated} anchor(s) in {html_path.name}.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="re-mod-study anchor & HTML sandbox verifier")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_loc = sub.add_parser("locate", help="Find exact 1-indexed line numbers for code snippets")
    p_loc.add_argument("source")
    p_loc.add_argument("snippets", nargs="+")
    p_loc.set_defaults(func=cmd_locate)

    p_dump = sub.add_parser("dump-lines", help="Print numbered source lines")
    p_dump.add_argument("source")
    p_dump.add_argument("--start", type=int, default=1)
    p_dump.add_argument("--end", type=int, default=200)
    p_dump.set_defaults(func=cmd_dump)

    p_chk = sub.add_parser("check", help="Verify HTML sandbox safety and optional source line accuracy")
    p_chk.add_argument("html")
    p_chk.add_argument("--source", default=None)
    p_chk.set_defaults(func=cmd_check)

    p_re = sub.add_parser("reanchor", help="Re-align HTML line anchors after inline source edits")
    p_re.add_argument("html")
    p_re.add_argument("--source", required=True)
    p_re.set_defaults(func=cmd_reanchor)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
