import os
import io
import json
import asyncio
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

import sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from langgraph.graph import StateGraph, END, START
from strategic_agent.state import StrategyState
from strategic_agent.research import research_node
from strategic_agent.nodes import (
    pestel_node, porters_node, efe_matrix_node,
    vrio_node, value_chain_node, ife_matrix_node,
    swot_builder_node, summary_node,
    tows_node, objectives_node, implementation_node,
    assembler_node
)

app = FastAPI(title="Strategic AI Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def build_graph():
    builder = StateGraph(StrategyState)
    builder.add_node("research", research_node)
    builder.add_node("pestel", pestel_node)
    builder.add_node("porters", porters_node)
    builder.add_node("efe_matrix", efe_matrix_node)
    builder.add_node("vrio", vrio_node)
    builder.add_node("value_chain", value_chain_node)
    builder.add_node("ife_matrix", ife_matrix_node)
    builder.add_node("swot_builder", swot_builder_node)
    builder.add_node("summary", summary_node)
    builder.add_node("tows", tows_node)
    builder.add_node("objectives", objectives_node)
    builder.add_node("implementation", implementation_node)
    builder.add_node("assembler", assembler_node)
    
    # Sequential execution is safer for local Ollama to avoid memory overload
    builder.add_edge(START, "research")
    builder.add_edge("research", "pestel")
    builder.add_edge("pestel", "porters")
    builder.add_edge("porters", "efe_matrix")
    builder.add_edge("efe_matrix", "vrio")
    builder.add_edge("vrio", "value_chain")
    builder.add_edge("value_chain", "ife_matrix")
    builder.add_edge("ife_matrix", "swot_builder")
    builder.add_edge("swot_builder", "summary")
    builder.add_edge("summary", "tows")
    builder.add_edge("tows", "objectives")
    builder.add_edge("objectives", "implementation")
    builder.add_edge("implementation", "assembler")
    builder.add_edge("assembler", END)
    
    return builder.compile()

graph = build_graph()

class GenerationRequest(BaseModel):
    company_name: str
    context_text: str
    enable_validation: bool = False

@app.post("/api/generate_stream")
async def generate_strategy_stream(request: Request):
    data = await request.json()
    company_name = data.get("company_name")
    context_text = data.get("context_text")
    enable_validation = data.get("enable_validation", False)
    
    if not company_name or not context_text:
        return {"error": "Company name and context are required."}

    async def event_generator():
        initial_state = {
            "company_name": company_name,
            "company_context": context_text,
            "enable_validation": enable_validation,
            "verified_research": "",
            "pestel_analysis": "",
            "porters_analysis": "",
            "efe_matrix": [],
            "vrio_analysis": "",
            "value_chain_analysis": "",
            "ife_matrix": [],
            "swot_matrix": {},
            "strategic_summary": "",
            "tows_strategies": [],
            "strategic_objectives": "",
            "action_plan": {},
            "source_registry": [],
            "output_files": {},
            "audit_validation_status": "PENDING",
            "tows_validation_status": "PENDING",
            "implementation_validation_status": "PENDING",
        }

        try:
            # Run graph and stream updates
            # astream yields (node_name, state_update)
            async for output in graph.astream(initial_state):
                for node_name, state_update in output.items():
                    # Check if a new output file was added
                    files = state_update.get("output_files", {})
                    
                    event_data = {
                        "node": node_name,
                        "status": "completed",
                        "files": files
                    }
                    
                    # Yield SSE formatted data
                    yield f"data: {json.dumps(event_data)}\n\n"
                    
            final_file = current_state.get("output_files", {}).get("final_strategic_plan", "")
            yield f"data: {json.dumps({'status': 'finished', 'final_file': final_file})}\n\n"
            
        except Exception as e:
            error_data = {"error": str(e)}
            yield f"data: {json.dumps(error_data)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.get("/api/download")
async def download_file(filepath: str):
    """Endpoint to serve the generated markdown files."""
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="File not found")
    filename = os.path.basename(filepath)
    return FileResponse(filepath, filename=filename, media_type='text/markdown')

app.mount("/static", StaticFiles(directory="public"), name="static")

@app.get("/")
async def serve_index():
    return FileResponse("public/index.html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("web_api:app", host="0.0.0.0", port=8000, reload=True)
