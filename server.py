from fastapi import FastAPI, Depends, HTTPException, status, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import List, Optional
import os

import database
import auth
from bot_manager import bot

# Define Request Schemas
class RegisterSchema(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=5, max_length=100)
    role: str = Field("user", pattern="^(user|admin)$")
    admin_secret: Optional[str] = None

class LoginSchema(BaseModel):
    username: str
    password: str

class PatternSchema(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    pattern_data: List[float] = Field(..., min_length=3, max_length=20)
    signal: str = Field(..., pattern="^(BUY|SELL)$")

class BotControlSchema(BaseModel):
    action: str = Field(..., pattern="^(start|stop)$")

class BotConfigSchema(BaseModel):
    symbols: Optional[List[str]] = None
    timeframe: Optional[str] = None
    window_size: Optional[int] = None
    threshold: Optional[float] = None
    poll_seconds: Optional[int] = None
    mock_mode: Optional[bool] = None
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    testnet: Optional[bool] = None

app = FastAPI(title="SMC VSA Pattern Trading Dashboard")

@app.on_event("startup")
def startup_event():
    bot.mock_mode = True
    bot.start()
    print("[Server] Started trading bot background loop automatically on startup.")

# Enable CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create static directory if it doesn't exist
os.makedirs("static", exist_ok=True)

# ─── Auth Endpoints ───────────────────────────────────────────────────

@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register(data: RegisterSchema):
    # Admin validation
    if data.role == "admin":
        if not data.admin_secret or data.admin_secret != auth.ADMIN_SECRET_KEY:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid Admin Secret Key! You cannot register as an administrator."
            )
            
    # Check if user already exists
    existing = database.get_user_by_username(data.username)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken."
        )
        
    # Hash password and save user
    password_hash = auth.hash_password(data.password)
    success = database.create_user(data.username, password_hash, data.role)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to register user due to a database error."
        )
        
    return {"message": "Registration successful! You can now log in."}

@app.post("/api/auth/login")
def login(data: LoginSchema):
    user = database.get_user_by_username(data.username)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password."
        )
        
    if not auth.verify_password(data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password."
        )
        
    # Generate token
    token = auth.create_access_token(
        data={"username": user["username"], "role": user["role"]}
    )
    
    return {
        "token": token,
        "username": user["username"],
        "role": user["role"]
    }

@app.get("/api/auth/me")
def get_me(current_user: dict = Depends(auth.get_current_user)):
    return current_user

# ─── Pattern Management Endpoints ─────────────────────────────────────

@app.get("/api/patterns")
def get_patterns():
    return database.get_all_patterns()

@app.post("/api/patterns")
def create_pattern(
    data: PatternSchema, 
    current_user: dict = Depends(auth.require_role(["admin"]))
):
    success = database.add_pattern(data.name, data.pattern_data, data.signal)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save pattern."
        )
    return {"message": f"Pattern '{data.name}' added successfully."}

@app.delete("/api/patterns/{name}")
def remove_pattern(
    name: str, 
    current_user: dict = Depends(auth.require_role(["admin"]))
):
    success = database.delete_pattern(name)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pattern '{name}' not found or database error."
        )
    return {"message": f"Pattern '{name}' deleted successfully."}

# ─── Bot Control Endpoints ────────────────────────────────────────────

@app.get("/api/bot/status")
def get_bot_status(symbol: Optional[str] = "BTC/USDT"):
    if symbol not in bot.history:
        bot.history[symbol] = []
    if symbol not in bot.signals:
        bot.signals[symbol] = []
        
    return {
        "is_running": bot.is_running,
        "mock_mode": bot.mock_mode,
        "config": bot.config,
        "symbol": symbol,
        "history": bot.history[symbol][-50:],
        "signals": bot.signals[symbol][-20:]
    }

@app.post("/api/bot/control")
def control_bot(
    data: BotControlSchema, 
    current_user: dict = Depends(auth.require_role(["admin"]))
):
    if data.action == "start":
        started = bot.start()
        if not started:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bot is already running."
            )
        return {"message": "Trading bot background loop started."}
    else:
        stopped = bot.stop()
        if not stopped:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bot is not currently running."
            )
        return {"message": "Trading bot background loop stopped."}

@app.post("/api/bot/config")
def configure_bot(
    data: BotConfigSchema, 
    current_user: dict = Depends(auth.require_role(["admin"]))
):
    # Handle mock mode toggle
    if data.mock_mode is not None:
        bot.mock_mode = data.mock_mode
        print(f"[Server] Bot Mock Mode toggled to {bot.mock_mode}")
        
    # Map pydantic object to dictionary, filtering out None values
    update_dict = {k: v for k, v in data.dict().items() if v is not None}
    bot.update_config(update_dict)
    
    return {"message": "Bot configuration updated successfully.", "config": bot.config, "mock_mode": bot.mock_mode}

@app.get("/api/bot/logs")
def get_logs(limit: int = 50, current_user: dict = Depends(auth.get_current_user)):
    return database.get_trade_logs(limit=limit)

# ─── Static Files Mapping ─────────────────────────────────────────────

# Mount static folder
app.mount("/static", StaticFiles(directory="static"), name="static")

# Catch-all route to serve SPA
@app.get("/")
def read_index():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    import uvicorn
    # Start web server on port 8000
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)
