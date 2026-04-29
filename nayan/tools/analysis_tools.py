"""Code analysis tools — heuristic review and complexity metrics.

No simulated CI/CD. These perform real static analysis on provided code.
"""

from __future__ import annotations

from langchain_core.tools import tool


@tool
def code_review_summary(diff: str) -> str:
    """Heuristic static review of a code snippet or unified diff.

    Scans for common issues: debug prints, potential secrets,
    trailing whitespace, broad exception handlers, TODO/FIXME markers.

    Args:
        diff: Git unified diff or code snippet to review.
    """
    findings = set()
    for line in diff.splitlines():
        stripped = line.strip()
        # Debug prints
        if stripped.startswith("+") and "print(" in line:
            findings.add("⚠️ Debug `print()` statement — use logging instead.")
        # Potential secrets
        for keyword in ("password", "secret", "api_key", "token"):
            if keyword in line.lower() and "=" in line:
                findings.add(f"🔒 Potential hardcoded credential reference: '{keyword}'.")
                break
        # Trailing whitespace
        if line.rstrip() != line.rstrip("\n"):
            findings.add("🧹 Trailing whitespace detected.")
        # Broad exception handling
        if "except Exception" in stripped or "except:" in stripped:
            findings.add("⚠️ Broad exception handler — catch specific exceptions.")
        # TODO/FIXME markers
        if "TODO" in line or "FIXME" in line or "HACK" in line:
            findings.add("📝 TODO/FIXME/HACK marker found — track or resolve.")

    if not findings:
        return "✅ No obvious issues found. Code looks clean (heuristic review)."
    return "Code Review Findings:\n" + "\n".join(f"- {f}" for f in sorted(findings))


@tool
def analyze_code_complexity(code: str) -> str:
    """Analyze basic code complexity metrics for a given snippet.

    Reports line counts, function/class counts, and max nesting depth.

    Args:
        code: Source code string to analyze.
    """
    lines = code.splitlines()
    total = len(lines)
    non_empty = sum(1 for l in lines if l.strip())
    comments = sum(1 for l in lines if l.strip().startswith("#") or l.strip().startswith("//"))
    funcs = sum(1 for l in lines if l.strip().startswith("def ") or l.strip().startswith("function "))
    classes = sum(1 for l in lines if l.strip().startswith("class "))
    max_indent = max(
        (len(l) - len(l.lstrip())) // 4 for l in lines if l.strip()
    ) if lines else 0

    complexity = "low" if max_indent <= 3 else "moderate" if max_indent <= 5 else "high"

    return (
        f"📊 Code Complexity Analysis:\n"
        f"- Lines: {total} total, {non_empty} non-empty, {comments} comments\n"
        f"- Structures: {funcs} functions, {classes} classes\n"
        f"- Max nesting: {max_indent} levels ({complexity} complexity)\n"
        f"- Comment ratio: {comments/max(non_empty,1)*100:.0f}%"
    )


TOOLS = [code_review_summary, analyze_code_complexity]
