# QA Campaign Agent

> An intelligent multi-agent system for automated functional testing campaigns (Web & API)

[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Google ADK](https://img.shields.io/badge/Google-ADK-4285F4.svg)](https://github.com/google/adk)
[![Gemini](https://img.shields.io/badge/Gemini-2.5-orange.svg)](https://ai.google.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Powered by Google ADK and Gemini, this system intelligently orchestrates parallel test execution with dependency management, automatically generates test cases from business requirements, and produces comprehensive reports with evidence.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Examples](#examples)
- [Project Structure](#project-structure)
- [Supported Formats](#supported-formats)
- [Performance Optimization](#performance-optimization)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)

---

## Overview

QA Campaign Agent is an **autonomous multi-agent system** that transforms natural language requirements into comprehensive test campaigns. It orchestrates parallel test execution across web and API endpoints, manages complex dependencies between tests, and generates detailed reports with complete evidence trails.

### What It Does

1. **Interprets** business requirements and generates structured test cases (positive and negative scenarios)
2. **Orchestrates** parallel execution with intelligent dependency management
3. **Executes** web tests (via Playwright) and API tests (REST, GraphQL, WebSocket, gRPC)
4. **Reports** comprehensive results with screenshots, logs, and evidence

### Use Cases

- **Functional Testing Campaigns** - Automated validation of business requirements
- **Regression Testing** - Continuous verification of existing functionality
- **Cross-System Integration** - End-to-end testing spanning web and API layers
- **Complex Workflow Validation** - Tests with dependencies and data chaining
- **Compliance Reporting** - Detailed evidence for audit and compliance requirements
- **CI/CD Integration** - Automated test execution in deployment pipelines

---

## Architecture

The system employs a **sequential multi-agent architecture** with three specialized agents that execute in sequence:

```
┌─────────────────────────────────────────────────────────────────┐
│                    QA CAMPAIGN AGENT                            │
│                   (Sequential Orchestrator)                     │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
         ┌────────────────────────────────────────┐
         │   1. CAMPAIGN DISPATCHER               │
         │   Interprets requirements and          │
         │   defines test cases                   │
         └────────────────────────────────────────┘
                              │
                              ▼
         ┌────────────────────────────────────────┐
         │   2. PLANNER AGENT                     │
         │   Orchestrates parallel execution      │
         │   with dependency management           │
         │                                        │
         │   ┌──────────────────────────────┐   │
         │   │  Wave 1: Tests A, B, C       │   │
         │   │  (Parallel execution)        │   │
         │   └──────────────────────────────┘   │
         │              │                        │
         │              ▼                        │
         │   ┌──────────────────────────────┐   │
         │   │  Wave 2: Tests D, E          │   │
         │   │  (Depends on Wave 1)         │   │
         │   └──────────────────────────────┘   │
         └────────────────────────────────────────┘
                              │
                              ▼
         ┌────────────────────────────────────────┐
         │   3. SYNTHESIZER AGENT                 │
         │   Aggregates results and generates     │
         │   comprehensive reports                │
         └────────────────────────────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │ Deliverables:    │
                    │ • Markdown       │
                    │ • Word (.docx)   │
                    │ • Excel          │
                    └──────────────────┘
```

### Agent Responsibilities

#### 1. Campaign Dispatcher

**Purpose:** Transform business requirements into structured test cases

**Inputs:**
- Natural language requirements
- Postman collections (v2.1)
- Excel files with test cases
- JSON test suites

**Outputs:**
- Structured list of test cases
- Classification (positive/negative)
- Metadata (dependencies, inputs/outputs)

**LLM Model:** `gemini-2.5-flash` (optimized for speed and cost)

#### 2. Planner Agent

**Purpose:** Intelligent test orchestration with dependency resolution

**Workflow:**
1. Analyzes dependencies between test cases
2. Organizes tests into **dependency waves**
3. Executes each wave in parallel (respecting resource caps)
4. Passes produced values from one wave to the next
5. Handles errors with retry logic

**Capabilities:**
- Automatic resource detection (CPU, RAM)
- cgroup-aware (Docker/Kubernetes)
- Isolated execution per test (parallel branches)
- Value chaining between tests
- Concurrency capping to prevent resource exhaustion

**Job Types:**
- **API Jobs:** Execute HTTP requests with assertions
- **Web Jobs:** Drive Playwright browser with screenshot capture

#### 3. Synthesizer Agent

**Purpose:** Aggregate results and produce business reports

**Outputs:**
- Markdown report with evidence
- Word document (.docx) with embedded images
- Excel export for analysis
- Overall verdict (PASS/FAIL) with metrics

**LLM Model:** `gemini-2.5-pro` (premium quality for report generation)

---

## Key Features

### Multi-Protocol Testing
- **Web/UI Testing** - Automated browser testing with Playwright (screenshots, assertions, error page validation)
- **REST API** - Full HTTP method support (GET, POST, PUT, PATCH, DELETE)
- **GraphQL** - Query and mutation testing
- **WebSocket** - Real-time connection testing
- **gRPC** - RPC call validation

### Intelligent Orchestration
- **Dependency Management** - Automatically resolves and sequences test dependencies
- **Parallel Execution** - Runs independent tests concurrently with resource caps
- **Value Chaining** - Pass data between tests (e.g., auth token from login to subsequent requests)
- **Wave-Based Execution** - Organizes tests into dependency waves for optimal parallelism

### Comprehensive Validation
- **Status Code Assertions** - Validate HTTP response codes
- **JSON Schema Validation** - Ensure response structure compliance
- **Header Validation** - Verify required headers and values
- **Content Assertions** - Check for expected text/data in responses
- **Latency/SLA Monitoring** - Measure and validate response times
- **Authentication** - Support for Basic Auth, Bearer tokens, OAuth2 flows

### Flexible Test Import
- **Natural Language** - Define tests from plain text requirements
- **Postman Collections** - Import v2.1 collections with variable resolution
- **Excel Spreadsheets** - Auto-detect test cases from .xlsx files (bilingual column detection)
- **JSON Suites** - Structured test suite format

### Rich Reporting
- **Markdown Reports** - Formatted text reports with embedded evidence
- **Word Documents** - Professional .docx reports with images
- **Excel Exports** - Tabular results for analysis
- **Evidence Capture** - Screenshots, request/response logs, console output

---

## Prerequisites

- **Python** 3.10 or higher
- **Google Cloud Project** with Vertex AI API enabled
- **Google Cloud Account** with Gemini API access
- *Optional:* Postman account (for collection imports)

---

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd "QA Agent V2"
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux/macOS
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

**Core Dependencies:**
- `google-adk` - Agent framework
- `google-genai` - Gemini client
- `requests` - HTTP client
- `openpyxl` - Excel manipulation
- `playwright` - Web automation
- `jsonschema` - JSON validation
- `psutil` - System resource detection

### 4. Install Playwright Browsers

```bash
playwright install chromium
```

---

## Configuration

### 1. Create Configuration File

```bash
cp .envExample .env
```

### 2. Configure Environment Variables

Edit `.env` with your credentials:

```env
# Google Cloud / Vertex AI (REQUIRED)
GOOGLE_GENAI_USE_VERTEXAI=1
GOOGLE_CLOUD_PROJECT=your-gcp-project-id
GOOGLE_CLOUD_LOCATION=us-central1

# LLM Models (optional, defaults provided)
QA_WORKER_MODEL=gemini-2.5-flash
QA_REPORT_MODEL=gemini-2.5-pro

# Postman (optional, for collection imports)
POSTMAN_API_KEY=your-postman-api-key
POSTMAN_MCP_TOOLS=minimal

# Advanced Configuration (optional)
QA_HTTP_TIMEOUT=30                # HTTP request timeout in seconds
QA_CALLBACK_PORT=8085             # Webhook listener port
QA_PLAYWRIGHT_HEADLESS=true       # Run browser in headless mode
QA_REPORTS_DIR=reports            # Report output directory
QA_MAX_PARALLEL_WEB=2             # Max concurrent browsers
QA_MAX_PARALLEL_API=8             # Max concurrent API requests
```

### 3. Authenticate with Google Cloud

**Option 1: User Authentication (Development)**
```bash
gcloud auth application-default login
```

**Option 2: Service Account (Production)**
```bash
export GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account.json"
```

### 4. Enable Required APIs

```bash
gcloud services enable aiplatform.googleapis.com --project=YOUR_PROJECT_ID
```

---

## Usage

### Quick Start

Three demonstration scripts are provided to showcase different capabilities:

#### 1. Smoke Test (API Only)

Runs a quick validation with 2 API test cases against JSONPlaceholder:

```bash
python run_smoke.py
```

**Test Coverage:**
- ✅ Positive: `GET /posts/1` returns 200 with 'title' field
- ❌ Negative: `GET /posts/99999` returns 404

**Expected Output:**
- Test case definitions
- Execution logs
- Pass/fail verdicts
- Markdown report in `reports/`

#### 2. Mixed Campaign (Web + API)

Demonstrates parallel execution of mixed test types:

```bash
python run_mixed.py
```

**Test Coverage:**
- 🌐 Web: Homepage validation (books.toscrape.com)
- 🌐 Web: 404 error page detection
- 🔌 API: JSONPlaceholder GET /posts/1
- 🔌 API: JSONPlaceholder GET /posts/99999

**Generated Artifacts:**
- Screenshots in `reports/screenshots/`
- Markdown report
- Word document (.docx)

#### 3. Chained Tests (Dependencies)

Showcases value passing between tests:

```bash
python run_chained.py
```

**Dependency Chains:**
- **Chain A (Web → API):**
  - A1: Extract book title from webpage → produces `book_title`
  - A2: Send `book_title` to postman-echo API
  
- **Chain B (API → Web):**
  - B1: Fetch UUID from httpbin.org → produces `uuid`
  - B2: Navigate to URL containing `uuid` and verify

### Programmatic Usage

```python
import asyncio
from google.adk.runners import InMemoryRunner
from google.genai import types
from qa_campaign.agent import root_agent

async def run_custom_campaign():
    """Execute a custom test campaign"""
    
    # Initialize runner
    runner = InMemoryRunner(agent=root_agent, app_name="qa_campaign")
    
    # Create session
    session = await runner.session_service.create_session(
        app_name="qa_campaign",
        user_id="user_id_here"
    )
    
    # Define requirements
    requirement = """
    Test the JSONPlaceholder API at https://jsonplaceholder.typicode.com:
    
    1) POSITIVE: GET /posts/1 must return 200 with a JSON body containing 
       a 'title' field
    
    2) NEGATIVE: GET /posts/99999 must return 404 (resource not found)
    
    Generate a Markdown and Word report with evidence.
    """
    
    # Create message
    message = types.Content(
        role="user",
        parts=[types.Part(text=requirement)]
    )
    
    # Execute campaign
    async for event in runner.run_async(
        user_id="user_id_here",
        session_id=session.id,
        new_message=message
    ):
        # Process events
        if event.content and event.content.parts:
            for part in event.content.parts:
                if hasattr(part, 'text') and part.text:
                    print(f"[{event.author}] {part.text[:200]}")
    
    # Retrieve final results
    final_session = await runner.session_service.get_session(
        app_name="qa_campaign",
        user_id="user_id_here",
        session_id=session.id
    )
    
    results = final_session.state.get("job_results", [])
    print(f"\n✅ Campaign complete: {len(results)} tests executed")
    
    return results

if __name__ == "__main__":
    asyncio.run(run_custom_campaign())
```

---

## Examples

### Example 1: API Testing with Authentication

```python
requirement = """
Test the secured API at https://api.example.com:

Test 1 (POSITIVE): Login
- POST /auth/login with JSON body: {"username": "admin", "password": "secret"}
- Assert: Status 200 and response contains JWT token
- Produces: ['auth_token']

Test 2 (POSITIVE): Get User Profile
- GET /users/me with Authorization header: Bearer {auth_token}
- Assert: Status 200 and response contains user data
- Depends on: Test 1
- Consumes: ['auth_token']

Generate comprehensive report.
"""
```

### Example 2: Import Postman Collection

```python
from qa_campaign.tools import load_postman_collection

# Import collection with environment variables
result = load_postman_collection(
    path="collections/api-tests.json",
    environment_path="collections/production-env.json"
)

if result['ok']:
    print(f"Imported {result['case_count']} test cases")
    suite = result['suite']
    # Suite is ready for execution
else:
    print(f"Import failed: {result['message']}")
```

### Example 3: Import Excel Test Cases

```python
from qa_campaign.tools import excel_to_suite

# Convert Excel to test suite
result = excel_to_suite(
    path="test_cases.xlsx",
    sheet="API Tests",
    base_url="https://api.staging.com"
)

if result['ok']:
    suite = result['suite']
    print(f"Converted {result['case_count']} test cases")
    # Execute suite...
```

**Excel Format (auto-detected columns):**

| Test Name | Method | Endpoint | Status | Expected Result | Body Contains |
|-----------|--------|----------|--------|-----------------|---------------|
| Login     | POST   | /login   | 200    | pass            | token         |
| Get User  | GET    | /user/1  | 200    | pass            | email         |
| Invalid   | GET    | /invalid | 404    | fail            | not found     |

### Example 4: Webhook Testing

```python
requirement = """
Test webhook integration at https://api.example.com:

Test 1: Start webhook listener on port 8085

Test 2 (POSITIVE): Trigger webhook
- POST /trigger with JSON: {"callback_url": "http://localhost:8085/webhook"}
- Assert: Status 202 (Accepted)

Test 3 (POSITIVE): Verify callback received
- Wait for callback on /webhook endpoint (timeout: 30 seconds)
- Assert: Callback received with payload containing "status": "completed"
- Verify HMAC signature if present

Generate report with timing details.
"""
```

### Example 5: Complex Dependency Chain

```python
requirement = """
Test e-commerce workflow at https://shop.example.com:

Test 1 (web): Login to shop
- Navigate to /login
- Fill credentials and submit
- Capture session cookie
- Produces: ['session_cookie']

Test 2 (api): Create cart
- POST /api/cart with session cookie
- Assert: Status 201 and cart ID returned
- Depends on: Test 1
- Consumes: ['session_cookie']
- Produces: ['cart_id']

Test 3 (api): Add item to cart
- POST /api/cart/{cart_id}/items with product_id: 123
- Assert: Status 200
- Depends on: Test 2
- Consumes: ['cart_id']

Test 4 (web): Verify cart page shows item
- Navigate to /cart
- Assert: Page displays product with ID 123
- Depends on: Test 3
- Screenshot the cart

Generate detailed report with all screenshots and API logs.
"""
```

---

## Project Structure

```
QA Agent V2/
├── qa_campaign/                       # Main package
│   ├── agent.py                      # Root agent (Sequential orchestrator)
│   ├── config.py                     # Configuration & environment variables
│   ├── mcp_servers.py                # MCP server configuration (Playwright)
│   ├── observability.py              # Logging and monitoring
│   │
│   ├── sub_agents/                   # Specialized sub-agents
│   │   ├── campaign_dispatcher/      # 1. Test definition agent
│   │   │   ├── agent.py             # Agent implementation
│   │   │   └── prompt.py            # System prompts
│   │   │
│   │   ├── planner_agent/            # 2. Orchestration agent
│   │   │   ├── agent.py             # Agent implementation
│   │   │   ├── job.py               # Isolated job creation
│   │   │   ├── planning.py          # Dependency wave algorithm
│   │   │   └── prompt.py            # System prompts
│   │   │
│   │   └── synthesizer_agent/        # 3. Report generation agent
│   │       ├── agent.py             # Agent implementation
│   │       └── prompt.py            # System prompts
│   │
│   └── tools/                        # Functional tools
│       ├── api_tools.py             # HTTP requests & assertions
│       ├── auth_tools.py            # Authentication helpers
│       ├── callback_tools.py        # Webhook handling
│       ├── excel_tools.py           # Excel import/export
│       ├── perf_tools.py            # Load testing
│       ├── postman_tools.py         # Postman collection import
│       ├── protocol_tools.py        # GraphQL, WebSocket, gRPC
│       ├── report_tools.py          # Report generation
│       └── suite_tools.py           # JSON suite handling
│
├── reports/                          # Generated reports
│   ├── *.md                         # Markdown reports
│   ├── *.docx                       # Word documents
│   └── screenshots/                 # Screenshots & logs
│
├── run_smoke.py                      # Demo: API smoke test
├── run_mixed.py                      # Demo: Mixed web + API
├── run_chained.py                    # Demo: Dependency chains
│
├── .env                             # Configuration (NOT committed)
├── .envExample                      # Configuration template
├── .gitignore                       # Git ignore rules
├── README.md                        # This file
└── requirements.txt                 # Python dependencies
```

---

## Supported Formats

### Test Case Schema

```json
{
  "id": "test_login",
  "type": "api",
  "category": "positive",
  "description": "Login with valid credentials",
  "request": {
    "method": "POST",
    "url": "https://api.example.com/auth/login",
    "headers": {
      "Content-Type": "application/json"
    },
    "json_body": {
      "username": "admin",
      "password": "secret"
    }
  },
  "expect": {
    "status": 200,
    "max_latency_ms": 500,
    "body_contains": "token"
  },
  "produces": ["auth_token"],
  "depends_on": [],
  "consumes": []
}
```

### Test Suite Schema

```json
{
  "name": "API Test Suite",
  "base_url": "https://api.example.com",
  "cases": [
    { /* test case 1 */ },
    { /* test case 2 */ }
  ]
}
```

### Result Schema

```json
{
  "id": "test_login",
  "type": "api",
  "category": "positive",
  "passed": true,
  "verdict": "PASS",
  "checks": [
    {
      "name": "status",
      "passed": true,
      "message": "expected 200, got 200"
    },
    {
      "name": "latency",
      "passed": true,
      "message": "245 ms (SLA 500 ms)"
    }
  ],
  "evidence": [
    {
      "type": "request",
      "content": "POST /auth/login HTTP/1.1\n..."
    },
    {
      "type": "response",
      "content": "{\"token\": \"eyJhbG...\"}"
    }
  ],
  "outputs": {
    "auth_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
  }
}
```

---

## Performance Optimization

### Automatic Resource Detection

The system intelligently detects and adapts to available resources:

**CPU Detection:**
- Respects CPU affinity (`sched_getaffinity`)
- Honors cgroup quotas (Docker/Kubernetes)
- Automatic core count detection

**Memory Detection:**
- Detects cgroup memory limits
- Monitors available RAM via psutil
- Calculates safe browser concurrency

**Auto-scaling Formula:**
```python
# Web concurrency (browser-bound)
MAX_PARALLEL_WEB = min(cpu_count, available_ram_gb / 0.45)

# API concurrency (IO-bound)
MAX_PARALLEL_API = cpu_count * 4
```

### Concurrency Caps

Control parallel execution with environment variables:

```env
# Manual overrides (optional)
QA_MAX_PARALLEL_WEB=2           # Max concurrent browsers
QA_MAX_PARALLEL_API=8           # Max concurrent API requests
QA_SAFETY_MARGIN=0.75           # Use 75% of resources (safety buffer)
QA_BROWSER_RAM_GB=0.45          # Estimated RAM per browser (450MB)
```

### Error Handling & Resilience

**Automatic Retry Logic:**
- Network errors: 2 retry attempts with exponential backoff
- Failed parallel jobs: Sequential re-execution for isolation
- Configurable timeouts per request

**Isolation Strategy:**
- Each test runs in its own execution branch
- State contamination prevented
- Failed tests don't block wave completion

**Resource Management:**
- Batched execution within waves
- Graceful degradation under resource pressure
- Clean browser instance cleanup

### Performance Best Practices

1. **Use Headless Mode** - Faster browser execution
   ```env
   QA_PLAYWRIGHT_HEADLESS=true
   ```

2. **Tune Concurrency** - Match your infrastructure
   ```env
   # Development machine (2 cores, 8GB RAM)
   QA_MAX_PARALLEL_WEB=1
   QA_MAX_PARALLEL_API=4
   
   # Production server (8 cores, 32GB RAM)
   QA_MAX_PARALLEL_WEB=4
   QA_MAX_PARALLEL_API=16
   ```

3. **Optimize Test Design** - Minimize dependencies
   - Independent tests run in parallel
   - Dependent tests run sequentially
   - Group related tests in same wave

4. **Use Efficient Models**
   ```env
   QA_WORKER_MODEL=gemini-2.5-flash    # Fast & cost-effective
   QA_REPORT_MODEL=gemini-2.5-pro      # Quality for reports only
   ```

---

## Troubleshooting

### Authentication Issues

**Error: "Could not authenticate with GCP"**

```bash
# Solution 1: User authentication (development)
gcloud auth application-default login

# Solution 2: Service account (production)
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account.json"

# Verify authentication
gcloud auth list
```

**Error: "Vertex AI API not enabled"**

```bash
# Enable the API
gcloud services enable aiplatform.googleapis.com --project=YOUR_PROJECT_ID

# Verify it's enabled
gcloud services list --enabled | grep aiplatform
```

### Browser/Playwright Issues

**Error: "Playwright browser not found"**

```bash
# Install Chromium browser
playwright install chromium

# Or install all browsers
playwright install
```

**Web tests fail in headless mode**

```env
# Switch to visible mode for debugging
QA_PLAYWRIGHT_HEADLESS=false
```

**Browser crashes with "Out of memory"**

```env
# Reduce concurrent browsers
QA_MAX_PARALLEL_WEB=1
```

### API Testing Issues

**Timeouts on slow APIs**

```env
# Increase timeout
QA_HTTP_TIMEOUT=60
```

**Connection refused errors**

```python
# Check if API is accessible
curl -v https://api.example.com/endpoint

# Verify firewall/network settings
# Check if VPN is required
```

**SSL certificate errors**

```python
# For development only (not recommended for production)
import requests
requests.get('https://...', verify=False)
```

### Performance Issues

**Too many parallel jobs causing crashes**

```env
# Reduce concurrency manually
QA_MAX_PARALLEL_WEB=1
QA_MAX_PARALLEL_API=4
QA_SAFETY_MARGIN=0.5  # Use only 50% of resources
```

**High memory usage**

```env
# Lower browser RAM estimate for more conservative scheduling
QA_BROWSER_RAM_GB=0.6

# Run fewer concurrent browsers
QA_MAX_PARALLEL_WEB=1
```

### Import Issues

**Postman collection import fails**

```python
# Verify collection format
# Must be v2.1 format
# Export from Postman: Collection > Export > v2.1

# Check environment file
# Must be valid JSON with "values" array
```

**Excel import not detecting columns**

```python
# Ensure first row contains headers
# Supported column names (case-insensitive):
#   - name, test case, scenario, titre
#   - method, méthode, verb
#   - endpoint, url, route
#   - status, expected status
#   - expected result, résultat attendu

# Try explicit sheet name
excel_to_suite(path="tests.xlsx", sheet="Sheet1")
```

### Debugging

**Enable debug logging**

```python
import logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

**Inspect session state**

```python
final_session = await runner.session_service.get_session(...)
print("State keys:", final_session.state.keys())
print("Test cases:", final_session.state.get("test_cases"))
print("Job results:", final_session.state.get("job_results"))
```

**View generated reports**

```bash
# Reports are saved to ./reports/ by default
ls -la reports/

# Open latest Markdown report
cat reports/*.md | tail -100

# Check screenshots
ls -la reports/screenshots/
```

### Common Error Messages

| Error | Cause | Solution |
|-------|-------|----------|
| `ModuleNotFoundError: No module named 'google.adk'` | Dependencies not installed | `pip install -r requirements.txt` |
| `PermissionError: [Errno 13]` | Insufficient file permissions | Check file/directory permissions |
| `ConnectionError: Unable to connect to Vertex AI` | Network/auth issue | Verify GCP authentication and network |
| `TimeoutError: Request timed out` | API too slow | Increase `QA_HTTP_TIMEOUT` |
| `ValueError: Invalid JSON` | Malformed test definition | Validate JSON syntax |

### Getting Help

If issues persist:

1. Check the [Examples](#examples) section for correct usage patterns
2. Enable debug logging to capture detailed error information
3. Check generated reports for execution details
4. Contact the development team with logs and error messages

---

## Contributing

We welcome contributions! Here's how you can help:

### Reporting Issues

- Use GitHub Issues to report bugs
- Include error messages and logs
- Provide minimal reproduction steps
- Specify your environment (OS, Python version, dependencies)

### Submitting Changes

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Commit with clear messages (`git commit -m 'Add amazing feature'`)
7. Push to your fork (`git push origin feature/amazing-feature`)
8. Open a Pull Request

### Development Setup

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/qa-campaign-agent.git
cd qa-campaign-agent

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Install development dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # If available

# Run tests
python -m pytest tests/
```

### Code Style

- Follow PEP 8 conventions
- Use type hints where applicable
- Add docstrings for public functions
- Keep functions focused and testable

### Testing

- Write unit tests for new tools
- Add integration tests for agent workflows
- Ensure tests are reproducible and fast
- Mock external services (APIs, LLMs)

---

## License

MIT License

Copyright (c) 2026 QA Campaign Agent Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

## Acknowledgments

Built with:
- [Google ADK](https://github.com/google/adk) - AI Agent Development Kit
- [Google Gemini](https://ai.google.dev/) - Large Language Models
- [Playwright](https://playwright.dev/) - Web automation framework
- [Requests](https://requests.readthedocs.io/) - Python HTTP library

---

## Support

- **Documentation:** This README
- **Issues:** [GitHub Issues](https://github.com/YOUR_ORG/qa-campaign-agent/issues)
- **Discussions:** [GitHub Discussions](https://github.com/YOUR_ORG/qa-campaign-agent/discussions)

---

**Developed with ❤️ to automate your testing campaigns**
