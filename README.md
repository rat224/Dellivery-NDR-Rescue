
# Dellivery NDR Rescue 🚚

**AI-Powered Non-Delivery Report (NDR) Resolution Platform**

Dellivery NDR Rescue is a delivery exception recovery platform designed to help logistics teams resolve failed deliveries through customer conversations, policy-driven decision-making, and Transport Management System (TMS) integration.

The platform connects customer delivery issues with recovery workflows and provides an operations dashboard to monitor shipments, conversations, and delivery recovery activities.

---

## 🌐 Live Application

| Component | Link |
|---|---|
| Frontend Dashboard | https://dellivery-ndr-rescue-dnxx.vercel.app |
| Backend API | https://dellivery-ndr-rescue-a9qc.onrender.com |
| API Documentation | https://dellivery-ndr-rescue-a9qc.onrender.com/docs |
| GitHub Repository | https://github.com/rat224/Dellivery-NDR-Rescue |

---

## 🎯 Problem Statement

Failed deliveries create additional costs for logistics companies, delivery partners, and sellers.

Common delivery failure reasons include:

- Customer not reachable
- Incorrect or incomplete address
- Customer requesting another delivery date
- Customer refusing the shipment
- Cash on Delivery (COD) payment issues

Traditional delivery recovery processes often require manual calls and operational intervention.

Dellivery NDR Rescue aims to simplify this process through customer conversations, structured recovery actions, and operational visibility.

---

## 💡 Solution

The platform provides a centralized workflow to:

1. Retrieve Non-Delivery Report (NDR) events from the TMS.
2. Start and manage shipment-specific conversations.
3. Identify customer delivery intent using conversation and policy logic.
4. Validate proposed recovery actions before execution.
5. Support delivery recovery workflows such as reattempt, prepaid conversion, and Return to Origin (RTO).
6. Record and monitor operations through a dashboard.
7. Support safe dry-run simulation without sending real TMS write requests.

---

## ✨ Key Features

### 1. NDR Shipment Management
- Retrieve NDR shipment records.
- View shipment details using AWB.
- Paginated shipment data.
- Connect to the TMS sandbox API.

### 2. Customer Conversation Management
- Start shipment-specific conversations.
- Maintain conversation state in the database.
- Process customer messages.
- Handle pending confirmations.
- Support delivery recovery interactions.

### 3. Policy and Safety Engine
- Validate proposed actions.
- Handle customer opt-out requests.
- Prevent unsupported operational actions.
- Validate delivery dates and delivery slots.
- Avoid unauthorized TMS writes.

### 4. TMS Integration
- REST API integration using HTTPX.
- Bearer-token authentication.
- Request timeout handling.
- Rate limiting.
- Retry and backoff for eligible read requests.
- Idempotency protection.
- Centralized TMS write safety guard.

### 5. Operations Dashboard
- Monitor recorded TMS operations.
- View operation status.
- Track successful, pending, failed, and unknown operations.
- Search and filter operation history.
- Read-only operational monitoring.

### 6. Dry-Run Simulation
- Simulate delivery recovery actions.
- Store simulation records.
- Prevent real TMS write requests in dry-run mode.
- Maintain a separate simulation history in the backend.

---

## 🛠️ Technology Stack

### Backend
- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- HTTPX
- Pydantic

### Frontend
- Next.js
- React
- TypeScript
- Tailwind CSS
- Axios
- Recharts
- Lucide React

### Integration and Deployment
- TMS REST API
- Render
- Vercel
- Docker

---

## 🏗️ Project Structure

```text
Dellivery-NDR-Rescue/
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── analytics/
│   │   │   ├── conversations/
│   │   │   ├── operations/
│   │   │   ├── shipments/
│   │   │   └── settings/
│   │   ├── components/
│   │   └── lib/
│   ├── package.json
│   └── next.config.ts
│
├── dellivery-ndr-rescue/
│   ├── backend/
│   │   ├── app/
│   │   │   ├── integrations/
│   │   │   │   └── tms_client.py
│   │   │   ├── models/
│   │   │   ├── services/
│   │   │   │   ├── conversation_manager.py
│   │   │   │   ├── operation_journal.py
│   │   │   │   ├── policy.py
│   │   │   │   └── tms_executor.py
│   │   │   ├── config.py
│   │   │   ├── db.py
│   │   │   └── main.py
│   │   ├── test_conversation_manager.py
│   │   ├── test_operation_journal.py
│   │   ├── test_policy.py
│   │   ├── test_tms_executor.py
│   │   └── test_dry_run.py
│   │
│   ├── docs/
│   ├── .env.example
│   ├── docker-compose.yml
│   └── requirements.txt
│
├── ARCHITECTURE.md
└── README.md
```

---

## ⚙️ Local Installation and Setup

### Prerequisites

Install the following:

- Python 3.10+
- Node.js and npm
- PostgreSQL
- Git
- VS Code (recommended)

### Step 1: Clone the Repository

