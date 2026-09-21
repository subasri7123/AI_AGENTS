# ==============================================================================
# OmniAgent Autonomous ReAct (Reasoning + Acting) Agent Engine
# ==============================================================================
import re
import json
import logging
from typing import Dict, Any, List, Optional
from core.tools.base import RiskLevel
from core.tools.registry import ToolRegistry, tool_registry
from core.approvals import approval_manager
from core.events import event_bus
from core.llm_adapter import LLMAdapter

logger = logging.getLogger("OmniAgent.ReAct")

class ReActAgent:
    """
    Autonomous ReAct execution loop providing:
    - Thought -> Action -> Observation cycles
    - Human-In-The-Loop gatekeeping for Level 3 (DESTRUCTIVE) tools
    - Event bus domain event emission on tool invocation
    - Iteration safeguards (max 5 loops)
    - Multi-provider fallback support
    """
    def __init__(self, registry: Optional[ToolRegistry] = None, max_iterations: int = 5):
        self.registry = registry or tool_registry
        self.max_iterations = max_iterations

    async def execute_step(
        self,
        prompt: str,
        user_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        trace = []
        iteration = 0
        current_prompt = prompt

        while iteration < self.max_iterations:
            iteration += 1
            logger.info(f"ReAct loop iteration {iteration}/{self.max_iterations}")

            # 1. Reason / Tool Selection
            decision = await self._decide_next_step(current_prompt, trace, context=context)
            trace.append({"iteration": iteration, "decision": decision})

            # If agent decides on a final answer or no tool is needed:
            if decision.get("type") == "final_answer":
                return {
                    "response": decision.get("content", ""),
                    "iterations": iteration,
                    "trace": trace,
                    "actions_taken": [t["decision"].get("tool_name") for t in trace if t["decision"].get("type") == "tool_call"]
                }

            # 2. Tool Invocation Step
            if decision.get("type") == "tool_call":
                tool_name = decision.get("tool_name")
                tool_params = decision.get("params", {})
                tool = self.registry.get(tool_name)

                if not tool:
                    obs = f"Error: Tool {tool_name} not found."
                    trace.append({"observation": obs})
                    current_prompt += f"\nObservation: {obs}"
                    continue

                # 3. Human-In-The-Loop (HITL) Gatekeeper
                if approval_manager.needs_approval(tool.risk_level):
                    req = approval_manager.create_request(
                        tool=tool,
                        params=tool_params,
                        reason=f"ReAct agent action: {decision.get('thought', 'Destructive operation')}"
                    )
                    await event_bus.emit(
                        "approval.requested",
                        payload={"request_id": req.id, "tool_name": tool.name, "risk_level": tool.risk_level},
                        user_id=user_id
                    )
                    hitl_msg = (
                        f"⚠️ **Action Blocked: Human-in-the-Loop Approval Required**\n\n"
                        f"• **Tool:** `{tool.name}` (Risk Level {tool.risk_level})\n"
                        f"• **Parameters:** `{tool_params}`\n"
                        f"• **Approval ID:** `{req.id}`\n\n"
                        f"Please approve or reject:\n"
                        f"👉 `/approve {req.id}`\n"
                        f"👉 `/reject {req.id}`"
                    )
                    return {
                        "response": hitl_msg,
                        "iterations": iteration,
                        "trace": trace,
                        "hitl_required": True,
                        "approval_id": req.id,
                        "actions_taken": []
                    }

                # 4. Safe Tool Execution
                tool_result = await tool.run(tool_params, context)
                await event_bus.emit(
                    f"tool.{tool.name}.executed",
                    payload={"tool_name": tool.name, "success": tool_result.success, "params": tool_params},
                    user_id=user_id
                )

                obs = f"Success: {tool_result.data}" if tool_result.success else f"Failed: {tool_result.error}"
                trace.append({"observation": obs})

                # Format human response directly if operation completed cleanly
                if tool_result.success:
                    return {
                        "response": f"✅ Completed `{tool.name}` successfully.\n{json.dumps(tool_result.data, indent=2)}",
                        "iterations": iteration,
                        "trace": trace,
                        "actions_taken": [tool.name]
                    }
                else:
                    current_prompt += f"\nObservation: {obs}"

        # Loop limit reached
        return {
            "response": "ReAct agent reached maximum iterations before completing the task.",
            "iterations": iteration,
            "trace": trace,
            "actions_taken": []
        }

    async def _decide_next_step(self, prompt: str, trace: List[Dict[str, Any]], context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Extracts tool calling decisions deterministically or via LLM prompt synthesis.
        """
        low = prompt.lower()

        # Destructive project delete intent check
        del_match = re.search(r"(?:delete|remove)\s+(?:work\s+)?project\s+(\d+)", low)
        if del_match:
            return {
                "type": "tool_call",
                "tool_name": "delete_project",
                "params": {"project_id": int(del_match.group(1))},
                "thought": "User explicitly requested deletion of project workspace"
            }

        # Create project intent check
        proj_match = re.search(r"(?:create|new)\s+(?:work\s+)?project\s+([A-Za-z0-9_\-]+)", prompt, re.IGNORECASE)
        if proj_match:
            return {
                "type": "tool_call",
                "tool_name": "create_project",
                "params": {"name": proj_match.group(1)},
                "thought": "User requested creation of a new project workspace"
            }

        # Create task intent check
        task_match = re.search(r"(?:add\s+task|remind\s+me\s+to|todo)\s*[:\-]?\s*(.+)", prompt, re.IGNORECASE)
        if task_match:
            return {
                "type": "tool_call",
                "tool_name": "create_task",
                "params": {"title": task_match.group(1).strip()},
                "thought": "User requested creating a new task item"
            }

        # Hydration log intent check
        water_match = re.search(r"(?:drank|log)\s+(\d+)\s*(?:ml)?\s*water", low)
        if water_match:
            return {
                "type": "tool_call",
                "tool_name": "log_hydration",
                "params": {"amount_ml": int(water_match.group(1))},
                "thought": "User logged hydration intake"
            }

        # Finance intent check
        spent_match = re.search(r"(?:spent|expense|paid)\s+(\d+(?:\.\d+)?)\s*(?:on|for)?\s*(.*)", low)
        if spent_match:
            return {
                "type": "tool_call",
                "tool_name": "record_finance",
                "params": {
                    "trans_type": "expense",
                    "amount": float(spent_match.group(1)),
                    "category": spent_match.group(2).strip() or "General"
                },
                "thought": "User recorded an expense"
            }

        # Intelligent conversational & domain routing via multi-agent cluster (Gemini)
        from core.registry import registry
        agent_res = await registry.dispatch(prompt, context=context)
        content = agent_res.get("response", "")
        if not content:
            content = f"I processed your request: {prompt}"

        return {
            "type": "final_answer",
            "content": content,
            "agent_id": agent_res.get("agent_id")
        }

react_agent = ReActAgent()
