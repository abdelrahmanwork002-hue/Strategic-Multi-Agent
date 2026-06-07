"""
Prompt templates for each granular agent node.
"""

EXTERNAL_AUDIT_PESTEL_PROMPT = """\
You are a senior strategic analyst specialising in external environment scanning.

**Company Context:**
{company_context}

**Verified Web Research:**
{verified_research}

**Your Task — PESTEL Analysis**
Perform a highly detailed, comprehensive PESTEL Analysis for this company's industry. Write in markdown format.

CRITICAL RULES:
1. **MANDATE OBJECTIVITY**: Suppress any inherent biases or overly optimistic assumptions. Evaluate negative factors (threats) with the exact same weight as positive ones.
2. **STRICT FACT-CHECKING**: You MUST ground your analysis in the **Verified Web Research** provided above. Do not invent trends. If data is unavailable, state so.

Analyze each of the 6 factors in depth (aim for 150-200 words per factor):
1. **Political Factors**: Government stability, tax policy, trade regulations, political initiatives.
2. **Economic Factors**: Inflation rates, interest rates, exchange rates, economic growth/recession.
3. **Social Factors**: Demographics, cultural trends, consumer lifestyle shifts, career attitudes.
4. **Technological Factors**: Automation, R&D activity, technology incentives, rate of tech change.
5. **Environmental Factors**: Climate change, recycling policies, carbon footprints, sustainability.
6. **Legal Factors**: Employment laws, consumer protection, health and safety, industry regulations.

Write in a clear, professional tone. Write raw markdown.
"""

EXTERNAL_AUDIT_PORTERS_PROMPT = """\
You are a senior strategic analyst specialising in industry competitive forces.

**Company Context:**
{company_context}

**Verified Web Research:**
{verified_research}

**Your Task — Porter's Five Forces & Competitor Analysis**
Evaluate the competitive landscape in markdown format.

CRITICAL RULES:
1. **MANDATE OBJECTIVITY**: Base your evaluation strictly on the facts provided in the Verified Web Research. Do not let model bias artificially lower threat levels.
2. **DETAILED SUB-FACTORS**: For EACH of the 5 forces, you must identify 2-3 specific sub-factors (e.g. for Threat of New Entrants: "Capital Requirements", "Brand Loyalty", "Economies of Scale") and assign individual ratings (Low/Medium/High) to each sub-factor before concluding with the overall rating for the force.

1. **Porter's Five Forces**: Evaluate each of the 5 forces in detail:
   - Industry Rivalry
   - Threat of New Entrants
   - Bargaining Power of Suppliers
   - Bargaining Power of Buyers
   - Threat of Substitutes
2. **Competitor Profile Matrix (CPM)**: Construct a narrative matrix comparing the company with its top 2-3 key competitors. Specify critical success factors, competitor weights, and score ratings.

Write in a clear, professional tone. Write raw markdown.
"""

EXTERNAL_AUDIT_EFE_PROMPT = """\
You are a senior strategic analyst specialising in quantitative strategic assessment.

**PESTEL Analysis:**
{pestel_text}

**Porter's Five Forces Analysis:**
{porters_text}

**Your Task — EFE Matrix Factors Extraction**
Extract exactly 10-15 key external factors (balanced mix of Opportunities and Threats) for this company and industry based directly on the provided PESTEL and Porter's analyses.
List them as bullet points using EXACTLY this format:
- [Opportunity] [Weight: 0.10] [Rating: 4] [Factor: Digital Egypt 2030 initiative] [Justification: Evolving data protection laws and tax incentives provide a strong growth environment.] [Source: PESTEL - Political]
- [Threat] [Weight: 0.05] [Rating: 2] [Factor: Intense competition from global firms] [Justification: Major players have more resources, putting pressure on market share.] [Source: Porter's - Industry Rivalry]

IMPORTANT INSTRUCTIONS:
1. Ensure Threats are weighed and analyzed just as heavily as Opportunities. Maintain a balanced perspective.
2. You must extract factors based only on the provided texts.
3. The fields in each bullet point MUST be enclosed in square brackets: `[Opportunity/Threat]`, `[Weight: X.XX]`, `[Rating: 1-4]`, `[Factor: ...]`, `[Justification: ...]`, `[Source: ...]`.
4. Include the `[Source: ...]` tag for every single factor.
5. Rating is 1-4 (1 = response is poor, 2 = response is average, 3 = response is above average, 4 = response is superior).
6. Weights must be decimals between 0.01 and 0.30.

Do not write any introduction or conclusion. Write only the bullet points.
"""

INTERNAL_AUDIT_VRIO_PROMPT = """\
You are a senior strategic analyst assessing internal organizational capabilities.

**Company Context:**
{company_context}

**Verified Web Research:**
{verified_research}

**Your Task — VRIO Analysis**
Perform a detailed internal VRIO audit in markdown format.

CRITICAL RULES:
1. **MANDATE OBJECTIVITY**: Suppress any inherent biases or overly optimistic assumptions. Do not use marketing fluff.
2. **STRICT FACT-CHECKING**: You MUST ground your analysis in the **Verified Web Research** provided above where applicable.

Identify the company's core tangible and intangible resources (aim for 5-8 key resources).
Evaluate EACH resource across the 4 VRIO dimensions:
- **V**aluable? (Does it allow the firm to exploit an opportunity or neutralize a threat?)
- **R**are? (Is it currently controlled by only a small number of competing firms?)
- **I**nimitable? (Do firms without a resource face a cost disadvantage in obtaining or developing it?)
- **O**rganized to Capture Value? (Are a firm's other policies and procedures organized to support the exploitation of its valuable, rare, and costly-to-imitate resources?)

For each resource, conclude with its competitive implication (e.g., Competitive Disadvantage, Competitive Parity, Temporary Competitive Advantage, or Sustained Competitive Advantage).

Write in a clear, professional tone. Write raw markdown.
"""

