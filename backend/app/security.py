from datetime import datetime,timedelta,timezone
import jwt
from fastapi import HTTPException
from .config import settings
def token(subject):
    return jwt.encode({"sub":subject,"exp":datetime.now(timezone.utc)+timedelta(days=7)},settings.SECRET_KEY,algorithm="HS256")
def admin_required(auth):
    if not auth or not auth.startswith("Bearer "): raise HTTPException(401,"Authentication required")
    try:
        p=jwt.decode(auth[7:],settings.SECRET_KEY,algorithms=["HS256"])
        if p.get("sub")!="admin": raise Exception()
    except Exception: raise HTTPException(401,"Invalid admin session")
