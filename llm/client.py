"""
Model-agnostic LLM client with intelligent provider selection
Supports: OpenAI, OpenRouter, Ollama, Qwen, Claude
"""
import os
import logging
from typing import Optional, Dict, Any
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger("LLMClient")

# Cost per 1M tokens (input / output)
MODEL_COSTS = {
    # OpenAI
    "gpt-4": (30, 60),
    "gpt-4-turbo": (10, 30),
    "gpt-3.5-turbo": (0.5, 1.5),
    
    # Claude via OpenRouter (correct API names)
    "anthropic/claude-3.5-sonnet": (3, 15),
    "anthropic/claude-3-haiku": (0.25, 1.25),
    
    # Qwen via OpenRouter
    "qwen/qwen-2.5-72b-instruct": (0.35, 0.40),
    "qwen/qwq-32b-preview": (0.12, 0.12),
    
    # Mistral via OpenRouter
    "mistralai/mistral-large": (2, 6),
    "mistralai/mistral-small": (0.2, 0.6),
    
    # Ollama (local - free)
    "ollama/llama3.1:8b": (0, 0),
    "ollama/qwen2.5:14b": (0, 0),
    "ollama/codellama:13b": (0, 0),
}

# Smart model selection based on task complexity
TASK_MODEL_MAP = {
    "orchestrator": "qwen/qwq-32b-preview",  # Simple monitoring - cheapest
    "pm": "anthropic/claude-3-haiku",  # Planning needs reasoning but not code
    "dev": "anthropic/claude-3.5-sonnet",  # Code generation - best quality
    "qa": "qwen/qwen-2.5-72b-instruct",  # Testing - good quality, affordable
    "devops": "qwen/qwen-2.5-72b-instruct",  # Config generation - affordable
}

# Fallback chain: use FREE models on OpenRouter, Google AI Studio, and Alibaba Dashscope
FALLBACK_CHAINS = {
    "orchestrator": ["google/gemini-2.5-flash-free", "meta-llama/llama-3.3-70b-instruct:free", "qwen/qwen-2.5-coder-32b-instruct:free"],
    "pm": ["google/gemini-2.5-flash-free", "meta-llama/llama-3.3-70b-instruct:free", "qwen/qwen-2.5-coder-32b-instruct:free"],
    "architect": ["google/gemini-2.5-flash-free", "meta-llama/llama-3.3-70b-instruct:free", "qwen/qwen-2.5-coder-32b-instruct:free"],
    "dev": ["google/gemini-2.5-flash-free", "meta-llama/llama-3.3-70b-instruct:free", "qwen/qwen-2.5-coder-32b-instruct:free"],
    "qa": ["google/gemini-2.5-flash-free", "meta-llama/llama-3.3-70b-instruct:free", "qwen/qwen-2.5-coder-32b-instruct:free"],
    "devops": ["google/gemini-2.5-flash-free", "meta-llama/llama-3.3-70b-instruct:free", "qwen/qwen-2.5-coder-32b-instruct:free"],
}


