# NeuralRank

**Learn. Code. Optimize. Compete.**

NeuralRank is a local-first AI engineering practice and technical interview platform. It combines LeetCode-style Python challenges with practical prompt engineering, LLM efficiency, production AI scenarios and role-based interview preparation. Version 0.3 adds a deployment-ready multi-user beta. The repository is not itself a live hosted service.

## What's included

- 50 original coding challenges, each with one public example, three hidden tests, a hint, a reference implementation and a starter function (200 test fixtures total).
- 65 technical interview questions with reference answers, including LLM internals, context engineering, MCP, RAG, evaluation, inference, AI security, infrastructure, FDE, and software engineering.
- 8 prompt engineering exercises with local deterministic rubric feedback (keyword matching, **not** a live LLM evaluation).
- 8 practical system design/debugging cases with self-assessment criteria.
- 8 role-based career tracks, timed five-question self-assessed mock interviews, a configurable token-cost calculator, search and filters, saved drafts, local progress and submission history.
- Light-first indigo dashboard, responsive desktop/mobile workspace, optional dark mode, FastAPI API docs, SQLite for local use, PostgreSQL for hosted accounts/progress, a local Docker CPU judge, and configurable remote Judge0 execution.

## Deploy a free-tier friend beta

See [DEPLOYMENT.md](DEPLOYMENT.md) for the Render + external PostgreSQL setup and the required remote judge configuration. Visitors only need a browser. Administrator provisioning is required; the repository does not include live credentials or a hosted judge.

## Run locally (macOS / Linux)

Prerequisites: Python 3.11+ and, for actual code submissions, Docker Desktop or Docker Engine running. No Node.js, API key, paid LLM, or GPU is required for this edition. On macOS, use Docker Desktop for Apple Silicon on an M-series Mac. Install dependencies inside a virtual environment.

```bash
cd NeuralRank
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Optional for study mode, **required for Run/Submit**:

```bash
docker build -t neuralrank-judge:local judge
```

Start the local website:

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Visit **http://127.0.0.1:8000** in your browser. Use the Coding Arena and select a challenge. Write a `solve(...)` function, run visible examples, then submit against all four cases. If Docker is unavailable, the judge explicitly reports “Judge unavailable”; other features remain usable. Start Docker and build the image, then reload the page to update the judge status.

API documentation: http://127.0.0.1:8000/docs

## Test

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
node --check app/static/app.js  # optional; requires Node
```

The unit suite runs all 50 trusted reference implementations against all 200 expected outputs, exercises the API and persistence with a mocked judge, and checks all 8 sample prompts against their rubrics. It never executes arbitrary user code on the host. For a local Docker smoke test, after building the image:

```bash
python -m pytest -q tests/test_docker.py
```

## Structure

```text
NeuralRank/
├── app/
│   ├── main.py          # REST API and local SQLite progress
│   ├── content.py       # Coding tasks, fixtures, editorial solutions
│   ├── interviews.py    # Interview, prompt and case-study content
│   ├── judge.py         # Docker execution and host-side output comparison
│   └── static/          # Responsive browser interface (HTML/CSS/JS)
├── judge/
│   ├── Dockerfile       # Python and NumPy worker image
│   └── runner.py        # Execution worker; input-only fixtures
├── tests/              # Reference, API, and optional Docker tests
└── README.md
```

## Local-only scope and safety

Local mode is a development prototype; bind it to localhost only. The local browser ID is not authentication. Hosted mode (`NR_PUBLIC=1`) requires PostgreSQL and uses password accounts with server-side sessions, per-user and shared execution quotas, and a remote judge. The Docker judge disables networking, uses a read-only filesystem, drops capabilities, sets a non-root user, restricts memory, CPU, process count and output, and applies a timeout. Docker is not a sufficient public multi-tenant sandbox by itself. Before hosting widely for untrusted users, verify your remote judge provider’s sandbox guarantees, quotas, data handling and package availability; add distributed rate limiting, security reviews and load tests. Do not expose the Docker socket or host filesystem to submissions. The reported wall-clock time includes container startup and is not a reliable contest benchmark. Hidden expected results are compared by the API, but test data are in the open-source repository; this is practice, not a high-stakes exam. Local browser drafts are not synced across devices.

## Roadmap (not implemented)

- Expand to hundreds of independently reviewed questions and larger randomized test suites.
- OAuth / account recovery, distributed queues and production-scale monitoring (username/password accounts and PostgreSQL are already implemented).
- Live LLM prompt evaluation with calibrated tests, provider budget limits and opt-in privacy controls; AI conversational interviewer.
- PyTorch and GPU execution, distributed inference, research implementation labs.
- Contests, rankings, community discussions, verified company-specific interview tags, and continuously reviewed technology updates.

No existing TensorTonic repository files were changed. NeuralRank lives in its own GitHub repository.
