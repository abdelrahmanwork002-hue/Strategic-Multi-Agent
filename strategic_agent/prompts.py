"""
Prompt templates for each agent node.

Keeping prompts in their own module makes them easy to iterate on
without touching business logic.
"""

EXTERNAL_AUDIT_PROMPT = """\
You are a senior strategic analyst specialising in external environment scanning.

**Company Context:**
{company_context}

**Your Task — External Factor Evaluation (EFE)**
1. Conduct a PESTEL analysis (Political, Economic, Social, Technological,
   Environmental, Legal) for this company's industry.
2. Apply Porter's Five Forces to identify competitive dynamics.
3. From steps 1–2, extract the **top 10 external factors** — a mix of
   Opportunities and Threats.
4. For each factor assign:
   - `type`: "Opportunity" or "Threat"
   - `weight`: a decimal (0.0–1.0) reflecting relative importance
     (all weights must sum to 1.0)
   - `rating`: 1–4 (1 = poor response, 4 = superior response)

Return your answer as a JSON array of objects.  Each object must have the keys:
  `factor`, `type`, `weight`, `rating`.

**Example element:**
{{"factor": "Growing demand for renewable energy", "type": "Opportunity", "weight": 0.12, "rating": 3}}
"""

INTERNAL_AUDIT_PROMPT = """\
You are a senior strategic analyst specialising in internal capability assessment.

**Company Context:**
{company_context}

**Your Task — Internal Factor Evaluation (IFE)**
1. Evaluate the company's resources using the Resource-Based View (RBV):
   tangible assets, intangible assets, and organisational capabilities.
2. Map the company's Value Chain (primary & support activities) to find
   efficiency gaps and cost advantages.
3. From steps 1–2, extract the **top 10 internal factors** — a mix of
   Strengths and Weaknesses.
4. For each factor assign:
   - `type`: "Strength" or "Weakness"
   - `weight`: a decimal (0.0–1.0) reflecting relative importance
     (all weights must sum to 1.0)
   - `rating`: 1–4 (1 = major weakness, 4 = major strength)

Return your answer as a JSON array of objects.  Each object must have the keys:
  `factor`, `type`, `weight`, `rating`.

**Example element:**
{{"factor": "Proprietary supply-chain technology", "type": "Strength", "weight": 0.15, "rating": 4}}
"""

TOWS_MATCHING_PROMPT = """\
You are a strategic formulation expert trained on the TOWS matrix methodology.

**Internal Factors (IFE Matrix):**
{ife_matrix}

**External Factors (EFE Matrix):**
{efe_matrix}

**Your Task — TOWS Strategy Generation**
For each quadrant, generate 2–3 actionable strategic options:

1. **SO Strategies** (Strengths × Opportunities): Use strengths to exploit opportunities.
2. **WO Strategies** (Weaknesses × Opportunities): Overcome weaknesses by leveraging opportunities.
3. **ST Strategies** (Strengths × Threats): Use strengths to avoid or mitigate threats.
4. **WT Strategies** (Weaknesses × Threats): Defensive strategies to minimise weaknesses and avoid threats.

For each strategy, specify:
- The **quadrant** (SO / WO / ST / WT)
- The **strategy name** (short label)
- A **description** (2–3 sentences explaining the strategic rationale)
- The **internal factor(s)** and **external factor(s)** it matches

Return your answer as a well-structured list. Number each strategy.
"""

IMPLEMENTATION_PROMPT = """\
You are a strategy implementation and balanced scorecard expert.

**TOWS Strategies to implement:**
{tows_strategies}

**Your Task — Implementation Roadmap & Control Framework**

For each strategy, produce:

1. **Project Definition**
   - Project name, owner, and short description.
   - Estimated timeline (quarters or months).
   - Resource requirements and estimated budget range.

2. **Milestone Plan**
   - 3–5 key milestones with target dates.

3. **Balanced Scorecard KPIs** (at least one KPI per perspective):
   - Financial perspective
   - Customer perspective
   - Internal process perspective
   - Learning & growth perspective

4. **Risk & Contingency**
   - Top 2 risks per project and mitigation actions.

Return a structured report grouped by strategy.
"""
