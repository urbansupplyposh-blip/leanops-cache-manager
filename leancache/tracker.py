"""
Cost tracking and model pricing
"""

class CostTracker:
    """Track API costs per model"""
    
    # Per-token pricing (input/output) in USD
    PRICING = {
        # OpenRouter models (per 1M tokens)
        "openai/codex-5.2": {"input": 0.00125, "output": 0.00500},
        "openai/gpt-5.2-codex": {"input": 0.00125, "output": 0.00500},
        "openai/gpt-4o": {"input": 0.00250, "output": 0.01000},
        "openai/gpt-4o-mini": {"input": 0.00015, "output": 0.00060},
        "anthropic/claude-opus-4": {"input": 0.01500, "output": 0.07500},
        "ollama/kimi-k2.5:cloud": {"input": 0.00000, "output": 0.00000},  # Free
        "ollama/llama3.2": {"input": 0.00000, "output": 0.00000},  # Local
        "openai/codex-mini": {"input": 0.00015, "output": 0.00060},
    }
    
    @classmethod
    def calculate_cost(cls, model, tokens_in, tokens_out):
        """
        Calculate cost for API call
        
        Args:
            model: Model ID
            tokens_in: Input token count
            tokens_out: Output token count
            
        Returns:
            float: Cost in USD
        """
        pricing = cls.PRICING.get(model, {"input": 0.00125, "output": 0.00500})
        
        cost_in = (tokens_in / 1_000_000) * pricing["input"]
        cost_out = (tokens_out / 1_000_000) * pricing["output"]
        
        return cost_in + cost_out
    
    @classmethod
    def get_pricing(cls, model):
        """Get pricing for a model"""
        return cls.PRICING.get(model, {"input": 0.00125, "output": 0.00500})
    
    @classmethod
    def estimate_cost(cls, model, input_chars, expected_output_chars=500):
        """
        Rough cost estimation based on characters
        
        Args:
            model: Model ID
            input_chars: Length of input
            expected_output_chars: Expected response length
            
        Returns:
            float: Estimated cost in USD
        """
        # Rough estimate: ~4 chars per token
        tokens_in = input_chars // 4
        tokens_out = expected_output_chars // 4
        
        return cls.calculate_cost(model, tokens_in, tokens_out)