```bash
git clone https://github.com/rat224/Dellivery-NDR-Rescue.git
cd Dellivery-NDR-Rescue
```

### Step 2: Backend Setup

Open PowerShell:

```powershell
cd dellivery-ndr-rescue

python -m venv .venv

.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

### Step 3: Configure Environment Variables

Copy the environment template:

```powershell
Copy-Item .env.example .env
```

Configure your local `.env` file:

```env
TMS_BASE_URL=https://your-tms-sandbox-url
TMS_API_KEY=your_tms_sandbox_api_key

GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash

DATABASE_URL=postgresql+psycopg://username:password@localhost:5432/dellivery

EVAL_ENABLED=false
```

**Important:** Never commit your actual `.env` file or API keys to GitHub.

Gemini variables are configuration placeholders; their presence does not establish that a Gemini-powered agent is implemented.

### Step 4: Start the Backend

```powershell
cd backend

$env:PYTHONPATH = (Get-Location).Path

uvicorn app.main:app --reload
```

Backend:

```text
http://127.0.0.1:8000
```

Swagger API documentation:

```text
http://127.0.0.1:8000/docs
```

### Step 5: Frontend Setup

Open another terminal:

```powershell
cd frontend

npm install
```

Create `.env.local`:

```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

Start the frontend:

```powershell
npm run dev
```

Frontend:

```text
http://localhost:3000
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API information |
| GET | `/health` | Health check |
| GET | `/api/operations` | Retrieve operation history |
| GET | `/api/shipments/ndr` | Retrieve NDR shipments |
| GET | `/api/shipments/{awb}` | Retrieve shipment details |
| POST | `/api/conversations` | Start a conversation |
| POST | `/api/conversations/{conversation_id}/messages` | Process customer messages |

Check the Swagger documentation for the exact request schemas and supported responses.

---

## 🔐 Safety and Reliability

Safety is an important part of delivery recovery.

The implementation includes:

- Centralized TMS write protection.
- Dry-run mode to prevent external write requests.
- Idempotency handling for operational actions.
- Request validation.
- Delivery date and slot validation.
- Customer opt-out handling.
- Controlled retry behavior for read requests.
- Database-backed operation tracking.

TMS writes must remain disabled during development and demonstrations unless explicitly configured and tested against an authorized sandbox.

A simulated action is not a completed delivery operation.

---

## 🧪 Testing

Backend tests are available in:

```text
dellivery-ndr-rescue/backend/
```

Run the test suite:

```powershell
python -m pytest -q
```

Focused dry-run test:

```powershell
python test_dry_run.py
```

Previously recorded development test result:

```text
22 passed
```

Re-run the tests against the latest checkout before relying on this result.

---

## 📊 Feature Implementation Status

| Feature | Status |
|---|---|
| FastAPI backend | Implemented |
| TMS API integration | Implemented |
| NDR shipment retrieval | Implemented |
| Shipment details | Implemented |
| Conversation management | Implemented |
| Policy validation | Implemented |
| Operation journal | Implemented |
| TMS write safety guard | Implemented |
| Dry-run execution support | Implemented in backend development |
| Operations dashboard | Implemented |
| Analytics dashboard | Present in frontend |
| Gemini-powered AI agent | Not verified in current backend |
| Automated reminders | Not verified |
| Human takeover workflow | Not verified |
| Address update execution | Not enabled |

---

## 🤖 AI Usage Log

AI assistance was used as a development aid for:

- Understanding implementation approaches.
- Debugging Python and TypeScript issues.
- Reviewing backend API workflows.
- Improving code structure.
- Planning test cases.
- Preparing project documentation.

The checked-in conversation and policy modules use deterministic intent detection and validation logic. The project should not be represented as having a fully integrated Gemini-powered conversational agent unless that integration is implemented and verified.

All code and system behavior should be reviewed and understood by the developer.

---

## 📚 Architecture

See [ARCHITECTURE.md](./ARCHITECTURE.md) for:

- System architecture
- Backend and frontend communication
- TMS integration flow
- Database design
- Conversation lifecycle
- Safety controls
- Technical trade-offs

---

## 🔒 Security Guidelines

- Never upload API keys or passwords.
- Keep `.env` and `.env.local` out of Git.
- Use sandbox credentials for testing.
- Avoid exposing customer personal information.
- Rotate credentials if they are accidentally exposed.
- Do not perform real delivery operations without authorization.

---

## 🚀 Deployment

| Service | Platform |
|---|---|
| Frontend | Vercel |
| Backend | Render |
| Database | PostgreSQL |

Configure production environment variables in the respective deployment platforms. Do not store secrets in frontend source code or public repository files.

---

## 👨‍💻 Author

**Sachin Rathod**

GitHub: https://github.com/rat224

LinkedIn: https://www.linkedin.com/in/sachin-rathod-a42102262/

---

## 📄 License

This project is developed as an engineering assessment and demonstration project.
