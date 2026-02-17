"""
Drop-in wrapper for OpenRouter/OpenAI API calls with caching
"""

import os
import json
import requests
from .cache import CacheManager
from .tracker import CostTracker


class CachedLLMClient:
    """
    Wrapper for LLM API calls that adds caching
    
    Usage:
        client = CachedLLMClient(agent_name="tim")
        response = client.complete(
            model="openai/gpt-5.2-codex",
            messages=[{"role": "user", "content": "Hello"}],
            max_tokens=500
        )
    """
    
    def __init__(self, agent_name="unknown", cache=None, api_key=None):
        """
        Initialize cached LLM client
        
        Args:
            agent_name: Name of agent (for tracking)
            cache: CacheManager instance (creates default if None)
            api_key: OpenRouter API key (uses env var if None)
        """
        self.agent_name = agent_name
        self.cache = cache or CacheManager()
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY not set")
        
        self.base_url = "https://openrouter.ai/api/v1"
    
    def _normalize_messages(self, messages):
        """Convert messages to normalized format for hashing"""
        if isinstance(messages, str):
            return [{"role": "user", "content": messages}]
        return messages
    
    def _extract_prompt(self, messages):
        """Extract prompt text for logging"""
        if isinstance(messages, str):
            return messages
        return "\n".join(m.get("content", "") for m in messages if m.get("role") == "user")[:500]
    
    def complete(self, model, messages, max_tokens=500, temperature=0.7, **kwargs):
        """
        Make cached LLM completion call
        
        Args:
            model: Model ID (e.g., "openai/gpt-5.2-codex")
            messages: Message array or single string prompt
            max_tokens: Max tokens to generate
            temperature: Sampling temperature
            **kwargs: Additional API parameters
            
        Returns:
            dict: Response with usage info
        """
        messages = self._normalize_messages(messages)
        prompt_text = self._extract_prompt(messages)
        
        # Check cache first
        cache_key_params = {
            "max_tokens": max_tokens,
            "temperature": temperature,
            **{k: v for k, v in kwargs.items() if k not in ["stream"]}
        }
        
        cached_response, saved_cost = self.cache.get(model, prompt_text, **cache_key_params)
        
        if cached_response:
            # Cache hit - log it
            self.cache.log_call(
                model=model,
                tokens_in=0,
                tokens_out=0,
                cost=saved_cost,
                cached=True,
                agent_name=self.agent_name
            )
            
            return {
                "content": cached_response.get("content", ""),
                "model": model,
                "cached": True,
                "cost": 0.0
            }
        
        # Cache miss - make API call
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": model,
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                    **{k: v for k, v in kwargs.items() if v is not None}
                },
                timeout=120
            )
            
            response.raise_for_status()
            data = response.json()
            
            # Extract usage and cost
            usage = data.get("usage", {})
            tokens_in = usage.get("prompt_tokens", 0)
            tokens_out = usage.get("completion_tokens", 0)
            
            cost = CostTracker.calculate_cost(model, tokens_in, tokens_out)
            
            # Extract content
            content = data["choices"][0]["message"]["content"] if data.get("choices") else ""
            
            # Store in cache
            cache_data = {
                "content": content,
                "usage": usage,
                "model": model
            }
            
            self.cache.set(
                model=model,
                prompt=prompt_text,
                response=cache_data,
                tokens_used=tokens_in + tokens_out,
                cost=cost,
                **cache_key_params
            )
            
            # Log the cost
            self.cache.log_call(
                model=model,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                cost=cost,
                cached=False,
                agent_name=self.agent_name
            )
            
            return {
                "content": content,
                "usage": usage,
                "model": model,
                "cached": False,
                "cost": cost
            }
            
        except requests.exceptions.RequestException as e:
            return {
                "error": str(e),
                "content": "",
                "cached": False,
                "cost": 0.0
            }
    
    def get_session_stats(self):
        """Get stats for current session"""
        return self.cache.session_summary()
