from pymongo import MongoClient
from datetime import datetime
import os
from typing import Dict, Any
from passlib.context import CryptContext

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017/exam_db")
client = MongoClient(MONGODB_URL)
db = client.exam_db

# Configure bcrypt context with specific backend to avoid the bug detection issue
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__default_rounds=12,
    bcrypt__ident="2b"
)

class UserCollection:
    def __init__(self):
        self.collection = db.users
    
    def create_user(self, username: str, email: str, password: str, role: str = "teacher") -> Dict[str, Any]:
        """Create a new user with hashed password"""
        # Truncate password to 72 bytes to avoid bcrypt limitation
        truncated_password = password[:72]
        hashed_password = pwd_context.hash(truncated_password)
        
        document = {
            "username": username,
            "email": email,
            "hashed_password": hashed_password,
            "role": role,
            "is_active": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        result = self.collection.insert_one(document)
        document["_id"] = str(result.inserted_id)
        return document
    
    def get_user_by_username(self, username: str) -> Dict[str, Any]:
        """Get user by username"""
        user = self.collection.find_one({"username": username})
        if user:
            user["_id"] = str(user["_id"])
        return user
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except Exception:
            return False
    
    def authenticate_user(self, username: str, password: str) -> Dict[str, Any]:
        """Authenticate user credentials"""
        user = self.get_user_by_username(username)
        if not user or not self.verify_password(password, user["hashed_password"]):
            return None
        return user