# Config-Driven A2A Agents

A proof of concept (POC) for coordinating remote AI agents using **Agent-to-Agent (A2A)** communication and a **LangGraph** orchestrator. The workflow is configured through YAML rather than hardcoding every step.

The example pipeline uses two agents:

1. **Researcher**: produces research notes for a topic.
2. **Executive Brief Writer**: turns the research into an executive brief.

The orchestrator discovers the configured agents, sends work to their A2A servers, and routes results through the workflow. Depending on `config/workflow.yaml`, a revision loop may run before the final output is produced.

> **Repository-specific note:** This README is based on the POC's discussed structure. Verify the entry-point script names and CLI flags against the actual repository before running. Commands marked **example** may need adjustment.

## Prerequisites

- Git
- Python compatible with the versions pinned by the project (Python **3.12** is a reasonable starting point; check `pyproject.toml` or `requirements.txt` for exact constraints)
- An accessible LLM API endpoint and valid API key
- Internet/network access to the configured LLM service
- PowerShell or another terminal

## Project structure

Expected key files (the exact repository may contain additional files):

```text
.
├── .env.example          # Safe template for environment variables
├── .gitignore
├── requirements.txt      # Dependencies, if used by this repository
├── pyproject.toml        # uv/project dependencies, if present
├── config/
│   ├── agents.yaml       # Agent names, endpoints and metadata
│   └── workflow.yaml     # Workflow nodes, routing and field mappings
└── src/
    ├── a2a_server.py    # A2A server entry point
    └── ...              # Orchestrator, A2A client and agent factory
```

## 1. Clone and open the project

```powershell
git clone <REPOSITORY_URL>
cd <REPOSITORY_FOLDER>
```

If you already have the project locally, open its root directory in VS Code and use the terminal there.

## 2. Set up Python and dependencies
### venv and pip (if `requirements.txt` exists)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Use **one** dependency-management approach consistently. Do not assume Python 3.15 is supported by all agent libraries.

## 3. Configure environment variables

Copy the template:

```powershell
Copy-Item .env.example .env
```

Edit `.env` with **real values**. If the Python code reads `os.getenv("API_KEY")` and `os.getenv("BASE_URL")`, use:

```dotenv
API_KEY=your_actual_api_key
BASE_URL=https://your-actual-api-base-url
```

The committed `.env.example` should contain **placeholders only**:

```dotenv
# LLM Configuration
API_KEY=your_api_key_here
BASE_URL=https://your-api-base-url
```

**Important:** Variable names must match what the application reads. `API_KEY` and `OPENAI_API_KEY` are **not** interchangeable unless your code explicitly maps them. If any library also expects `OPENAI_API_KEY` or `OPENAI_BASE_URL`, set or map those as required by that library.

Ensure the app calls `load_dotenv()` (or otherwise loads `.env`) before accessing the values.

Never commit `.env` or actual secrets. Check that `.gitignore` includes `.env`.

## 4. Review the YAML configuration

### `config/agents.yaml`

Confirm the researcher and writer agent entries point to the addresses where their A2A servers will run. In the local POC these were:

- Researcher: `http://127.0.0.1:8001`
- Writer: `http://127.0.0.1:8002`

The agent IDs in this file must match `agent_ref` values used in the workflow.

### `config/workflow.yaml`

Confirm the configured entry point, node IDs, agent references, input/output fields, and routing rules. The discussed workflow used the following concepts:

```yaml
workflow:
  name: research_and_brief_pipeline
  entry_point: research
  max_revisions: 1
```

This is **illustrative**, not a replacement for the actual file's schema. Keep the existing YAML structure unchanged unless you are deliberately updating the workflow.

## 5. Start the two A2A servers

Open **two separate terminals**, both at the repository root, with the same environment activated.

First check which command-line options the server supports:

```powershell
python src/a2a_server.py --help
```

If the server supports the role flags used in the POC, start them separately:

**Terminal 1: Researcher**

```powershell
python src/a2a_server.py --agent researcher
```

**Terminal 2: Writer**

```powershell
python src/a2a_server.py --agent writer
```

Keep both terminals running while you execute the workflow. Check their startup logs to confirm the ports and endpoints.

## 6. Run the LangGraph orchestrator

Open **Terminal 3**, activate the environment, and locate the orchestrator entry point. Look in `src/` for the file that loads `config/workflow.yaml`, constructs `StateGraph`, and invokes the compiled graph.

Then run the actual entry-point file, for example:

```powershell
python src/graph_orchestrator.py
```

### Flow

1. The orchestrator loads agent and workflow configuration.
2. It discovers or connects to the researcher and writer A2A endpoints.
3. It sends the topic to the researcher.
4. Research notes are passed to the writer.
5. The writer generates an executive brief.
6. Any configured review/retry routing is applied.
7. The final LangGraph state contains the outputs.

