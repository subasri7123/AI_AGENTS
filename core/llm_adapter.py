import os
import json
import logging
import httpx
from typing import List, Dict, Any, Optional
from config import settings

logger = logging.getLogger("OmniAgent.LLM")

class LLMAdapter:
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
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    @staticmethod
    async def call_gemini(messages: List[Dict[str, str]], api_key: str, model: str) -> str:
        model_name = model or "gemini-2.0-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        
        # Format for Gemini API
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
        
        payload = {"contents": contents}
        if system_instruction:
            payload["systemInstruction"] = system_instruction

        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            candidates = data.get("candidates", [])
            if candidates and "content" in candidates[0]:
                parts = candidates[0]["content"].get("parts", [])
                if parts:
                    return parts[0].get("text", "")
            return "No response received from Gemini."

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
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    @staticmethod
    async def call_ollama(messages: List[Dict[str, str]], base_url: str, model: str) -> str:
        url = f"{base_url.rstrip('/')}/api/chat"
        payload = {
            "model": model or "qwen2.5:3b",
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
            # 1. Groq (Fastest free tier)
            if provider == "groq" or (settings.GROQ_API_KEY and provider != "ollama"):
                if settings.GROQ_API_KEY:
                    return await cls.call_groq(messages, settings.GROQ_API_KEY, settings.GROQ_MODEL)
            
            # 2. Gemini
            if provider == "gemini" or settings.GEMINI_API_KEY:
                if settings.GEMINI_API_KEY:
                    return await cls.call_gemini(messages, settings.GEMINI_API_KEY, settings.GEMINI_MODEL)
                    
            # 3. OpenRouter
            if provider == "openrouter" or settings.OPENROUTER_API_KEY:
                if settings.OPENROUTER_API_KEY:
                    return await cls.call_openrouter(messages, settings.OPENROUTER_API_KEY, settings.OPENROUTER_MODEL)

            # 4. Ollama
            if provider == "ollama":
                return await cls.call_ollama(messages, settings.OLLAMA_BASE_URL, settings.OLLAMA_MODEL)
                
        except Exception as e:
            logger.warning(f"Error calling {provider} LLM provider: {e}. Falling back to smart agent engine.")

        # Fallback response engine (autonomous local processing)
        return cls._fallback_response(prompt)

    @staticmethod
    def _fallback_response(prompt: str) -> str:
        low = prompt.lower()
        if "hello" in low or "hi" in low or "hey" in low:
            return f"Hello {settings.USER_NAME}! I am your Personal Assistant Agent. I am ready to manage your daily tasks, schedule reminders, save personal notes, and keep track of your regular activities. How can I help you right now?"
        if "briefing" in low or "summary" in low or "status" in low:
            return "Here is your quick briefing: Your personal agent is running 24/7 on your EC2 instance! Check your Tasks and Reminders tabs for up-to-date agenda items."
        return f"I received your request: '{prompt}'. You can configure a free Groq or Gemini API key in Settings or .env for enhanced multi-agent reasoning, or tell me to add tasks, reminders, and notes directly!"