class LLMClient:
    """Intelligent multi-provider LLM client with cost optimization"""
    
    def __init__(self):
        # Initialize all available clients
        self.openai_client = None
        self.openrouter_client = None
        self.ollama_client = None
        self.google_client = None
        self.alibaba_client = None
        
        # Load API keys from environment
        self.openai_key = os.getenv("OPENAI_API_KEY")
        self.openrouter_key = os.getenv("OPENROUTER_API_KEY")
        self.google_key = os.getenv("GOOGLE_API_KEY")
        self.alibaba_key = os.getenv("ALIBABA_API_KEY")
        self.ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        
        # Initialize available clients
        if self.openai_key:
            self.openai_client = OpenAI(api_key=self.openai_key)
            logger.info("✓ OpenAI client initialized")
        
        if self.openrouter_key:
            self.openrouter_client = OpenAI(
                api_key=self.openrouter_key,
                base_url="https://openrouter.ai/api/v1"
            )
            logger.info("✓ OpenRouter client initialized (Claude, Qwen, etc.)")
            
        if self.google_key:
            self.google_client = OpenAI(
                api_key=self.google_key,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
            )
            logger.info("✓ Google AI Studio client initialized (Gemini)")
            
        if self.alibaba_key:
            self.alibaba_client = OpenAI(
                api_key=self.alibaba_key,
                base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
            )
            logger.info("✓ Alibaba Cloud / DashScope client initialized (Qwen)")
        
        # Try to connect to Ollama
        try:
            self.ollama_client = OpenAI(
                api_key="ollama",  # Ollama doesn't need real key
                base_url=f"{self.ollama_url}/v1"
            )
            logger.info("✓ Ollama client initialized (local models)")
        except Exception as e:
            logger.warning(f"Ollama not available: {e}")
        
        # Check if we have at least one provider
        if not any([self.openai_client, self.openrouter_client, self.ollama_client, self.google_client, self.alibaba_client]):
            logger.error("❌ No LLM providers configured! Set an API key in .env")
    
    def get_client_for_model(self, model: str) -> Optional[OpenAI]:
        """Determine which client to use for a given model"""
        if model.startswith("ollama/"):
            return self.ollama_client
        elif model.startswith("gemini-"):
            return self.google_client
        elif model.startswith("qwen-"):
            return self.alibaba_client
        elif "/" in model: # OpenRouter models contain a slash (e.g. meta-llama/llama...)
            return self.openrouter_client
        else:
            return self.openai_client
    
    def call_llm(self, system: str, user: str, agent: str = "dev", temperature: float = 0.2) -> str:
        """
        Intelligently call the most cost-effective LLM for the task
        
        Args:
            system: System prompt
            user: User message
            agent: Agent name (orchestrator, pm, dev, qa, devops)
            temperature: Sampling temperature
            
        Returns:
            Generated text from the LLM
        """
        # Get fallback chain for this agent
        model_chain = FALLBACK_CHAINS.get(agent, ["gpt-3.5-turbo"])
        
        last_error = None
        for model in model_chain:
            try:
                client = self.get_client_for_model(model)
                
                if client is None:
                    logger.warning(f"⏭️  Skipping {model} - provider not configured")
                    continue
                
                logger.info(f"🤖 Using {model} for {agent} agent")
                
                # Make the API call
                response = client.chat.completions.create(
                    model=model.replace("ollama/", ""),  # Remove ollama/ prefix
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user}
                    ],
                    temperature=temperature,
                    max_tokens=4000
                )
                
                result = response.choices[0].message.content
                
                # Log cost (if not free)
                if model in MODEL_COSTS:
                    input_cost, output_cost = MODEL_COSTS[model]
                    if input_cost > 0:
                        logger.info(f"💰 Cost: ~${input_cost * 2 / 1000:.4f} (estimated)")
                
                return result
                
            except Exception as e:
                logger.warning(f"❌ {model} failed: {e}")
                last_error = e
                continue
        
        # All models failed
        raise Exception(f"All LLM providers failed for {agent}. Last error: {last_error}")
    
    def estimate_cost(self, agent: str, tokens: int = 2000) -> float:
        """Estimate cost for a task in USD"""
        model = TASK_MODEL_MAP.get(agent, "gpt-3.5-turbo")
        if model in MODEL_COSTS:
            input_cost, output_cost = MODEL_COSTS[model]
            return (input_cost + output_cost) * tokens / 1_000_000
        return 0.0


# Global client instance
_client = None

def get_llm_client() -> LLMClient:
    """Get or create the global LLM client"""
    global _client
    if _client is None:
        _client = LLMClient()
    return _client


def call_llm(system: str, user: str, agent: str = "dev", temperature: float = 0.2) -> str:
    """Convenience function for calling LLM"""
    client = get_llm_client()
    return client.call_llm(system, user, agent, temperature)
