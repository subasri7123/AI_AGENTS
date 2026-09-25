# ==============================================================================
# OmniAgent Memory Extractor
# Synthesizes Conversational Signals into Structured Long-Term Memory
# ==============================================================================
import re
import logging
from typing import Dict, Any, List, Optional
from core.memory.manager import memory_manager

logger = logging.getLogger("OmniAgent.MemoryExtractor")

class MemoryExtractor:
    """
    Parses conversational utterances for explicit memory commands or latent
    engineering preferences and stores them into the appropriate memory category.
    """
    EXPLICIT_REMEMBER_PATTERNS = [
        r"(?:please\s+)?remember\s+(?:that\s+)?(.+)",
        r"(?:my\s+)?preference\s+is\s+(?:to\s+)?(.+)",
        r"note\s+down\s+(?:that\s+)?(.+)",
        r"always\s+(?:use|prefer)\s+(.+)",
    ]

    EXPLICIT_FORGET_PATTERNS = [
        r"(?:please\s+)?forget\s+(?:that\s+|about\s+)?(.+)",
        r"delete\s+memory\s+(\d+)",
        r"remove\s+preference\s+(.+)",
    ]

    async def process_user_input(
        self,
        text: str,
        agent_type: str = "general",
        project_name: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        # 1. Check for explicit "remember" intent
        for pat in self.EXPLICIT_REMEMBER_PATTERNS:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                fact = m.group(1).strip()
                category = "work" if agent_type == "work" else "user_profile"
                if project_name:
                    category = "project"

                stored = await memory_manager.store(
                    category=category,
                    content=fact,
                    key=fact[:40],
                    source="user_explicit",
                    project_name=project_name or ""
                )
                return {
                    "action": "remembered",
                    "memory": stored,
                    "response": f"🧠 Stored in long-term memory: '{fact}'"
                }

        # 2. Check for explicit "forget" intent
        for pat in self.EXPLICIT_FORGET_PATTERNS:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                target = m.group(1).strip()
                if target.isdigit():
                    mem_id = int(target)
                    deleted = await memory_manager.delete(mem_id)
                    if deleted:
                        return {
                            "action": "forgotten",
                            "memory_id": mem_id,
                            "response": f"🗑️ Deleted memory #{mem_id}."
                        }

        return None

memory_extractor = MemoryExtractor()
