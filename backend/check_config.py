#!/usr/bin/env python3
"""Check that the backend is ready to start: packages, settings, LLM provider."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

PACKAGES = {
    "fastapi": "fastapi",
    "uvicorn": "uvicorn",
    "multipart": "python-multipart",
    "pydantic_settings": "pydantic-settings",
    "loguru": "loguru",
    "httpx": "httpx",
    "sentence_transformers": "sentence-transformers",
    "chromadb": "chromadb",
    "pymupdf": "PyMuPDF",
    "docx": "python-docx",
}
LLM_PACKAGES = {
    "google": ("google.genai", "google-genai"),
    "openai": ("openai", "openai"),
    "anthropic": ("anthropic", "anthropic"),
    "ollama": ("ollama", "ollama"),
}


def is_installed(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except ModuleNotFoundError:
        return False


def check_config() -> bool:
    missing = [package for module, package in PACKAGES.items() if not is_installed(module)]
    if missing:
        print(f"❌ Missing packages: {', '.join(missing)}")
        print("   Run: pip install -r requirements.txt")
        return False
    print("✅ Packages installed")

    try:
        from app.core.config import settings
        from app.services.llm_service import llm
    except Exception as e:
        print(f"❌ Invalid settings: {e}")
        return False
    print("✅ Settings loaded")
    print(f"   Embedding model: {settings.EMBEDDING_MODEL}")
    print(f"   Data: {settings.UPLOAD_DIR}")
    print(f"   Allowed frontends: {', '.join(settings.CORS_ORIGINS)}")

    module, package = LLM_PACKAGES.get(llm.provider, (None, None))
    if module and not is_installed(module):
        print(f"❌ Missing package: {package}. Run: pip install -r requirements.txt")
        return False

    error = llm.configuration_error()
    if error:
        print(f"❌ LLM: {error}")
        print("   Settings go in backend/.env (see backend/.env.example).")
        print("   Without an LLM, upload and indexing work, but not chat and analysis.")
        return False
    print(f"✅ LLM: {llm.provider} ({llm.model})")
    print("\nReady. Start the backend with: uvicorn app.main:app --reload")
    return True


if __name__ == "__main__":
    sys.exit(0 if check_config() else 1)
