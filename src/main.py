from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Literal
import json
import asyncio
import dotenv
from datetime import datetime
import uuid

from cangjie_service.agent import graph, backend_tools

dotenv.load_dotenv()

app = FastAPI(title="Cangjie AI Backend", version="0.1.0")

# CORS middleware for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ AG-UI Protocol Models ============

class Message(BaseModel):
    """Message model following AG-UI protocol"""
    role: Literal["user", "assistant", "system"]
    content: str
    id: Optional[str] = None
    timestamp: Optional[str] = None

class Tool(BaseModel):
    """Tool definition for AG-UI protocol"""
    name: str
    description: str
    parameters: Dict[str, Any] = Field(default_factory=dict)

class AgentRunRequest(BaseModel):
    """Request model for agent execution following AG-UI protocol"""
    messages: List[Message]
    tools: Optional[List[Tool]] = Field(default_factory=list)
    state: Optional[Dict[str, Any]] = Field(default_factory=dict)
    config: Optional[Dict[str, Any]] = Field(default_factory=dict)

class StreamEvent(BaseModel):
    """Stream event following AG-UI protocol"""
    event: Literal["RUN_STARTED", "TEXT_MESSAGE_CHUNK", "TOOL_CALL_CHUNK", "RUN_FINISHED", "RUN_ERROR"]
    data: Dict[str, Any]
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

# ============ API Endpoints ============

@app.get("/")
def health_check():
    """Health check endpoint"""
    return {"status": "ok", "message": "Cangjie backend is running"}

@app.get("/api/tools")
async def get_tools():
    """Get available tools"""
    tools = []
    for tool in backend_tools:
        tools.append({
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.args_schema.schema() if hasattr(tool, 'args_schema') else {}
        })
    return {"tools": tools}

@app.post("/api/agent/run")
async def agent_run(request: AgentRunRequest):
    """
    AG-UI compatible agent execution endpoint with streaming support
    
    This endpoint follows the AG-UI protocol for agent-UI communication:
    - Accepts messages, tools, and state
    - Returns streaming events (RUN_STARTED, TEXT_MESSAGE_CHUNK, TOOL_CALL_CHUNK, RUN_FINISHED, RUN_ERROR)
    - Supports real-time agent execution feedback
    """
    
    async def event_stream():
        run_id = str(uuid.uuid4())
        
        try:
            # Send RUN_STARTED event
            yield format_sse_event(StreamEvent(
                event="RUN_STARTED",
                data={
                    "run_id": run_id,
                    "timestamp": datetime.utcnow().isoformat()
                }
            ))
            
            # Convert AG-UI messages to LangChain format
            langchain_messages = []
            for msg in request.messages:
                if msg.role == "user":
                    from langchain_core.messages import HumanMessage
                    langchain_messages.append(HumanMessage(content=msg.content))
                elif msg.role == "assistant":
                    from langchain_core.messages import AIMessage
                    langchain_messages.append(AIMessage(content=msg.content))
                elif msg.role == "system":
                    from langchain_core.messages import SystemMessage
                    langchain_messages.append(SystemMessage(content=msg.content))
            
            # Prepare state for graph execution
            state = {
                "messages": langchain_messages,
                "proverbs": request.state.get("proverbs", []),
                "tools": []  # Frontend tools can be added here if needed
            }
            
            # Stream execution from LangGraph
            full_response = ""
            async for event in graph.astream(state, config=request.config or {}):
                # Handle different event types from LangGraph
                if "chat_node" in event:
                    messages = event["chat_node"].get("messages", [])
                    for message in messages:
                        if hasattr(message, "content") and message.content:
                            # Send text chunks
                            full_response += message.content
                            yield format_sse_event(StreamEvent(
                                event="TEXT_MESSAGE_CHUNK",
                                data={
                                    "run_id": run_id,
                                    "content": message.content,
                                    "role": "assistant"
                                }
                            ))
                        
                        # Handle tool calls
                        if hasattr(message, "tool_calls") and message.tool_calls:
                            for tool_call in message.tool_calls:
                                yield format_sse_event(StreamEvent(
                                    event="TOOL_CALL_CHUNK",
                                    data={
                                        "run_id": run_id,
                                        "tool_name": tool_call.get("name"),
                                        "tool_args": tool_call.get("args", {}),
                                        "tool_call_id": tool_call.get("id")
                                    }
                                ))
                
                elif "tool_node" in event:
                    # Tool execution results
                    messages = event["tool_node"].get("messages", [])
                    for message in messages:
                        if hasattr(message, "content"):
                            yield format_sse_event(StreamEvent(
                                event="TEXT_MESSAGE_CHUNK",
                                data={
                                    "run_id": run_id,
                                    "content": f"\n[Tool Result]: {message.content}\n",
                                    "role": "tool"
                                }
                            ))
                
                # Small delay to prevent overwhelming the client
                await asyncio.sleep(0.01)
            
            # Send RUN_FINISHED event
            yield format_sse_event(StreamEvent(
                event="RUN_FINISHED",
                data={
                    "run_id": run_id,
                    "timestamp": datetime.utcnow().isoformat(),
                    "full_response": full_response
                }
            ))
            
        except Exception as e:
            # Send RUN_ERROR event
            yield format_sse_event(StreamEvent(
                event="RUN_ERROR",
                data={
                    "run_id": run_id,
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                }
            ))
    
    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

@app.post("/api/agent/invoke")
async def agent_invoke(request: AgentRunRequest):
    """
    Non-streaming version of agent execution
    
    This endpoint provides a simple request-response pattern for cases
    where streaming is not required.
    """
    try:
        # Convert AG-UI messages to LangChain format
        langchain_messages = []
        for msg in request.messages:
            if msg.role == "user":
                from langchain_core.messages import HumanMessage
                langchain_messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                from langchain_core.messages import AIMessage
                langchain_messages.append(AIMessage(content=msg.content))
            elif msg.role == "system":
                from langchain_core.messages import SystemMessage
                langchain_messages.append(SystemMessage(content=msg.content))
        
        # Prepare state for graph execution
        state = {
            "messages": langchain_messages,
            "proverbs": request.state.get("proverbs", []),
            "tools": []
        }
        
        # Execute graph
        result = await graph.ainvoke(state, config=request.config or {})
        
        # Extract final response
        final_messages = result.get("messages", [])
        response_content = ""
        if final_messages:
            last_message = final_messages[-1]
            if hasattr(last_message, "content"):
                response_content = last_message.content
        
        return {
            "success": True,
            "response": {
                "role": "assistant",
                "content": response_content,
                "timestamp": datetime.utcnow().isoformat()
            },
            "state": {
                "proverbs": result.get("proverbs", [])
            }
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

# ============ Helper Functions ============

def format_sse_event(event: StreamEvent) -> str:
    """Format event as Server-Sent Event (SSE)"""
    return f"data: {event.model_dump_json()}\n\n"

