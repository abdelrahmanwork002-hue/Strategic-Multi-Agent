# Strategic Multi-Agent System

A **LangGraph-based** strategic planning pipeline that implements **Fred David's Strategic Management Framework** as a stateful multi-agent graph.

Each stage of the framework — External Audit, Internal Audit, TOWS Matching, and Implementation & Control — is mapped to a specialised LLM agent node that reads from and writes to a single shared `StrategyState` object.

---

## Architecture

```
[START] ──┬──> External Audit Agent ──┐
          └──> Internal Audit Agent  ──┼──> TOWS Matching Agent ──> Implementation Agent ──> [END]
```

| Node | Fred David Stage | Output |
|---|---|---|
| `external_audit` | External Assessment (Ch. 3) | EFE Matrix |
| `internal_audit` | Internal Assessment (Ch. 4) | IFE Matrix |
| `formulate_strategy` | Strategy Generation (Ch. 6) | TOWS Strategies |
| `implement_and_control` | Implementation & Evaluation (Ch. 7–9) | Action Plan + KPIs |

- External and Internal audits run **in parallel** for speed.
- The TOWS node **waits** for both audits before executing (automatic fan-in).

---

## Project Structure

```
strategic_agent/
├── __init__.py      # Package metadata
├── config.py        # Environment variables & settings
├── state.py         # StrategyState TypedDict (shared backbone)
├── prompts.py       # All LLM prompt templates
├── nodes.py         # Agent node functions
├── graph.py         # LangGraph wiring & compilation
└── main.py          # CLI entry point
```

---

## Quick Start

### 1. Clone & install

```bash
git clone https://github.com/abdelrahmanwork002-hue/Strategic-Multi-Agent.git
cd Strategic-Multi-Agent
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env and set your OPENAI_API_KEY
```

### 3. Run

```bash
# Inline context
python -m strategic_agent.main "Tesla Inc. — electric vehicles, energy storage, solar panels. Publicly traded, competing globally."

# Or from a file
python -m strategic_agent.main --file company_brief.txt
```

---

## Configuration

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | — | Your OpenAI API key (required) |
| `MODEL_NAME` | `gpt-4o` | Model to use for all agents |
| `MODEL_TEMPERATURE` | `0.2` | LLM temperature (lower = more deterministic) |

---

## License

MIT