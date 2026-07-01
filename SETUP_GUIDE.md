# 🚀 Autonomous Software Company - Quick Start Guide

## Overview

This platform uses AI agents to autonomously plan, develop, test, and deploy software projects. It intelligently selects the most cost-effective LLM for each task, reducing costs by **90%** compared to using OpenAI alone.

--- 

## 🎯 Cost Optimization

### Smart Model Selection
- **Orchestrator**: Qwen QwQ 32B (~$0.0001/request)
- **PM Agent**: Claude Haiku (~$0.0005/request)
- **Developer**: Claude 3.5 Sonnet (~$0.01/request)
- **QA Agent**: Qwen 72B (~$0.0007/request)
- **DevOps**: Qwen 72B (~$0.0007/request)

### Fallback Chain
1. **Try Local First**: Ollama (FREE) if available
2. **Use OpenRouter**: Claude/Qwen ($0.001-0.01)
3. **Fallback to OpenAI**: Only if others fail ($0.01-0.10)

### Estimated Costs
- **Per full workflow**: $0.02-0.05
- **vs OpenAI only**: $0.50-2.00
- **Savings**: 90-95%!

---

## 📋 Prerequisites

- Python 3.10+
- One of these LLM providers (you only need ONE):
  - **OpenRouter** (Recommended - cheapest)
  - **Ollama** (FREE - local models)
  - **OpenAI** (most expensive)

---

## 🔧 Installation

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### Step 2: Choose Your LLM Provider

Pick ONE of these options:

#### Option A: OpenRouter (RECOMMENDED - Best Value) 💰

1. Get API key at: https://openrouter.ai/keys
2. Create `.env` file:
```bash
OPENROUTER_API_KEY=your-key-here
```

**Cost**: ~$0.02-0.05 per full workflow

#### Option B: Ollama (FREE - Local Models) 🆓

1. Install Ollama: https://ollama.ai
2. Pull models:
```bash
ollama pull llama3.1:8b
ollama pull qwen2.5:14b
```
3. Create `.env` file:
```bash
OLLAMA_BASE_URL=http://localhost:11434
```

**Cost**: $0 (runs locally on your machine)

#### Option C: OpenAI (Most Expensive) 💸

1. Get API key at: https://platform.openai.com/api-keys
2. Create `.env` file:
```bash
OPENAI_API_KEY=sk-proj-your-key-here
```

**Cost**: ~$0.50-2.00 per full workflow

---

## ▶️ Running the System

### Test with Rust Tic-Tac-Toe Example

```bash
python main.py
```

The system will:
1. ✅ Plan the project architecture
2. ✅ Generate Rust code for tic-tac-toe
3. ✅ Write tests
4. ✅ Create Dockerfile and CI/CD config
5. ✅ Save everything to `workspace/`

### Custom Project

Edit `main.py` and change the `user_request`:

```python
initial_state = {
    "user_request": "build a REST API for todo management with FastAPI",
    # ... rest of config
}
```

---

## 📁 Output

Generated projects are saved in:
```
workspace/
└── your_project/
    ├── src/
    ├── tests/
    ├── Dockerfile
    ├── README.md
    └── ...
```

---

## 🔍 Monitoring

Watch the logs to see:
- Which models are being used
- Estimated costs per request
- Agent decision-making
- Fallback retries

Example output:
```
✓ OpenRouter client initialized (Claude, Qwen, etc.)
✓ Ollama client initialized (local models)
🤖 Using claude-3.5-sonnet for dev agent
💰 Cost: ~$0.0100 (estimated)
```

---

## 🐛 Troubleshooting

### "No LLM providers configured"
- Make sure you created a `.env` file
- Check that your API key is correct
- Try using Ollama (free, no API key needed)

### "Rate limit exceeded"
- OpenRouter: Check your account balance
- OpenAI: Enable billing in your account
- Try Ollama instead (free)

### "Model not found"
- OpenRouter: Make sure you have credits
- Ollama: Run `ollama pull model-name` first

---

## 💡 Tips

1. **Start with Ollama** (free) for testing
2. **Use OpenRouter** for production (best value)
3. **Avoid OpenAI** unless you need it (10x more expensive)
4. **Monitor costs** in the logs
5. **Check `workspace/`** for generated code

---

## 📚 More Information

- **Architecture**: See `docs/ARCHITECTURE.md`
- **Agent Specs**: See `docs/AGENTS.md`
- **Memory System**: See `docs/MEMORY.md`
- **MCP Tools**: See `docs/MCP_DESIGN.md`

---

## 🎉 Example Output

When you run the tic-tac-toe example, you'll get:

```
workspace/tic_tac_toe_rust/
├── src/
│   └── main.rs          # Full game implementation
├── Cargo.toml           # Rust dependencies
├── tests/
│   └── game_tests.rs    # Automated tests
├── Dockerfile           # Container config
├── .github/
│   └── workflows/
│       └── ci.yml       # GitHub Actions
└── README.md            # Documentation
```

**Total Cost**: ~$0.02-0.05 with smart model selection!

---

## 🚀 Next Steps

1. Run the example: `python main.py`
2. Check the output in `workspace/`
3. Customize for your own project
4. Deploy and profit! 💰
