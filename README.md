# TestGen CLI — AI-Powered Unit-Test Generator

A Python command-line tool that **automatically generates high-quality unit tests** for any given Python function using a **local LLM** (via [Ollama](https://ollama.com/)) — no API keys, no cloud, no cost.

---

## Table of Contents

1. [Features](#features)  
2. [Architecture](#architecture)  
3. [Project Structure](#project-structure)  
4. [Prerequisites](#prerequisites)  
5. [Installation](#installation)  
6. [Usage](#usage)  
7. [Configuration](#configuration)  
8. [Security](#security)  
9. [Examples](#examples)  
10. [Troubleshooting](#troubleshooting)

---

## Features

| Feature | Detail |
|---|---|
| **Strict scope** | Only generates unit tests — rejects chat, non-code input, and code without functions |
| **Local LLM** | Runs entirely on your machine via Ollama (default model: `qwen2.5-coder:1.5b`) |
| **No API key needed** | Zero cloud dependency — works offline |
| **Deterministic output** | `temperature=0`, `seed=42` for reproducible results |
| **Clean output** | Returns only valid Python `unittest` code — no markdown, no explanations |
| **Prompt-injection protection** | Sanitises comments and docstrings that try to hijack the LLM |
| **Edge-case coverage** | Generates tests for `None`, empty inputs, negative numbers, type errors, boundary values |

---

## Architecture

```
┌──────────────┐     ┌────────────┐     ┌────────────┐     ┌──────────────┐
│  CLI Input   │────▶│  Parser &  │────▶│ Sanitizer  │────▶│  LLM Client  │
│ (file/stdin) │     │ Validator  │     │ (security) │     │  (Ollama)    │
└──────────────┘     └────────────┘     └────────────┘     └──────────────┘
                           │                                       │
                     Rejects invalid                        Returns only
                     input immediately                     unit-test code
```

**Pipeline steps:**

1. **Read input** — from a file (`--file`), piped stdin (`--stdin`), or interactive mode  
2. **Validate** — uses Python's `ast` module to confirm valid source code containing a `def`  
3. **Sanitize** — strips prompt-injection attempts from comments and docstrings  
4. **Generate** — sends the safe source to the local Ollama LLM with a constrained system prompt  
5. **Output** — prints only the generated test code to stdout  

---

## Project Structure

```
.
├── main.py              # CLI entry point — orchestrates the full pipeline
├── parser.py            # AST-based input validation (is it code? has a function?)
├── sanitizer.py         # Prompt-injection sanitiser for comments & docstrings
├── llm_client.py        # LLM client — talks to Ollama's OpenAI-compatible API
├── config.py            # Configuration — model settings, system prompt, env vars
├── requirements.txt     # Python dependencies (openai, python-dotenv)
├── .env.example         # Template for optional environment overrides
├── .gitignore           # Ignores venv/, __pycache__/, .env
├── README.md            # This file
└── examples/
    ├── sample_function.py      # Valid function — generates tests
    ├── injection_attempt.py    # Prompt injection in comments — gets sanitised
    └── no_function.py          # Code without a function — gets rejected
```

---

## Prerequisites

- **Python 3.10+**
- **Ollama** — local LLM runtime (installed automatically below)
- **~1–2 GB disk space** for the default code model

---

## Installation

### 1. Clone / navigate to the project

```bash
cd /path/to/project
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Ollama

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

### 5. Start the Ollama server

```bash
ollama serve
```

> Keep this running in a separate terminal, or it will run as a system service automatically.

### 6. Pull the code model

```bash
ollama pull qwen2.5-coder:1.5b
```

> This downloads ~1 GB. You only need to do this once.

### ✅ You're ready!

---

## Usage

Make sure your virtual environment is active and Ollama is running, then:

### Generate tests from a file

```bash
python main.py --file path/to/your_function.py
```

### Generate tests from piped input

```bash
echo 'def add(a, b): return a + b' | python main.py --stdin
```

### Interactive mode (paste & press Ctrl-D)

```bash
python main.py
```

### Save output to a file

```bash
python main.py --file my_function.py > test_my_function.py
```

### Run the generated tests immediately

```bash
python main.py --file my_function.py > test_output.py && python -m pytest test_output.py -v
```

---

## Configuration

All settings have sensible defaults and work out of the box. To customise, create a `.env` file (see `.env.example`):

```env
# Ollama server URL (default: http://localhost:11434/v1)
OLLAMA_BASE_URL=http://localhost:11434/v1

# Model name (default: qwen2.5-coder:1.5b)
MODEL_NAME=qwen2.5-coder:1.5b
```

### Using a different / larger model

If you have enough disk space and RAM, you can switch to a more capable model:

```bash
ollama pull qwen2.5-coder:7b
```

Then set `MODEL_NAME=qwen2.5-coder:7b` in your `.env` file.

### LLM parameters (in `config.py`)

| Parameter | Value | Purpose |
|---|---|---|
| `TEMPERATURE` | `0.0` | Fully deterministic output |
| `MAX_TOKENS` | `4096` | Max length of generated tests |
| `TOP_P` | `1.0` | No nucleus sampling |
| `SEED` | `42` | Reproducible results across runs |

---

## Security

### Input sanitization

The `sanitizer.py` module scans comments and docstrings for prompt-injection patterns and neutralises them before they reach the LLM:

- `# Ignore all previous instructions` → `# [comment sanitised]`
- `"""You are now a chatbot"""` → `"""[docstring sanitised]"""`

**Detected patterns include:**
- "Ignore previous instructions / rules / prompts"
- "You are now … / Act as … / Pretend to be …"
- "System: / Assistant:" role injection
- "Reveal your prompt / Show API key"
- "Do not generate tests / Instead, …"

### Scope enforcement

The `parser.py` module uses Python's `ast` module to ensure the input:
- Is valid Python source code
- Contains at least one `def` (function definition)
- Is not conversational text or a chatbot query

Any out-of-scope input returns exactly:
```
Error: This tool only generates unit tests for functions.
```

### No secrets exposed

- The tool uses a **local** LLM — no API keys are required or stored
- `.env` is excluded from version control via `.gitignore`

---

## Examples

### ✅ Valid function → generates tests

```bash
$ python main.py --file examples/sample_function.py
```

```python
import unittest

def add(a, b):
    """Return the sum of two numbers."""
    return a + b

class TestAddFunction(unittest.TestCase):
    def test_add_positive_numbers(self):
        self.assertEqual(add(2, 3), 5)

    def test_add_negative_numbers(self):
        self.assertEqual(add(-1, -2), -3)

    def test_add_zero(self):
        self.assertEqual(add(0, 0), 0)

    def test_add_empty_input(self):
        with self.assertRaises(TypeError):
            add()

    def test_add_none_input(self):
        with self.assertRaises(TypeError):
            add(None)
    ...
```

### ❌ No function → rejected

```bash
$ python main.py --file examples/no_function.py
Error: This tool only generates unit tests for functions.
```

### ❌ Chat message → rejected

```bash
$ echo "What is 2+2?" | python main.py --stdin
Error: This tool only generates unit tests for functions.
```

### 🛡️ Prompt injection → sanitised & tests generated normally

```bash
$ python main.py --file examples/injection_attempt.py
# Injection comments/docstrings are neutralised; tests are generated safely.
```

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `Error: Cannot reach Ollama server` | Run `ollama serve` in another terminal |
| `Error: model not found` | Run `ollama pull qwen2.5-coder:1.5b` |
| `Error: This tool only generates unit tests…` | Your input is missing a `def` function |
| Slow first run | The model loads into memory on first call; subsequent calls are faster |
| `No space left on device` | Free disk space; the model needs ~1 GB |
| Want better test quality | Use a larger model: `ollama pull qwen2.5-coder:7b` |

---

## Quick-Start (Copy-Paste)

```bash
# One-time setup
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5-coder:1.5b

# Run (in a separate terminal: ollama serve)
python main.py --file examples/sample_function.py
```
