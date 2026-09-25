# ==============================================================================
# OmniAgent Memory Package Initializer
# Exports both Enterprise Persistent Memory (Phase 4) and Legacy ProjectMemory
# ==============================================================================
import uuid
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from core.memory.manager import (
    MemoryManager,
    memory_manager,
    MemoryItem,
    MemorySecurityException,
    VALID_CATEGORIES
)
from core.memory.embeddings import EmbeddingService, embedding_service
from core.memory.extractor import MemoryExtractor, memory_extractor

logger = logging.getLogger("OmniAgent.Memory")

# Legacy Compatibility Layer for existing tests & modules
class MemoryType:
    FACT = "fact"
    DECISION = "decision"
    PREFERENCE = "preference"
    CONSTRAINT = "constraint"
    ISSUE = "unresolved_issue"

class ProjectMemory:
    def __init__(self):
        self._store: List[Dict[str, Any]] = []

    def save_memory(
        self,
        content: str,
        memory_type: str = MemoryType.FACT,
        project_name: Optional[str] = None,
        confidence: float = 1.0,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        record = {
            "id": str(uuid.uuid4())[:8],
            "project_name": project_name or "General",
            "memory_type": memory_type,
            "content": content,
            "confidence": confidence,
            "metadata": metadata or {},
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        self._store.append(record)
        logger.info(f"Stored memory [{record['id']}] ({memory_type}) for project '{record['project_name']}': {content[:40]}...")
        return record

    def search_memories(
        self,
        query: Optional[str] = None,
        project_name: Optional[str] = None,
        memory_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        results = self._store
        if project_name:
            results = [m for m in results if m["project_name"].lower() == project_name.lower()]
        if memory_type:
            results = [m for m in results if m["memory_type"] == memory_type]
        if query:
            q_low = query.lower()
            results = [m for m in results if q_low in m["content"].lower()]
        return results

    def get_project_context(self, project_name: str) -> str:
        memories = self.search_memories(project_name=project_name)
        if not memories:
            return f"No documented memories for project {project_name}."

        lines = [f"### Project Context & Decisions: {project_name}"]
        for m in memories:
            lines.append(f"- **[{m['memory_type'].upper()}]**: {m['content']}")
        return "\n".join(lines)

project_memory = ProjectMemory()

__all__ = [
    "MemoryManager",
    "memory_manager",
    "MemoryItem",
    "MemorySecurityException",
    "VALID_CATEGORIES",
    "EmbeddingService",
    "embedding_service",
    "MemoryExtractor",
    "memory_extractor",
    "MemoryType",
    "ProjectMemory",
    "project_memory",
]
