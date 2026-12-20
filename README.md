# My Goal Manager
![Check](https://github.com/sananousheenedu/my-goal-manager/actions/workflows/check.yml/badge.svg)

A simple system that helps students and individuals manage time, tasks and goals.

## Problem
Many students struggle with time management, task organization and achieving their goals.

## Features
- Daily task management (priority, due date, time estimate)
- Goal setting with automatic progress from linked tasks
- Reminders (overdue and due-today alerts)
- Progress tracking (completion rate, 7-day chart, per-goal progress)
- Time planner with capacity check
- AI helper (Groq): break a goal into tasks, build a daily schedule, coaching advice

## Tech stack
Python, Streamlit, Groq API (llama-3.3-70b-versatile), JSON file storage.

## Run locally
```bash
pip install -r requirements.txt
export GROQ_API_KEY="your_key"   # or paste it in the app sidebar
streamlit run app.py
```

## Run on Google Colab
```python
!pip -q install streamlit groq pandas
import os, getpass
os.environ["GROQ_API_KEY"] = getpass.getpass("Groq key: ")
!npm install -q localtunnel
!streamlit run app.py &>/content/logs.txt &
!curl ipv4.icanhazip.com      # this IP is the tunnel password
!npx localtunnel --port 8501
```

## Team roles
Development, technical setup, automation, GitHub, documentation.

## Security
Never commit your API key. Use an environment variable or Streamlit secrets.
