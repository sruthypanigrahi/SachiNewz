from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.templating import Jinja2Templates
from datetime import datetime, timedelta, UTC
from apscheduler.schedulers.background import BackgroundScheduler
import requests
import os
from dotenv import load_dotenv
import pyttsx3
import threading

load_dotenv()

# In-memory storage
news_data = []

# News API setup
NEWS_API_KEY = os.getenv("NEWS_API_KEY")
NEWS_API_URL = "https://newsapi.org/v2/top-headlines"

def create_news_brief():
    """Create a brief summary of top news"""
    if not news_data:
        return "Hey, Welcome to Sachi News! No news available at the moment."
    
    brief = "Hey, Welcome to Sachi News! Here are today's top news stories. "
    for i, article in enumerate(news_data[:5]):  # Top 5 stories
        brief += f"Story {i+1}: {article['title']}. "
        if article['description']:
            brief += f"{article['description'][:100]}... "
    
    return brief

def speak_news():
    """Generate speech audio for news brief"""
    try:
        engine = pyttsx3.init()
        engine.setProperty('rate', 150)  # Speed
        engine.setProperty('volume', 0.9)  # Volume
        
        brief = create_news_brief()
        engine.save_to_file(brief, 'news_brief.wav')
        engine.runAndWait()
        return True
    except Exception as e:
        print(f"Error generating speech: {e}")
        return False

def fetch_and_store_news():
    """Fetch latest news and store in memory"""
    global news_data
    try:
        params = {
            'apiKey': NEWS_API_KEY,
            'country': 'us',
            'pageSize': 20
        }
        response = requests.get(NEWS_API_URL, params=params)
        data = response.json()
        
        if data['status'] == 'ok':
            # Clear old news
            news_data = []
            
            # Store new articles
            for article in data['articles']:
                news_data.append({
                    'title': article['title'],
                    'description': article['description'],
                    'url': article['url'],
                    'source': article['source']['name'],
                    'published_at': article['publishedAt'],
                    'fetched_at': datetime.now(UTC)
                })
            
            print(f"Stored {len(news_data)} news articles")
    except Exception as e:
        print(f"Error fetching news: {e}")

# Schedule news updates every 1 hour
scheduler = BackgroundScheduler()
scheduler.add_job(fetch_and_store_news, 'interval', hours=1)
scheduler.start()

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    fetch_and_store_news()
    yield

app = FastAPI(title="Sachi News", version="1.0.0", lifespan=lifespan)
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    if not news_data:
        return templates.TemplateResponse("news.html", {
            "request": request, 
            "articles": [], 
            "count": 0, 
            "last_updated": "No data"
        })
    
    return templates.TemplateResponse("news.html", {
        "request": request,
        "articles": news_data,
        "count": len(news_data),
        "last_updated": news_data[0]["fetched_at"] if news_data else "No data"
    })

@app.get("/news/today")
async def get_today_news():
    """Get today's latest news"""
    if not news_data:
        raise HTTPException(status_code=404, detail="No recent news found")
    
    return {
        "status": "success",
        "count": len(news_data),
        "last_updated": news_data[0]["fetched_at"] if news_data else None,
        "articles": news_data
    }

@app.get("/news/refresh")
async def refresh_news():
    """Manually refresh news"""
    fetch_and_store_news()
    return {"message": "News refreshed successfully"}

@app.get("/news/brief")
async def get_news_brief():
    """Get a brief summary of top news"""
    brief = create_news_brief()
    return {"brief": brief}

@app.get("/welcome/speak")
async def speak_welcome():
    """Generate and return welcome audio"""
    def generate_welcome_audio():
        try:
            engine = pyttsx3.init()
            engine.setProperty('rate', 150)
            engine.setProperty('volume', 0.9)
            engine.save_to_file("Hey, Welcome to Sachi News!", 'welcome.wav')
            engine.runAndWait()
        except Exception as e:
            print(f"Error generating welcome speech: {e}")
    
    thread = threading.Thread(target=generate_welcome_audio)
    thread.start()
    thread.join()
    
    if os.path.exists('welcome.wav'):
        return FileResponse('welcome.wav', media_type='audio/wav', filename='welcome.wav')
    else:
        raise HTTPException(status_code=500, detail="Failed to generate welcome audio")

@app.get("/news/speak")
async def speak_news_endpoint():
    """Generate and return audio of news brief"""
    def generate_audio():
        speak_news()
    
    # Generate audio in background
    thread = threading.Thread(target=generate_audio)
    thread.start()
    thread.join()
    
    # Return audio file if it exists
    if os.path.exists('news_brief.wav'):
        return FileResponse('news_brief.wav', media_type='audio/wav', filename='news_brief.wav')
    else:
        raise HTTPException(status_code=500, detail="Failed to generate audio")

@app.get("/news/status")
async def news_status():
    """Get news update status"""
    if news_data:
        return {
            "last_updated": news_data[0]["fetched_at"],
            "total_articles": len(news_data)
        }
    return {"message": "No news data available", "total_articles": 0}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001)