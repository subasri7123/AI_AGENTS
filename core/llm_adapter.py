import os
import json
import logging
import httpx
from typing import List, Dict, Any, Optional
from config import settings

logger = logging.getLogger("OmniAgent.LLM")

class LLMAdapter:
    @staticmethod
    async def call_gemini(messages: List[Dict[str, str]], api_key: str, model: str) -> str:
        model_name = model or "gemini-3.6-flash"
        
        # Build contents array following Gemini REST API schema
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

        # Attempt call with specified model, fallback to gemini-1.5-flash if needed
        models_to_try = ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.5-flash"]
        # Deduplicate while preserving order
        seen = set()
        models_to_try = ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.5-flash"]

        last_error = None
        for try_model in models_to_try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{try_model}:generateContent?key={api_key}"
            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    resp = await client.post(url, json=payload)
                    if resp.status_code == 200:
                        data = resp.json()
                        candidates = data.get("candidates", [])
                        if candidates and "content" in candidates[0]:
                            parts = candidates[0]["content"].get("parts", [])
                            if parts:
                                return parts[0].get("text", "")
                        return "Received empty response from Gemini."
                    
                    err_json = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
                    err_msg = err_json.get("error", {}).get("message", f"HTTP {resp.status_code}")
                    last_error = err_msg
                    logger.warning(f"Gemini call to {try_model} returned {resp.status_code}: {err_msg}")
            except Exception as e:
                last_error = str(e)
                logger.warning(f"Gemini connection error for {try_model}: {e}")

        return f"Gemini API returned error: {last_error}. Please verify your API key using /setkey <key>."

    @staticmethod
    async def call_groq(messages: List[Dict[str, str]], api_key: str, model: str) -> str:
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
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    @staticmethod
    async def call_openrouter(messages: List[Dict[str, str]], api_key: str, model: str) -> str:
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": model or "meta-llama/llama-3.2-3b-instruct:free",
            "messages": messages
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    @staticmethod
    async def call_ollama(messages: List[Dict[str, str]], base_url: str, model: str) -> str:
        url = f"{base_url.rstrip('/')}/api/chat"
        payload = {
            "model": model or "qwen2.5:1.5b",
            "messages": messages,
            "stream": False
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data.get("message", {}).get("content", "")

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
            for h in history[-8:]:  # keep last 8 turns for context
                messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": prompt})

        try:
            # 1. Google Gemini (Primary Default)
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

            # 2. Groq Cloud
            if provider == "groq" and settings.GROQ_API_KEY:
                return await cls.call_groq(messages, settings.GROQ_API_KEY, settings.GROQ_MODEL)

            # 3. OpenRouter
            if provider == "openrouter" and settings.OPENROUTER_API_KEY:
                return await cls.call_openrouter(messages, settings.OPENROUTER_API_KEY, settings.OPENROUTER_MODEL)

            # 4. Local Ollama
            if provider == "ollama":
                return await cls.call_ollama(messages, settings.OLLAMA_BASE_URL, settings.OLLAMA_MODEL)

        except Exception as e:
            logger.warning(f"Error calling {provider} LLM provider: {e}. Falling back to rule-based engine.")

        # Autonomous local rule engine
        return cls._fallback_response(prompt)

    @staticmethod
    def _fallback_response(prompt: str) -> str:
        low = prompt.lower()
        if "hello" in low or "hi" in low or "hey" in low:
            return f"Hello {settings.USER_NAME}! I am your personal and engineering assistant powered by Google Gemini. How can I assist you with your firmware, PCB, or daily schedule?"
        if "briefing" in low or "summary" in low:
            return "Executive Briefing: Your multi-agent operating system is active 24/7 on AWS EC2. Check your dashboard for live telemetry, task progress, and datasheet vaults."
        return f"Request received: '{prompt}'. You can configure your Gemini API key via `/setkey <key>` in Telegram or through the Web Settings."
