

# Zippto Night Owl Dataset (v1.1)

India AI Open, Round 2, Data Analyst (Build).

- `orders.csv`: about 340,000 raw order rows over 16 weeks (from 3 August 2026), with promo codes, delivery fees, promised and delivered minutes, refunds (negative rows, status REFUNDED) and real-world mess: duplicates, city spellings, UTC and IST timestamps mixed (`source_system`), test orders.
- `customers.csv`, `stores.csv`, `riders.csv`: dimensions.
- `experiment_assignment.csv`: each customer's group (`free_delivery` or `control`) for the night free-delivery experiment.
- `cost_sheet.json`, `cost_rider_by_hour.csv`: margin, packaging, night store and rider costs.
- `questions.md`: the 12 business questions and the definitions to use.

v1.1 adds `questions.md` and this README. The data files are unchanged from v1.

---

# ZIPPTOPIA 🌙
### Night Owl Analytics – Food Delivery Business Intelligence

## Project Overview

ZIPPTOPIA is an interactive business intelligence dashboard developed for the India AI Open, Round 2 – Data Analyst (Build) challenge.

The project analyzes 16 weeks of food delivery data to evaluate overall business performance, customer behaviour, city-wise performance, night operations profitability, and the impact of free delivery through an experiment.

The objective is to transform raw operational data into actionable business insights and recommendations.

## Business Objectives

- Analyze overall order volume and GMV.
- Compare daytime and nighttime operations.
- Evaluate city-wise business performance.
- Calculate contribution margins after operating costs.
- Measure the impact of free delivery on customer behaviour.
- Recommend strategies for sustainable night operations.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React.js, Vite |
| Backend | Python, FastAPI |
| Database | DuckDB |
| Data Analysis | Python, Pandas, SQL |
| Statistical Analysis | SciPy, Statsmodels |
| Data Visualization | Recharts |
| Styling | CSS |

## Dashboard Modules

### 1. Overview Dashboard

- Total delivered orders
- Total Gross Merchandise Value (GMV)
- Average Order Value (AOV)
- Night orders and night order share
- API connection status
- Overall business performance indicators

### 2. City Performance

- City-wise order volume
- GMV contribution comparison
- Average Order Value analysis
- Dynamic city leaderboard
- Highest-performing city identification

### 3. Night Operations

- Day vs. night performance comparison
- Night order trends
- Rider and store operating costs
- Contribution margin calculations
- Night-shift profitability analysis

### 4. Experiment Analysis

- Control vs. treatment comparison
- Free-delivery experiment evaluation
- Statistical significance testing
- Weekly experiment performance trends
- Experiment contribution economics

## Key Business Findings

The analysis covers 16 weeks of food delivery operations across four cities.

| Metric | Result |
|---|---:|
| Total Delivered Orders | 316,981 |
| Total GMV | ₹17.96 Crore |
| Average Order Value | ₹566.69 |
| Night Orders | 29,343 |
| Night Order Share | 9.26% |
| Day Contribution per Order | ₹97.17 |
| Night Contribution per Order | -₹21.52 |

### Free Delivery Experiment

- The treatment group recorded approximately **14.85% higher night orders per assigned user** compared with the control group.
- The observed increase was statistically significant.
- However, contribution per assigned user declined by approximately **30.97%** in the treatment group.

### Business Recommendation

Although free delivery increased night-time order activity, the observed contribution economics do not support an unconditional rollout.

A more sustainable strategy would involve targeted promotions, minimum order-value thresholds, customer segmentation, and further controlled experimentation.

## Project Architecture

```text
ZIPPTOPIA
│
├── backend/
│   └── main.py
│
├── frontend/
│   └── src/
│       ├── App.jsx
│       └── App.css
│
├── orders.csv
├── customers.csv
├── stores.csv
├── riders.csv
├── experiment_assignment.csv
├── cost_sheet.json
├── cost_rider_by_hour.csv
├── questions.md
├── zippto.duckdb
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.10+
- Node.js and npm

### 1. Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd Zippto-Night-Owl
```

### 2. Backend Setup

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

Install the required packages:

```bash
pip install fastapi uvicorn duckdb pandas scipy statsmodels
```

Start the backend server:

```bash
uvicorn backend.main:app --reload
```

Backend URL:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 3. Frontend Setup

Open a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend URL:

`http://localhost:5173`

## Key Project Highlights

- End-to-end analytics dashboard.
- REST API development using FastAPI.
- SQL-based data analysis with DuckDB.
- Interactive visualizations using React and Recharts.
- Statistical evaluation of controlled experiments.
- Profitability analysis incorporating variable and fixed operating costs.
- Business recommendations based on analytical findings.

## Author

**Anupriya Singh**

B.Tech in Computer Science  
Jaypee Institute of Information Technology

