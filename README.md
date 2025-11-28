# Contract Management POC

## 🎯 Hackathon Project

A proof-of-concept application to streamline Statement of Work (SOW) management, tracking, and renewal processes.

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- pip

### Installation

```bash
# Clone or navigate to project
cd Contract_management_Poc

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Run the application
python -m uvicorn app.main:app --reload
```

### Running the Dashboard
```bash
streamlit run app/dashboard.py
```

## 📁 Project Structure

```
Contract_management_Poc/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application entry
│   ├── config.py            # Configuration settings
│   ├── models/              # Pydantic & SQLAlchemy models
│   │   ├── __init__.py
│   │   ├── sow.py           # SOW data models
│   │   ├── client.py        # Client models
│   │   └── status.py        # Status tracking models
│   ├── services/            # Business logic
│   │   ├── __init__.py
│   │   ├── parser.py        # SOW document parser
│   │   ├── comparison.py    # Version comparison engine
│   │   └── storage.py       # Document storage service
│   ├── api/                 # API routes
│   │   ├── __init__.py
│   │   ├── sow.py           # SOW endpoints
│   │   ├── clients.py       # Client endpoints
│   │   └── status.py        # Status endpoints
│   ├── db/                  # Database layer
│   │   ├── __init__.py
│   │   ├── database.py      # DB connection
│   │   └── repositories.py  # Data access layer
│   └── dashboard.py         # Streamlit frontend
├── samples/                 # Sample SOW documents
├── storage/                 # Document storage
├── data/                    # SQLite database
├── tests/                   # Unit tests
├── requirements.txt
├── .env.example
└── README.md
```

## 🔑 Key Features

1. **SOW Parsing** - Extract metadata from SOW documents
2. **Version Comparison** - Detect changes between SOW versions
3. **Status Tracking** - Track SOW through approval workflow
4. **Document Storage** - Centralized storage per client
5. **Renewal Reminders** - Alerts before expiration

## 📊 Status Workflow

```
Started → Reviewed → Approved → Sent for Signature → Signed by Client → Signed by BairesDev → Completed
```

## 🛠️ Tech Stack

- **Backend**: FastAPI + SQLAlchemy
- **Frontend**: Streamlit
- **Database**: SQLite
- **Document Processing**: Python-Frontmatter + Markdown

## 📝 License

MIT License - Hackathon Project
