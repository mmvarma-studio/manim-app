"""Pure rule-based, zero-AI NLP package supporting English & Telugu."""

from .extractor import ExtractedPrompt, extract_prompt_semantics
from .knowledge_loader import KnowledgeBase, get_knowledge_base
from .language import detect_language
from .normalizer import normalize_text
from .tokenizer import stem_en, stem_te, tokenize

__all__ = [
    "KnowledgeBase",
    "ExtractedPrompt",
    "detect_language",
    "extract_prompt_semantics",
    "get_knowledge_base",
    "normalize_text",
    "stem_en",
    "stem_te",
    "tokenize",
]
