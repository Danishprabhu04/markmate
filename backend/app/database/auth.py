from pymongo import MongoClient
from datetime import datetime
import os
import hashlib
import secrets
from typing import Dict, Any

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017/exam_db")
client = MongoClient(MONGODB_URL)
db = client.exam_db

def hash_password(password: str, salt: str = None) -> dict:
    """Custom password hashing using SHA-256 with salt"""
    if salt is None:
        salt = secrets.token_hex(16)  # 32-character hex string

    # Combine password with salt and hash
    salted_password = f"{password}{salt}"
    hashed = hashlib.sha256(salted_password.encode()).hexdigest()

    return {
        "hash": hashed,
        "salt": salt,
        "algorithm": "sha256"
    }

def verify_password_hash(plain_password: str, hashed_data: dict) -> bool:
    """Verify password against stored hash"""
    if hashed_data["algorithm"] == "sha256":
        expected_hash = hashlib.sha256(f"{plain_password}{hashed_data['salt']}".encode()).hexdigest()
        return secrets.compare_digest(expected_hash, hashed_data["hash"])
    return False

class UserCollection:
    def __init__(self):
        self.collection = db.users
    
    def create_user(self, username: str, email: str, password: str, role: str = "teacher") -> Dict[str, Any]:
        """Create a new user with hashed password"""
        # Use custom hashing that doesn't depend on problematic bcrypt backends
        hashed_data = hash_password(password)

        document = {
            "username": username,
            "email": email,
            "hashed_password": hashed_data,  # Store the hash dict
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
    
    def verify_password(self, plain_password: str, user_hashed_data: dict) -> bool:
        """Verify password against stored hash data"""
        return verify_password_hash(plain_password, user_hashed_data)

    def authenticate_user(self, username: str, password: str) -> Dict[str, Any]:
        """Authenticate user credentials"""
        user = self.get_user_by_username(username)
        if not user or not self.verify_password(password, user["hashed_password"]):
            return None
        return user
