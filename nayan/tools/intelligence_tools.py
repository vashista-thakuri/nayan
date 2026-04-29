"""Intelligence Engine tools — multi-model routing, benchmarking, and pipelines.

Route tasks to the optimal AI model based on speed, quality, cost, and privacy.
Supports Groq, Ollama, Together AI, and HuggingFace inference endpoints.
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Optional

from langchain_core.tools import tool

from nayan.config import get_settings
from nayan.observability.logging import get_logger

log = get_logger(__name__)

# ─── Model Registry ─────────────────────────────────────────────────────────

_MODEL_REGISTRY = {
    "groq": {
        "name": "Groq (LPU)",
        "use_case": "Fast, high-volume, low-stakes inference",
        "models": ["llama-3.1-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768"],
        "latency": "very_low",
        "cost": "low",
        "privacy": "cloud",
    },
    "ollama": {
        "name": "Ollama (Local)",
        "use_case": "Private/sensitive data, offline inference",
        "models": ["llama3.2", "mistral", "codellama", "phi3"],
        "latency": "medium",
        "cost": "free",
        "privacy": "local",
    },
    "together": {
        "name": "Together AI",
        "use_case": "Open-source models for complex tasks",
        "models": ["meta-llama/Llama-3-70b-chat-hf", "mistralai/Mixtral-8x22B-Instruct-v0.1"],
        "latency": "low",
        "cost": "medium",
        "privacy": "cloud",
    },
    "huggingface": {
        "name": "HuggingFace Inference",
        "use_case": "Specialized domain models",
        "models": ["codellama/CodeLlama-34b-Instruct-hf", "bigcode/starcoder2-15b"],
        "latency": "medium",
        "cost": "medium",
        "privacy": "cloud",
    },
}

# Track benchmark results
_benchmarks: list = []
_routing_history: list = []


@tool
def route_to_model(
    task: str,
    priority: str = "balanced",
    sensitive: bool = False,
    max_tokens: int = 2048,
) -> str:
    """Intelligently route a task to the optimal AI model.

    Analyzes the task complexity, privacy requirements, and priority to
    select the best model for speed, quality, and cost.

    Args:
        task: Description of the task to route.
        priority: Routing priority — "speed", "quality", "cost", or "balanced".
        sensitive: Whether the data is sensitive (routes to local models).
        max_tokens: Maximum tokens for the response (default 2048).
    """
    settings = get_settings()

    # Decision logic
    if sensitive:
        provider = "ollama"
        reason = "Sensitive data → routing to local Ollama model for privacy"
    elif priority == "speed":
        provider = "groq"
        reason = "Speed priority → routing to Groq LPU for lowest latency"
    elif priority == "quality":
        provider = "together"
        reason = "Quality priority → routing to Together AI for best open-source model"
    elif priority == "cost":
        provider = "ollama"
        reason = "Cost priority → routing to local Ollama (free)"
    else:
        # Balanced: estimate complexity
        word_count = len(task.split())
        if word_count < 20:
            provider = "groq"
            reason = "Simple task → Groq for fast response"
        elif any(kw in task.lower() for kw in ["code", "debug", "program", "function"]):
            provider = "together"
            reason = "Code task → Together AI (strong code models)"
        else:
            provider = "groq"
            reason = "General task → Groq for speed/quality balance"

    model_info = _MODEL_REGISTRY[provider]
    selected_model = model_info["models"][0]

    # Log routing decision
    _routing_history.append({
        "task": task[:100],
        "provider": provider,
        "model": selected_model,
        "priority": priority,
        "sensitive": sensitive,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })

    # Execute via the selected provider
    result = _execute_inference(provider, selected_model, task, max_tokens)

    output = f"🧭 Model Router Decision:\n"
    output += f"   Provider: {model_info['name']}\n"
    output += f"   Model: {selected_model}\n"
    output += f"   Reason: {reason}\n"
    output += f"   Latency class: {model_info['latency']}\n"
    output += f"   Privacy: {model_info['privacy']}\n"
    output += f"━{'━' * 40}\n"
    output += f"   Response:\n{result}"

    return output


def _execute_inference(provider: str, model: str, prompt: str, max_tokens: int) -> str:
    """Execute inference on the selected provider. Returns the response or error."""
    settings = get_settings()

    if provider == "ollama":
        try:
            url = f"{settings.ollama_base_url}/api/generate"
            payload = json.dumps({
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {"num_predict": max_tokens},
            }).encode()
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data.get("response", "No response generated.")
        except Exception as e:
            return f"[Ollama error: {e}]"

    elif provider == "groq":
        api_key = getattr(settings, "groq_api_key", None) or __import__("os").environ.get("GROQ_API_KEY")
        if not api_key:
            return "[Groq not configured — set GROQ_API_KEY. Falling back to description only.]"
        try:
            url = "https://api.groq.com/openai/v1/chat/completions"
            payload = json.dumps({
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
            }).encode()
            req = urllib.request.Request(url, data=payload, headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            })
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            return f"[Groq error: {e}]"

    elif provider == "together":
        api_key = getattr(settings, "together_api_key", None) or __import__("os").environ.get("TOGETHER_API_KEY")
        if not api_key:
            return "[Together AI not configured — set TOGETHER_API_KEY.]"
        try:
            url = "https://api.together.xyz/v1/chat/completions"
            payload = json.dumps({
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
            }).encode()
            req = urllib.request.Request(url, data=payload, headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            })
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            return f"[Together AI error: {e}]"

    elif provider == "huggingface":
        api_key = getattr(settings, "hf_api_key", None) or __import__("os").environ.get("HF_API_KEY")
        if not api_key:
            return "[HuggingFace not configured — set HF_API_KEY.]"
        try:
            url = f"https://api-inference.huggingface.co/models/{model}"
            payload = json.dumps({"inputs": prompt, "parameters": {"max_new_tokens": max_tokens}}).encode()
            req = urllib.request.Request(url, data=payload, headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            })
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, list) and data:
                return data[0].get("generated_text", str(data))
            return str(data)
        except Exception as e:
            return f"[HuggingFace error: {e}]"

    return "[Unknown provider]"


@tool
def benchmark_models(prompt: str, providers: str = "ollama,groq") -> str:
    """Benchmark multiple models on the same prompt for quality/speed/cost comparison.

    Runs the same task across selected providers and compares results.

    Args:
        prompt: The prompt to benchmark across models.
        providers: Comma-separated providers to test (e.g., "ollama,groq,together").
    """
    provider_list = [p.strip() for p in providers.split(",") if p.strip() in _MODEL_REGISTRY]
    if not provider_list:
        return "❌ No valid providers specified. Available: ollama, groq, together, huggingface"

    results = []
    for provider in provider_list:
        model = _MODEL_REGISTRY[provider]["models"][0]
        start = time.time()
        response = _execute_inference(provider, model, prompt, max_tokens=512)
        elapsed = time.time() - start

        results.append({
            "provider": provider,
            "model": model,
            "latency_ms": int(elapsed * 1000),
            "response_length": len(response),
            "response_preview": response[:150],
            "cost_tier": _MODEL_REGISTRY[provider]["cost"],
        })

    # Store benchmark
    _benchmarks.append({
        "prompt": prompt[:100],
        "results": results,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })

    output = f"⚡ Benchmark Results for: '{prompt[:60]}...'\n"
    output += "━" * 50 + "\n"
    for r in sorted(results, key=lambda x: x["latency_ms"]):
        output += f"\n  🏷️  {r['provider']} ({r['model']})\n"
        output += f"     ⏱️  Latency: {r['latency_ms']}ms\n"
        output += f"     📏 Response: {r['response_length']} chars\n"
        output += f"     💰 Cost tier: {r['cost_tier']}\n"
        output += f"     📝 Preview: {r['response_preview'][:100]}...\n"

    # Recommendation
    fastest = min(results, key=lambda x: x["latency_ms"])
    output += f"\n  🏆 Fastest: {fastest['provider']} ({fastest['latency_ms']}ms)"

    return output


@tool
def list_available_models() -> str:
    """List all available AI model providers and their configurations.

    Shows which providers are configured and ready to use.
    """
    import os
    settings = get_settings()

    output = "🤖 Intelligence Engine — Available Models\n"
    output += "━" * 50 + "\n"

    for key, info in _MODEL_REGISTRY.items():
        # Check configuration
        configured = False
        if key == "ollama":
            configured = bool(settings.ollama_base_url)
        elif key == "groq":
            configured = bool(os.environ.get("GROQ_API_KEY"))
        elif key == "together":
            configured = bool(os.environ.get("TOGETHER_API_KEY"))
        elif key == "huggingface":
            configured = bool(os.environ.get("HF_API_KEY"))

        status = "✅" if configured else "❌"
        output += f"\n  {status} {info['name']}\n"
        output += f"     Use case: {info['use_case']}\n"
        output += f"     Models: {', '.join(info['models'][:3])}\n"
        output += f"     Latency: {info['latency']} | Cost: {info['cost']} | Privacy: {info['privacy']}\n"

    return output


@tool
def model_routing_stats() -> str:
    """Show statistics on model routing decisions — which models are used most.

    Helps understand usage patterns and optimize model selection.
    """
    if not _routing_history:
        return "📊 No routing history yet. Use route_to_model to start."

    # Aggregate stats
    provider_counts = {}
    priority_counts = {}
    sensitive_count = 0

    for entry in _routing_history:
        p = entry["provider"]
        provider_counts[p] = provider_counts.get(p, 0) + 1
        pri = entry["priority"]
        priority_counts[pri] = priority_counts.get(pri, 0) + 1
        if entry["sensitive"]:
            sensitive_count += 1

    total = len(_routing_history)
    output = f"📊 Model Routing Statistics ({total} total requests)\n"
    output += "━" * 40 + "\n"
    output += "\n  Provider Distribution:\n"
    for p, count in sorted(provider_counts.items(), key=lambda x: -x[1]):
        pct = count / total * 100
        bar = "█" * int(pct / 5)
        output += f"    {p:12s}: {bar} {count} ({pct:.0f}%)\n"

    output += "\n  Priority Distribution:\n"
    for p, count in sorted(priority_counts.items(), key=lambda x: -x[1]):
        output += f"    {p:12s}: {count}\n"

    output += f"\n  🔒 Sensitive requests: {sensitive_count} ({sensitive_count/total*100:.0f}%)"

    if _benchmarks:
        output += f"\n  ⚡ Benchmarks run: {len(_benchmarks)}"

    return output


TOOLS = [
    route_to_model,
    benchmark_models,
    list_available_models,
    model_routing_stats,
]
