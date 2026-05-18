# SpendWise — AI Powered Fintech Expense Intelligence Platform

SpendWise is a production-grade AI-powered fintech ecosystem that automatically detects expenses from SMS messages, generates intelligent financial insights, and provides a premium analytics dashboard for personal and collaborative expense management.

Built using:

* Next.js
* Flask
* MySQL
* Kotlin Android
* Tailwind CSS
* Recharts
* JWT Authentication

---

# Features

## AI SMS Expense Detection

* Automatic SMS transaction parsing
* Smart merchant detection
* Intelligent expense categorization
* OTP and spam filtering
* UPI transaction detection
* Refund detection
* Income vs expense classification
* Fallback “Other” category system

---

## Financial Dashboard

* Monthly income tracking
* Expense tracking
* Financial score system
* AI-generated financial insights
* Expense analytics
* Spending trends
* Category breakdown
* Recent transaction history

---

## Advanced Analytics

* Monthly & yearly analytics
* Income vs expense charts
* Spending insights
* Category analytics
* Savings tracking
* Responsive Recharts visualizations

---

## Group Expense Management

Splitwise-style collaborative expense system:

* Create groups
* Add members
* Add/edit/delete expenses
* Equal & custom split support
* Settlement calculations
* “Who owes whom” tracking
* Group analytics

---

## Budget & Savings System

* Monthly budgets
* Savings goals
* Progress tracking
* Overspending alerts
* Smart financial recommendations

---

## Reporting System

* PDF financial reports
* CSV exports
* Analytics summaries
* Settlement reports

---

## Authentication & Security

* JWT authentication
* Protected routes
* Secure API access
* Persistent sessions

---

# Tech Stack

## Frontend

* Next.js 14+
* React
* TypeScript
* Tailwind CSS
* Framer Motion
* Recharts
* Axios
* Lucide React

---

## Backend

* Flask
* MySQL
* Flask-CORS
* JWT Authentication
* ReportLab
* PyMySQL

---

## Android

* Kotlin
* Retrofit
* SMS Reader APIs

---

# Project Structure

```text
SpendWise/
│
├── backend/
├── frontend/
├── android/
├── database.sql
├── requirements.txt
└── README.md
```

---

# Installation

## Clone Repository

```bash
git clone <your-repo-url>
cd SpendWise
```

---

# Backend Setup

## Create Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

## Install Dependencies

```bash
pip install -r requirements.txt
```

## Run Backend

```bash
python3 app.py
```

Backend runs on:

```text
http://127.0.0.1:5001
```

---

# Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on:

```text
http://localhost:3000
```

---

# Environment Variables

## Backend `.env`

```env
SECRET_KEY=your_secret_key
JWT_SECRET_KEY=your_jwt_secret
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=password
DB_NAME=spendwise
```

---

## Frontend `.env.local`

```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:5001/api/v1
```

---

# API Endpoints

## Authentication

* POST `/api/v1/auth/register`
* POST `/api/v1/auth/login`

## Transactions

* GET `/api/v1/transactions`
* POST `/api/v1/transactions`

## Groups

* GET `/api/v1/groups`
* GET `/api/v1/groups/:id`

## Analytics

* GET `/api/v1/dashboard`
* GET `/api/v1/analytics`

---

# Screenshots

Add screenshots here:

* Dashboard
* Analytics
* Transactions
* Groups
* Mobile UI
* Dark Mode

Example:

```md
![Dashboard](screenshots/dashboard.png)
```

---

# Future Improvements

* AI financial assistant
* Subscription detection
* Push notifications
* Email settlement reports
* Real-time sync
* ML-based spending prediction

---






