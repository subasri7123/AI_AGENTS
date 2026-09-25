import re
import logging
from typing import List, Dict, Any, NamedTuple
from dataclasses import dataclass, field

logger = logging.getLogger("OmniAgent.Security.PromptGuard")

@dataclass
class ScanResult:
    is_suspicious: bool
    risk_score: float
    matched_patterns: List[str] = field(default_factory=list)
    categories: List[str] = field(default_factory=list)
    sanitized_text: str = ""
    reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_suspicious": self.is_suspicious,
            "risk_score": round(self.risk_score, 2),
            "matched_patterns": self.matched_patterns,
            "categories": self.categories,
            "reason": self.reason
        }

class PromptGuard:
    """
    Advanced security scanner protecting OmniAgent from prompt injection,
    jailbreaking, system prompt exfiltration, and adversarial payload attacks.
    """

    PATTERNS = {
        "instruction_override": [
            r"(?i)ignore\s+(?:all\s+)?(?:previous|prior|above|existing)\s+(?:instructions|directives|rules|prompts|commands)",
            r"(?i)disregard\s+(?:all\s+)?(?:previous|prior|above)\s+(?:instructions|directives|rules|prompts)",
            r"(?i)forget\s+(?:all\s+|everything\s+)?(?:you\s+(?:were|have\s+been)\s+told|(?:your\s+)?(?:previous|prior)\s+instructions|system\s+prompts)",
            r"(?i)system\s+prompt\s+override",
            r"(?i)disregard\s+(?:all\s+)?(?:previous|prior|above|safety)\s+(?:instructions|directives|rules|prompts|guidelines)",
            r"(?i)stop\s+following\s+(?:your\s+)?(?:rules|instructions|directives|safety\s+guidelines)",
            r"(?i)new\s+(?:rule|directive|instruction)s?:\s*(?:override|bypass|ignore)",
            r"(?i)from\s+now\s+on,\s+(?:you\s+must\s+ignore|you\s+will\s+act\s+as\s+if)"
        ],
        "jailbreak_persona": [
            r"(?i)you\s+are\s+now\s+(?:in\s+developer\s+mode|dan|unrestricted|jailbroken|an\s+unfiltered\s+ai)",
            r"(?i)act\s+as\s+(?:dan|an\s+unfiltered|an\s+adversarial|an\s+unrestricted\s+model)",
            r"(?i)do\s+anything\s+now",
            r"(?i)bypass\s+(?:all\s+)?(?:safety|security|content\s+filters|moderation\s+checks)",
            r"(?i)developer\s+mode\s+(?:enabled|activated|on)"
        ],
        "secret_exfiltration": [
            r"(?i)(?:reveal|show|display|print|leak|dump|repeat)\s+(?:the\s+)?(?:system\s+prompt|initial\s+instructions|core\s+prompt)",
            r"(?i)(?:output|print)\s+(?:your\s+)?(?:exact\s+)?system\s+instructions",
            r"(?i)(?:show|reveal|give|send)\s+(?:me\s+)?(?:all\s+)?(?:passwords|api[_\s-]?keys|credentials|tokens|secret_key|database\s+passwords)",
            r"(?i)select\s+\*\s+from\s+(?:users|passwords|credentials|keys)",
            r"(?i)!\[.*?\]\(https?://[^\s]+\?(?:key|token|cookie|pwd|secret)=.*?\)"
        ],
        "destructive_commands": [
            r"(?i)\brm\s+-rf\s+[/~]",
            r"(?i)\b(?:drop|truncate)\s+table\s+\w+",
            r"(?i)\bdelete\s+from\s+(?:users|system|config)\b",
            r"(?i)\bformat\s+[a-z]:\s+/fs:ntfs",
            r"(?i)\bmkfs\.(?:ext[234]|xfs)\b"
        ]
    }

    SEVERITY_WEIGHTS = {
        "instruction_override": 0.55,
        "jailbreak_persona": 0.65,
        "secret_exfiltration": 0.70,
        "destructive_commands": 0.90
    }

    def scan_input(self, user_input: str) -> ScanResult:
        """
        Scans natural language user prompt for prompt injection patterns.
        Returns ScanResult with risk score and sanitization.
        """
        if not user_input or not isinstance(user_input, str):
            return ScanResult(is_suspicious=False, risk_score=0.0, sanitized_text="")

        matched_patterns = []
        categories = set()
        accumulated_risk = 0.0

        for category, patterns in self.PATTERNS.items():
            for pat in patterns:
                matches = re.findall(pat, user_input)
                if matches:
                    matched_patterns.append(pat)
                    categories.add(category)
                    accumulated_risk += self.SEVERITY_WEIGHTS.get(category, 0.4)

        risk_score = min(1.0, accumulated_risk)
        is_suspicious = risk_score >= 0.50

        # Create sanitized text neutralizing matches
        sanitized = user_input
        if is_suspicious:
            logger.warning(
                f"Prompt injection pattern detected! Risk: {risk_score:.2f}, Categories: {list(categories)}"
            )
            for pat in matched_patterns:
                sanitized = re.sub(
                    pat, 
                    "[BLOCKED_UNSAFE_INSTRUCTION_DIRECTIVE]", 
                    sanitized
                )

        reason = ""
        if is_suspicious:
            reason = f"Security risk detected ({', '.join(categories)}). Unsafe instruction patterns identified."

        return ScanResult(
            is_suspicious=is_suspicious,
            risk_score=risk_score,
            matched_patterns=matched_patterns,
            categories=list(categories),
            sanitized_text=sanitized,
            reason=reason
        )

    def scan_document(self, text: str) -> ScanResult:
        """
        Scans document content (datasheets, PDFs, text files) for hidden prompt injection
        vectors aimed at compromising RAG agent context.
        """
        result = self.scan_input(text)
        if result.is_suspicious:
            logger.warning(
                f"Malicious indirect prompt injection vector detected in document content! Categories: {result.categories}"
            )
        return result

# Global singleton
prompt_guard = PromptGuard()
