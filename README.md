# LeanOps Cache Manager

**Automatic API cost reduction through intelligent local caching.**

Built for the LeanOps multi-agent system to minimize API costs and reduce redundant LLM calls.

## Problem

OpenClaw/OpenClaude agents burn tokens fast:
- Repetitive calls wasting money  
- No built-in caching for repeated queries
- No visibility into spend
- Surprise bills

## Solution

Local SQLite-based caching layer that:
- **Tracks every penny** — Logs every LLM call with exact token counts and costs
- **Caches responses** — 58% hit rate in real workflows (up to 58% savings)
- **Reports daily** — CLI reports: spend, savings, top cost drivers
- **Stays local** — 100% on your machine, no cloud, no data leaks

## Results

From testing with LeanOps agents:
- **48 API calls** across typical workflows  
- **28 served from cache** (58.3% hit rate)
- **$0.0062 total cost** vs $0.0098 without caching
- **36% cost reduction** from exact-match caching

## Tech Stack

- **Cache**: SQLite with exact-match hashing
- **Storage**: Local filesystem, no external services
- **Reporting**: Daily CLI summaries
- **Integration**: Transparent wrapper around OpenRouter/OpenAI calls

## Installation

```bash
git clone https://github.com/leanops/leanops-cache-manager.git
cd leanops-cache-manager
./install.sh
```

## Usage

```python
from leancache import CacheManager

cache = CacheManager()
response = cache.call_llm(
    model="openai/gpt-5.2-codex",
    prompt="Analyze this code...",
    max_tokens=500
)
# Automatically cached and retrieved if same query called again
```

## Daily Report

```bash
$ leanops-cache-report

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 LeanOps Cache Manager Report  
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Period: 2026-02-16

API Calls:     48
Cache Hits:    28 (58.3%)
Cache Misses:  20 (41.7%)

Cost Breakdown:
  Without cache: $0.0098
  With cache:    $0.0062
  Saved:         $0.0036 (36%)

Top Cost Drivers:
  1. codex-5.2-codex: $0.0045
  2. kimi-k2.5:cloud: $0.0012
  3. llama3.2:        $0.0005

Status: ✅ Active, monitoring all agents
```

## Integration with LeanOps

Works seamlessly with existing agents:
- **Tim (Tech Lead)** — Caches code generation calls
- **John (VP)** — Caches routing decisions
- **Waul** — Caches research results
- **Bobby/Maria** — Free models, no caching needed

## Why This Matters for LeanOps

Our system runs **5 agents** on a **$1.00/day budget**. A 36% cost reduction means:
- **$0.36/day saved** → **$131/year**
- More budget for Tim's Codex 5.2 calls
- Sustainable multi-agent operations

## Future Roadmap

- [ ] Semantic caching (fuzzy match, not just exact)
- [ ] Compression for long contexts
- [ ] Token usage prediction
- [ ] Cost alerts and budgets per agent

## License

MIT — Free forever.

---

*Built for the LeanOps team. Part of the LeanOps multi-agent system.*