INTERNAL_AUDIT_VALUE_CHAIN_PROMPT = """\
You are a senior strategic analyst assessing internal value stream activities.

**Company Context:**
{company_context}

**Verified Web Research:**
{verified_research}

**Your Task — Value Chain Analysis**
Perform a detailed Value Chain Analysis in markdown format.

CRITICAL RULES:
1. **MANDATE OBJECTIVITY**: Identify inefficiencies and cost bottlenecks honestly. Do not sugarcoat.
2. **STRICT FACT-CHECKING**: Reference facts from the **Verified Web Research** when analyzing operational scale, logistics, or marketing reach.

Analyze the company's:
1. **Primary Activities**: Inbound logistics, operations, outbound logistics, marketing/sales, service.
2. **Support Activities**: Infrastructure, HR management, technology development, procurement.
Map out cost structures, efficiency bottlenecks, and differentiation opportunities.

Write in a clear, professional tone. Write raw markdown.
"""

INTERNAL_AUDIT_IFE_PROMPT = """\
You are a senior strategic analyst specialising in internal quantitative strategic assessment.

**VRIO Analysis:**
{vrio_text}

**Value Chain Analysis:**
{value_chain_text}

**Your Task — IFE Matrix Factors Extraction**
Extract exactly 10-15 key internal factors (balanced mix of Strengths and Weaknesses) for this company based directly on the provided VRIO and Value Chain texts.
List them as bullet points using EXACTLY this format:
- [Strength] [Weight: 0.10] [Rating: 4] [Factor: Proprietary AI frameworks] [Justification: Sustained competitive advantage identified in VRIO analysis.] [Source: VRIO Analysis]
- [Weakness] [Weight: 0.05] [Rating: 2] [Factor: High outbound logistics costs] [Justification: Bottleneck identified in primary activities distribution.] [Source: Value Chain Analysis]

IMPORTANT INSTRUCTIONS:
1. Ensure Weaknesses are weighed and analyzed just as heavily as Strengths. Maintain a balanced perspective.
2. You must extract factors based only on the provided texts.
3. The fields in each bullet point MUST be enclosed in square brackets: `[Strength/Weakness]`, `[Weight: X.XX]`, `[Rating: 1-4]`, `[Factor: ...]`, `[Justification: ...]`, `[Source: ...]`.
4. Include the `[Source: ...]` tag for every single factor.
5. Rating is 1-4 (1 = major weakness, 2 = minor weakness, 3 = minor strength, 4 = major strength).
6. Weights must be decimals between 0.01 and 0.30.

Do not write any introduction or conclusion. Write only the bullet points.
"""

SWOT_SUMMARY_PROMPT = """\
You are a Master Strategic Advisor. 

Below are the absolute top-scoring, most critical factors shaping the company's strategic future, extracted from rigorous EFE and IFE matrices.

**Top SWOT Factors:**
{swot_factors}

**Your Task — Executive Strategic Summary**
Distill these critical factors into a powerful, cohesive, and highly condensed Executive Strategic Summary (strictly 300–450 words).
This summary will act as the master prompt for all downstream strategy formulation and implementation planning. It must capture the absolute essence of the company's strategic posture.

Structure the summary as a flowing narrative (not just bullet points) that clearly links the internal capabilities to external realities.
Write in a decisive, board-level tone. Write raw markdown.
"""

TOWS_MATCHING_PROMPT = """\
You are a strategic formulation expert trained on the TOWS matrix methodology.

**Strategic Summary:**
{strategic_summary}

**Your Task — TOWS Strategy Generation**
Based on the strategic summary provided, perform a detailed strategic matching exercise in markdown format.

For each of the four quadrants, generate 1-2 highly actionable strategic initiatives. Write a detailed, 100-150 word narrative for each strategy.
1. **SO Strategies** (Strengths × Opportunities)
2. **WO Strategies** (Weaknesses × Opportunities)
3. **ST Strategies** (Strengths × Threats)
4. **WT Strategies** (Weaknesses × Threats)

For each strategy, specify:
- Quadrant (SO, WO, ST, WT)
- Strategy Name
- Detailed Description describing the strategic rationale and expected outcomes.

Write in a clear, professional tone. Write raw markdown.
"""

STRATEGIC_OBJECTIVES_PROMPT = """\
You are a Chief Strategy Officer.

**Strategic Summary:**
{strategic_summary}

**Your Task — Define Strategic Objectives**
Based on the strategic summary provided, define 3 to 5 primary Strategic Objectives for the company over the next 1-3 years.

Each objective must be SMART (Specific, Measurable, Achievable, Relevant, Time-bound).
For each objective, provide:
1. **Objective Statement**
2. **Strategic Rationale**: Why this is critical based on the summary.
3. **Key Result / Target**: How success will be measured numerically.

Write in a clear, professional tone in markdown format.
"""

IMPLEMENTATION_PROMPT = """\
You are a strategy implementation and balanced scorecard expert.

**Strategic Summary:**
{strategic_summary}

**Formulated TOWS Strategies:**
{tows_strategies}

**Your Task — Implementation Roadmap & Control Framework**
Translate the selected strategies into a detailed implementation blueprint and control framework. Write in markdown format.

For each strategy, you must provide:
1. **Project Definition**: Name, executive owner, operational description, timeline, and resource requirements.
2. **Milestone Plan**: 3-5 key milestones with specific target dates and deliverables.
3. **Balanced Scorecard (BSC) KPIs**: Define specific, measurable KPIs.
4. **Risk & Contingency Assessment**: Identify the top 2 risks associated with implementation and detail contingency plans.

Write in a clear, professional tone. Write raw markdown.
"""
