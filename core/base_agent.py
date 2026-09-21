from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional

class BaseAgent(ABC):
    def __init__(self, agent_id: str, name: str, description: str, icon: str = "bot"):
        self.agent_id = agent_id
        self.name = name
        self.description = description
        self.icon = icon
        self.status = "active"
        self.tools: Dict[str, Any] = {}

    @abstractmethod
    async def handle_message(self, user_message: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Process an incoming message from the user, execute tools if necessary,
        and return a response dictionary:
        {
            "response": str,
            "actions_taken": list,
            "agent_id": str,
            "metadata": dict
        }
        """
        pass

    def get_info(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "description": self.description,
            "icon": self.icon,
            "status": self.status,
            "tools_count": len(self.tools),
            "tools": list(self.tools.keys())
        }
