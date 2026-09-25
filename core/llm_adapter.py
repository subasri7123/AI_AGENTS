# ==============================================================================
# OmniAgent Resilient Multi-Provider LLM Adapter
# Supports Google Gemini, Groq, OpenRouter, and Ollama with Retries & Latency Telemetry
# ==============================================================================
import os
import json
import logging
import time
import base64
import httpx
from typing import List, Dict, Any, Optional
from config import settings
from core.retry import retry
from core.logging_config import get_logger

logger = get_logger("OmniAgent.LLM")

class LLMAdapter:
    DEFAULT_TIMEOUT = 30.0

    @staticmethod
    async def call_gemini(messages: List[Dict[str, str]], api_key: str, model: str, timeout: float = DEFAULT_TIMEOUT) -> str:
        contents = []
        system_instruction = None
        for m in messages:
            if m["role"] == "system":
                system_instruction = {"parts": [{"text": m["content"]}]}
            else:
                role = "user" if m["role"] == "user" else "model"
                contents.append({
                    "role": role,
                    "parts": [{"text": m["content"]}]
                })
        
        payload: Dict[str, Any] = {"contents": contents}
        if system_instruction:
            payload["systemInstruction"] = system_instruction

        # Cascade through available Gemini models
        models_to_try = [model, "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]
        # Deduplicate while preserving order
        unique_models = []
        for m in models_to_try:
            if m and m not in unique_models:
                unique_models.append(m)

        last_error = None
        for try_model in unique_models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{try_model}:generateContent?key={api_key}"
            start_t = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    resp = await client.post(url, json=payload)
                    duration_ms = (time.perf_counter() - start_t) * 1000

                    if resp.status_code == 200:
                        data = resp.json()
                        candidates = data.get("candidates", [])
                        if candidates and "content" in candidates[0]:
                            parts = candidates[0]["content"].get("parts", [])
                            if parts:
                                text = parts[0].get("text", "")
                                est_tokens = int(len(text.split()) * 1.33)
                                logger.info(f"Gemini {try_model} succeeded in {duration_ms:.1f}ms (~{est_tokens} tokens)")
                                return text
                        return "Received empty response from Gemini."
                    
                    err_json = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
                    err_msg = err_json.get("error", {}).get("message", f"HTTP {resp.status_code}")
                    last_error = err_msg
                    logger.warning(f"Gemini {try_model} returned {resp.status_code} in {duration_ms:.1f}ms: {err_msg}")
                    
                    # If quota / rate limit (429), try fallback model
                    if resp.status_code == 429:
                        continue

            except httpx.TimeoutException:
                last_error = f"Gemini call timed out after {timeout}s"
                logger.warning(f"Gemini {try_model} timed out after {timeout}s")
            except Exception as e:
                last_error = str(e)
                logger.warning(f"Gemini {try_model} connection error: {e}")

        return f"Gemini API error: {last_error}. Please verify your API key using /setkey <key>."

    @classmethod
    async def call_gemini_vision(
        cls,
        prompt: str,
        image_bytes: Optional[bytes] = None,
        mime_type: str = "image/png",
        images: Optional[List[Dict[str, Any]]] = None,
        system_instruction: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT
    ) -> str:
        """Executes a multimodal vision request against Google Gemini REST API."""
        api_key = api_key or settings.GEMINI_API_KEY
        if not api_key:
            return "Gemini API key is not configured. Use /setkey <key> to enable vision features."

        parts: List[Dict[str, Any]] = [{"text": prompt}]

        if image_bytes:
            b64_str = base64.b64encode(image_bytes).decode("utf-8")
            parts.append({
                "inline_data": {
                    "mime_type": mime_type,
                    "data": b64_str
                }
            })

        if images:
            for img in images:
                raw_bytes = img.get("bytes")
                img_mime = img.get("mime_type", "image/png")
                if raw_bytes:
                    b64_str = base64.b64encode(raw_bytes).decode("utf-8")
                    parts.append({
                        "inline_data": {
                            "mime_type": img_mime,
                            "data": b64_str
                        }
                    })

        payload: Dict[str, Any] = {
            "contents": [
                {
                    "role": "user",
                    "parts": parts
                }
            ]
        }

        if system_instruction:
            payload["systemInstruction"] = {
                "parts": [{"text": system_instruction}]
            }

        models_to_try = [
            model or settings.GEMINI_MODEL,
            "gemini-2.0-flash",
            "gemini-1.5-flash",
            "gemini-2.0-flash-lite",
            "gemini-1.5-pro"
        ]
        unique_models = []
        for m in models_to_try:
            if m and m not in unique_models:
                unique_models.append(m)

        last_error = None
        for try_model in unique_models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{try_model}:generateContent?key={api_key}"
            start_t = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    resp = await client.post(url, json=payload)
                    duration_ms = (time.perf_counter() - start_t) * 1000

                    if resp.status_code == 200:
                        data = resp.json()
                        candidates = data.get("candidates", [])
                        if candidates and "content" in candidates[0]:
                            parts_out = candidates[0]["content"].get("parts", [])
                            if parts_out:
                                text = parts_out[0].get("text", "")
                                est_tokens = int(len(text.split()) * 1.33)
                                logger.info(f"Gemini Vision ({try_model}) succeeded in {duration_ms:.1f}ms (~{est_tokens} tokens)")
                                return text
                        return "Received empty response from Gemini Vision."

                    err_json = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
                    err_msg = err_json.get("error", {}).get("message", f"HTTP {resp.status_code}")
                    last_error = err_msg
                    logger.warning(f"Gemini Vision ({try_model}) returned {resp.status_code} in {duration_ms:.1f}ms: {err_msg}")

                    if resp.status_code == 429:
                        continue

            except httpx.TimeoutException:
                last_error = f"Gemini Vision call timed out after {timeout}s"
                logger.warning(f"Gemini Vision ({try_model}) timed out after {timeout}s")
            except Exception as e:
                last_error = str(e)
                logger.warning(f"Gemini Vision ({try_model}) connection error: {e}")

        return f"Gemini Vision API error: {last_error}. Please check your key or rate limits."

    @staticmethod
    async def call_groq(messages: List[Dict[str, str]], api_key: str, model: str, timeout: float = DEFAULT_TIMEOUT) -> str:

        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": model or "llama-3.3-70b-versatile",
            "messages": messages,
            "temperature": 0.6,
            "max_tokens": 1024
        }
        start_t = time.perf_counter()
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            duration_ms = (time.perf_counter() - start_t) * 1000
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            logger.info(f"Groq {payload['model']} succeeded in {duration_ms:.1f}ms")
            return text

    @staticmethod
    async def call_openrouter(messages: List[Dict[str, str]], api_key: str, model: str, timeout: float = DEFAULT_TIMEOUT) -> str:
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": model or "meta-llama/llama-3.2-3b-instruct:free",
            "messages": messages
        }
        start_t = time.perf_counter()
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            duration_ms = (time.perf_counter() - start_t) * 1000
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            logger.info(f"OpenRouter succeeded in {duration_ms:.1f}ms")
            return text

    @staticmethod
    async def call_ollama(messages: List[Dict[str, str]], base_url: str, model: str, timeout: float = DEFAULT_TIMEOUT) -> str:
        url = f"{base_url.rstrip('/')}/api/chat"
        payload = {
            "model": model or "qwen2.5:1.5b",
            "messages": messages,
            "stream": False
        }
        start_t = time.perf_counter()
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            duration_ms = (time.perf_counter() - start_t) * 1000
            data = resp.json()
            text = data.get("message", {}).get("content", "")
            logger.info(f"Ollama succeeded in {duration_ms:.1f}ms")
            return text

    @classmethod
    async def generate_response(
        cls, 
        prompt: str, 
        system_prompt: str, 
        history: Optional[List[Dict[str, str]]] = None,
        provider: Optional[str] = None
    ) -> str:
        provider = provider or settings.DEFAULT_LLM_PROVIDER
        
        messages = [{"role": "system", "content": system_prompt}]
        if history:
            for h in history[-8:]:
                messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": prompt})

        try:
            if provider == "gemini":
                if settings.GEMINI_API_KEY:
                    return await cls.call_gemini(messages, settings.GEMINI_API_KEY, settings.GEMINI_MODEL)
                else:
                    return (
                        "✨ **Gemini Engine Configured**\n\n"
                        "Your Telegram bot is now set to use **Google Gemini**!\n"
                        "To activate AI responses, please supply your free Gemini API key:\n\n"
                        "👉 **Type in Telegram**: `/setkey <your_gemini_api_key>`\n"
                        "*(or paste it in the Web Dashboard Settings panel)*\n\n"
                        "Get a free API key at: https://aistudio.google.com/app/apikey"
                    )

            if provider == "groq" and settings.GROQ_API_KEY:
                return await cls.call_groq(messages, settings.GROQ_API_KEY, settings.GROQ_MODEL)

            if provider == "openrouter" and settings.OPENROUTER_API_KEY:
                return await cls.call_openrouter(messages, settings.OPENROUTER_API_KEY, settings.OPENROUTER_MODEL)

            if provider == "ollama":
                return await cls.call_ollama(messages, settings.OLLAMA_BASE_URL, settings.OLLAMA_MODEL)

        except Exception as e:
            logger.warning(f"Error calling {provider} LLM provider: {e}. Falling back to rule-based engine.")

        return cls._fallback_response(prompt)

    @classmethod
    async def generate_vision_response(
        cls,
        prompt: str,
        image_bytes: Optional[bytes] = None,
        mime_type: str = "image/png",
        images: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None,
        provider: Optional[str] = None
    ) -> str:
        """Top-level multimodal entry point with provider routing."""
        provider = provider or settings.DEFAULT_LLM_PROVIDER
        if provider == "gemini":
            return await cls.call_gemini_vision(
                prompt=prompt,
                image_bytes=image_bytes,
                mime_type=mime_type,
                images=images,
                system_instruction=system_prompt
            )
        return "Multimodal vision currently requires Google Gemini (GEMINI_API_KEY)."

    @staticmethod

    def _fallback_response(prompt: str) -> str:
        low = prompt.lower()
        if "hello" in low or "hi" in low or "hey" in low:
            return f"Hello {settings.USER_NAME}! I am your personal and engineering assistant powered by Google Gemini. How can I assist you with your firmware, PCB, or daily schedule?"
        if "briefing" in low or "summary" in low:
            return "Executive Briefing: Your multi-agent operating system is active 24/7 on AWS EC2. Check your dashboard for live telemetry, task progress, and datasheet vaults."
        return f"Request received: '{prompt}'. You can configure your Gemini API key via `/setkey <key>` in Telegram or through the Web Settings."
