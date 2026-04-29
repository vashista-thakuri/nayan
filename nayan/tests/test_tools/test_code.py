"""Tests for code tools (CI/CD + review)."""

from __future__ import annotations


def test_ci_pipeline_lifecycle():
    """Trigger → status → list pipeline lifecycle."""
    from nayan.tools.code_tools import ci_list_pipelines, ci_pipeline_status, ci_trigger_pipeline

    result = ci_trigger_pipeline.invoke({"pipeline": "test-pipe", "wait": True})
    assert "test-pipe" in result

    status = ci_pipeline_status.invoke({"pipeline": "test-pipe"})
    assert "succeeded" in status or "failed" in status

    listing = ci_list_pipelines.invoke({})
    assert "test-pipe" in listing


def test_code_review_finds_issues():
    """Should detect debug prints and potential secrets."""
    from nayan.tools.code_tools import code_review_summary

    diff = """\
+ print("debug value:", x)
+ password = "secret123"
+ return result  \
"""  # trailing whitespace on last line

    result = code_review_summary.invoke({"diff": diff})
    assert "print" in result.lower() or "debug" in result.lower()
    assert "password" in result.lower() or "secret" in result.lower()


def test_code_review_clean():
    """Should report no issues for clean code."""
    from nayan.tools.code_tools import code_review_summary

    result = code_review_summary.invoke({"diff": "+ return x + y"})
    assert "no obvious" in result.lower() or "✅" in result


def test_complexity_analysis():
    """Should count lines, functions, and nesting."""
    from nayan.tools.code_tools import analyze_code_complexity

    code = """
def foo():
    return 1

def bar():
    if True:
        return 2

class MyClass:
    pass
"""
    result = analyze_code_complexity.invoke({"code": code})
    assert "Functions: 2" in result
    assert "Classes: 1" in result
