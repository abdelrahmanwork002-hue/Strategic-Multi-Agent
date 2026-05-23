"""
Strategic Multi-Agent System
============================
A LangGraph-based strategic planning pipeline implementing Fred David's
Strategic Management framework. Maps each stage (External Audit, Internal Audit,
TOWS Matching, Implementation & Control) to a specialized LLM agent node that
reads from and writes to a single shared StrategyState object.
"""

__version__ = "0.1.0"
