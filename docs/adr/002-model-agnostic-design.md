# ADR-002: Model-Agnostic LLM Interface

## Status

**Accepted** - 2026-06-15

## Context

The platform needs to support multiple LLM providers to ensure:

1. **Flexibility**: Users should choose their preferred model provider
2. **Cost optimization**: Switch to cheaper models for non-critical tasks
3. **Local execution**: Support local models (Ollama) for privacy/cost reasons
4. **Vendor independence**: Avoid lock-in to a single LLM provider
5. **Graceful degradation**: Fallback options if primary model is unavailable

Key providers to support:
- **OpenAI**: GPT-4, GPT-4-turbo, GPT-3.5-turbo (cloud)
- **OpenRouter**: Access to multiple model providers through one API (cloud)
- **Ollama**: Local models like Llama 2, Mistral, CodeLlama (local)

## Decision

We will implement a **model-agnostic LLM client abstraction** that supports multiple providers through a unified interface.

### Architecture

```python
# llm/client.py
class LLMClient:
    def __init__(self, provider: str, model: str, **config):
        self.provider = provider
        self.model = model
        self.config = config
        self._initialize_client()
    
    def generate(self, prompt: str, **kwargs) -> str:
        """Universal generation method"""
        if self.provider == "openai":
            return self._call_openai(prompt, **kwargs)
        elif self.provider == "openrouter":
            return self._call_openrouter(prompt, **kwargs)
        elif self.provider == "ollama":
            return self._call_ollama(prompt, **kwargs)
    
    def _call_openai(self, prompt, **kwargs):
        # OpenAI-specific implementation
        pass
    
    def _call_openrouter(self, prompt, **kwargs):
        # OpenRouter-specific implementation
        pass
    
    def _call_ollama(self, prompt, **kwargs):
        # Ollama-specific implementation
        pass
```

### Configuration

Environment-based model selection:

```bash
# .env
LLM_PROVIDER=openai          # openai | openrouter | ollama
LLM_MODEL=gpt-4              # Model identifier
OPENAI_API_KEY=sk-...
OPENROUTER_API_KEY=sk-...
OLLAMA_BASE_URL=http://localhost:11434
```

### Per-Agent Model Selection

Different agents can use different models:

```python
# agents/dev_agent.py
dev_llm = get_llm_client(model="gpt-4")  # Best for code

# agents/pm_agent.py
pm_llm = get_llm_client(model="gpt-3.5-turbo")  # Cheaper for planning
```

## Consequences

### Positive

✅ **Provider flexibility**: Easy to switch between OpenAI, OpenRouter, Ollama

✅ **Cost control**: Use cheaper models for simple tasks, premium for complex

✅ **Local execution**: Full offline capability with Ollama

✅ **No vendor lock-in**: Not dependent on any single provider

✅ **Testing flexibility**: Use mock/local models for development

✅ **Graceful degradation**: Automatic fallback to alternative providers

### Negative

⚠️ **Abstraction complexity**: Need to handle differences between providers

⚠️ **Feature parity**: Not all models support same features (e.g., function calling)

⚠️ **Testing overhead**: Must test against multiple providers

⚠️ **Performance variance**: Different models have different latencies and quality

### Mitigations

- **Feature detection**: Check model capabilities before using advanced features
- **Standardized interface**: Common prompt format across all providers
- **Provider tests**: Integration tests for each supported provider
- **Documentation**: Clear guidance on model selection per use case

## Implementation Details

### Supported Models

#### OpenAI
- `gpt-4`: Best quality, higher cost
- `gpt-4-turbo`: Faster, still high quality
- `gpt-3.5-turbo`: Fast, lower cost

#### OpenRouter
- Any model available through OpenRouter API
- Unified API key management

#### Ollama (Local)
- `llama2:13b`: General purpose
- `codellama:13b`: Code-focused
- `mistral:7b`: Fast, lightweight

### Response Normalization

All providers return standardized response format:

```python
{
    "content": str,        # Generated text
    "model": str,          # Model used
    "tokens": {
        "prompt": int,
        "completion": int,
        "total": int
    },
    "provider": str        # openai | openrouter | ollama
}
```

### Error Handling

```python
def generate_with_fallback(prompt, primary_model, fallback_model):
    try:
        return generate(prompt, model=primary_model)
    except ModelUnavailableError:
        logger.warning(f"Primary model {primary_model} unavailable, using fallback")
        return generate(prompt, model=fallback_model)
```

## Alternatives Considered

### Single Provider (OpenAI Only)
- **Pros**: Simpler implementation, consistent quality
- **Cons**: Vendor lock-in, no local execution, higher costs
- **Verdict**: Too restrictive for open-source project

### LiteLLM
- **Pros**: Existing abstraction library, many providers supported
- **Cons**: Additional dependency, may not cover all needs
- **Verdict**: Consider for future enhancement

### Separate Clients Per Provider
- **Pros**: No abstraction complexity
- **Cons**: Code duplication, harder to switch providers
- **Verdict**: Not maintainable long-term

## Implementation Plan

1. ✅ Create base LLMClient class with provider abstraction
2. ✅ Implement OpenAI provider
3. 🔄 Implement OpenRouter provider (partially complete)
4. 🔄 Implement Ollama provider (partially complete)
5. ⏳ Add automatic fallback logic
6. ⏳ Implement response caching for efficiency
7. ⏳ Add model capability detection

## Performance Considerations

### Latency
- OpenAI: ~1-3s per request
- OpenRouter: ~1-5s (varies by model)
- Ollama: ~5-30s (depends on hardware)

### Cost
- OpenAI GPT-4: $0.03/1K tokens (input)
- OpenAI GPT-3.5: $0.0015/1K tokens
- Ollama: Free (compute cost only)

### Quality
- GPT-4: Best for complex reasoning
- GPT-3.5: Good for simple tasks
- Local models: Variable, improving rapidly

## Related Decisions

- [ADR-001: LangGraph Orchestration](./001-langgraph-orchestration.md)
- [ADR-003: MCP Tool Layer](./003-mcp-tool-layer.md)

## References

- [OpenAI API Documentation](https://platform.openai.com/docs)
- [OpenRouter Documentation](https://openrouter.ai/docs)
- [Ollama Documentation](https://ollama.ai/docs)
- [LiteLLM](https://github.com/BerriAI/litellm)
