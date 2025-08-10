# News AI System

A FastAPI-based news aggregation system that fetches and stores latest news using MongoDB.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Get a free API key from [NewsAPI](https://newsapi.org/)

3. Update `.env` file with your API key and MongoDB URL

4. Start MongoDB (if running locally)

5. Run the application:
```bash
python main.py
```

## API Endpoints

- `GET /` - Health check
- `GET /news/today` - Get today's latest news
- `GET /news/refresh` - Manually refresh news
- `GET /news/status` - Check last update time

## Features

- Automatic news updates every 30 minutes
- MongoDB storage for persistence
- RESTful API for news retrieval
- Error handling and status monitoring