# ==============================================================================
# OmniAgent Structured Logging & Correlation ID Infrastructure
# ==============================================================================
import logging
import json
import contextvars
from datetime import datetime, timezone
from typing import Optional, Any, Dict

correlation_id_ctx: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("correlation_id", default=None)

class StructuredJsonFormatter(logging.Formatter):
    """
    JSON log formatter with ISO timestamps, log levels, logger name,
    correlation IDs, and arbitrary structured context.
    """
    def format(self, record: logging.LogRecord) -> str:
        log_obj: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        
        cid = correlation_id_ctx.get() or getattr(record, "correlation_id", None)
        if cid:
            log_obj["correlation_id"] = cid

        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)

        # Extra attributes
        if hasattr(record, "extra") and isinstance(record.extra, dict):
            log_obj.update(record.extra)

        return json.dumps(log_obj)

def configure_logging(level: int = logging.INFO, json_format: bool = False):
    """Configures root logger with clean formatting or JSON formatting."""
    root = logging.getLogger()
    root.setLevel(level)

    # Remove existing handlers to avoid duplicates
    for handler in list(root.handlers):
        root.removeHandler(handler)

    handler = logging.StreamHandler()
    if json_format:
        handler.setFormatter(StructuredJsonFormatter())
    else:
        fmt = "%(asctime)s [%(levelname)s] %(name)s [cid:%(correlation_id)s]: %(message)s"
        
        class ContextFilter(logging.Filter):
            def filter(self, record):
                record.correlation_id = correlation_id_ctx.get() or "-"
                return True

        handler.addFilter(ContextFilter())
        handler.setFormatter(logging.Formatter(fmt))

    root.addHandler(handler)

def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
