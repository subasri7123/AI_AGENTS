import logging
import re
from typing import Dict, List, Optional, Any
from core.base_agent import BaseAgent

logger = logging.getLogger("OmniAgent.Registry")

WORK_KEYWORDS = [
    "pcb", "firmware", "datasheet", "schematic", "esp32", "stm32", "pic", "mcu",
    "microcontroller", "pinout", "i2c", "spi", "uart", "can bus", "hardware",
    "kicad", "circuit", "trace", "resistor", "capacitor", "freertos", "adc", "dac",
    "ina219", "max31865", "ch340", "work project", "embedded", "work status", "work summary", "engineering"
]

class AgentRegistry:
    def __init__(self):
        self._agents: Dict[str, BaseAgent] = {}
        self._default_agent_id: str = "personal_agent"

    def _ensure_default_agents(self):
        if not self._agents:
            try:
                from agents.personal_agent import PersonalAgent
                from agents.work_agent import WorkAgent
                self.register(PersonalAgent())
                self.register(WorkAgent())
            except Exception as e:
                logger.warning(f"Could not lazy-load default agents: {e}")

    def register(self, agent: BaseAgent):
        self._agents[agent.agent_id] = agent
        logger.info(f"Registered agent: {agent.name} [{agent.agent_id}]")

    def get_agent(self, agent_id: str) -> Optional[BaseAgent]:
        self._ensure_default_agents()
        return self._agents.get(agent_id)

    def get_default_agent(self) -> Optional[BaseAgent]:
        self._ensure_default_agents()
        if self._default_agent_id in self._agents:
            return self._agents[self._default_agent_id]
        if self._agents:
            return next(iter(self._agents.values()))
        return None

    def list_agents(self) -> List[Dict[str, Any]]:
        self._ensure_default_agents()
        return [agent.get_info() for agent in self._agents.values()]

    def determine_best_agent(self, message: str) -> BaseAgent:
        self._ensure_default_agents()
        low = message.lower()
        if any(w in low for w in WORK_KEYWORDS):
            if "work_agent" in self._agents:
                return self._agents["work_agent"]
        return self.get_default_agent()

    async def dispatch(self, user_message: str, agent_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        target = None
        if agent_id and agent_id in self._agents:
            target = self._agents[agent_id]
        else:
            target = self.determine_best_agent(user_message)

        if not target:
            return {
                "response": "No active agent found to handle your request.",
                "actions_taken": [],
                "agent_id": "none"
            }
        return await target.handle_message(user_message, context)

registry = AgentRegistry()
