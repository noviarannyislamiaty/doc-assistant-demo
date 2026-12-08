"""Document assistant: grounded answers with citations, human hand-off and an audit log."""

from .core import DocumentAssistant, Result
from .ingest import Chunk, load_documents

__all__ = ["Chunk", "DocumentAssistant", "Result", "load_documents"]
__version__ = "0.1.0"
