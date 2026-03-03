# AI Data Analyst

A project I built to turn natural language questions into SQL queries, then go one step further — execute them, chart the results, and explain what the data actually means.

---

## What it does

You type a question in plain English. The system:
1. Reads the database schema to understand the structure
2. Generates optimized SQL using Groq's LLaMA-3.3-70B
3. Runs the query
4. Picks the best chart type automatically
5. Writes an analyst-style explanation of the results

It's more than a SQL generator — it tries to behave like a junior analyst sitting next to you.

---

## Stack

- **FastAPI** — REST backend
- **Streamlit** — frontend UI
- **MySQL** — database (Amazon product dataset)
- **Groq + LLaMA 3.3 70B** — SQL generation and insight analysis
- **Plotly** — charts
- **Pandas** — data processing

---

## Setup

```bash
# Clone and create venv
git clone <repo>
cd NL2SQL
python -m venv .venv && source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env: add your GROQ_API_KEY and MySQL credentials

# Load the dataset into MySQL
python database/load_amazon.py

# Start the backend
uvicorn backend.api.main:app --reload --port 8000

# Start the frontend (new terminal)
streamlit run frontend/streamlit_app.py
```

**Get a free Groq API key at:** https://console.groq.com

---

## Project structure

```
NL2SQL/
├── backend/
│   ├── api/           # FastAPI routes and request/response models
│   ├── database/      # DB connection and schema introspection
│   ├── services/      # Schema intelligence, caching, conversation memory
│   ├── sql_generator/ # LLM-based SQL generation with self-correction
│   ├── query_executor/# Safe query execution
│   └── insight_engine/# Chart selection, visualization, LLM insights
├── frontend/
│   └── streamlit_app.py
├── database/
│   └── load_amazon.py # Loads amazon.csv into MySQL
├── data/
│   └── amazon.csv
├── .env.example
├── requirements.txt
└── run.sh
```

---

## Dataset

Amazon product listings with ~1,350 products and ~11,500 reviews across 7 categories (Electronics, Clothing, Books, etc.). Prices cleaned from ₹ strings, ratings normalized, reviews expanded into individual rows.

**Source:** [Amazon Sales Dataset on Kaggle](https://www.kaggle.com/datasets/karkavelrajaj/amazon-sales-dataset)

Download the CSV and place it at `data/amazon.csv`, then run `python database/load_amazon.py` to load it into MySQL.

Sample questions you can ask:
- "Which category has the highest average rating?"
- "Top 10 most discounted products"
- "Products with more than 10,000 reviews"
- "Compare average discount % by category"

---

## How the SQL generation works

The LLM gets the full schema — table names, columns, types, relationships — as context. The prompt is MySQL-specific (DATE_FORMAT, backtick quoting, etc.). If the generated SQL fails to execute, the error is fed back to the model and it tries again, up to 3 times. This catches most hallucination errors automatically.

---

## API

- `POST /api/analyse` — full pipeline (NL → SQL → data → chart → insights)
- `GET /api/schema` — database schema
- `GET /api/history` — conversation history
- `GET /api/health` — health check

Interactive docs at `http://localhost:8000/docs`

---

## Author

**Aditya Mahale** — [adityamahale76@gmail.com](mailto:adityamahale76@gmail.com) · [LinkedIn](https://linkedin.com/in/adityam24) · [GitHub](https://github.com/AdityaM24)
