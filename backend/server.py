from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from bson import ObjectId
import os
import logging
from pathlib import Path
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
from enum import Enum

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production-123456789")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Create the main app
app = FastAPI(title="Service Marketplace API")
api_router = APIRouter(prefix="/api")

# Enums
class UserRole(str, Enum):
    CUSTOMER = "customer"
    VENDOR = "vendor"

class BookingStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class ServiceCategory(str, Enum):
    HOME = "home"
    VEHICLE = "vehicle"
    EMERGENCY = "emergency"

class MessageType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    LOCATION = "location"

# Pydantic Models
class UserRegister(BaseModel):
    name: str
    email: EmailStr
    phone: str
    password: str
    role: UserRole

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: dict

class VendorRegister(BaseModel):
    shop_name: str
    shop_address: str
    opening_time: str
    closing_time: str
    profile_image: Optional[str] = None
    shop_images: Optional[List[str]] = []

class VendorUpdate(BaseModel):
    shop_name: Optional[str] = None
    shop_address: Optional[str] = None
    opening_time: Optional[str] = None
    closing_time: Optional[str] = None
    profile_image: Optional[str] = None
    shop_images: Optional[List[str]] = None

class ServiceCreate(BaseModel):
    name: str
    category: ServiceCategory
    description: Optional[str] = None

class VendorServiceCreate(BaseModel):
    service_id: str
    price: float
    description: Optional[str] = None
    is_available: bool = True

class VendorServiceUpdate(BaseModel):
    price: Optional[float] = None
    description: Optional[str] = None
    is_available: Optional[bool] = None

class BookingCreate(BaseModel):
    vendor_id: str
    service_id: str
    booking_time: Optional[datetime] = None

class BookingStatusUpdate(BaseModel):
    status: BookingStatus

class MessageCreate(BaseModel):
    booking_id: str
    message: Optional[str] = None
    image: Optional[str] = None
    message_type: MessageType = MessageType.TEXT

class ReviewCreate(BaseModel):
    booking_id: str
    vendor_id: str
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None

# Helper Functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    
    user["_id"] = str(user["_id"])
    return user

# Initialize default services
async def init_services():
    existing = await db.services.count_documents({})
    if existing == 0:
        services = [
            # Home Services
            {"name": "Plumber", "category": "home", "description": "Plumbing services"},
            {"name": "Electrician", "category": "home", "description": "Electrical services"},
            {"name": "Carpenter", "category": "home", "description": "Carpentry services"},
            {"name": "AC Repair", "category": "home", "description": "AC repair and maintenance"},
            {"name": "House Cleaning", "category": "home", "description": "House cleaning services"},
            {"name": "Painting", "category": "home", "description": "Painting services"},
            # Vehicle Services
            {"name": "Bike Repair", "category": "vehicle", "description": "Bike repair services"},
            {"name": "Car Repair", "category": "vehicle", "description": "Car repair services"},
            {"name": "Car Towing", "category": "vehicle", "description": "Car towing services"},
            {"name": "Puncture Repair", "category": "vehicle", "description": "Puncture repair services"},
            {"name": "Battery Jumpstart", "category": "vehicle", "description": "Battery jumpstart services"},
            # Emergency Services
            {"name": "Locksmith", "category": "emergency", "description": "Locksmith services"},
            {"name": "Roadside Assistance", "category": "emergency", "description": "Roadside assistance"},
        ]
        await db.services.insert_many(services)
        logging.info("Default services initialized")

# Auth Routes
@api_router.post("/auth/register", response_model=Token)
async def register(user: UserRegister):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_dict = user.dict()
    user_dict["password"] = get_password_hash(user.password)
    user_dict["created_at"] = datetime.utcnow()
    
    result = await db.users.insert_one(user_dict)
    user_id = str(result.inserted_id)
    
    # Create token
    access_token = create_access_token(data={"sub": user_id, "role": user.role})
    
    user_response = {
        "id": user_id,
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role
    }
    
    return {"access_token": access_token, "token_type": "bearer", "user": user_response}

@api_router.post("/auth/login", response_model=Token)
async def login(user: UserLogin):
    # Find user
    db_user = await db.users.find_one({"email": user.email})
    if not db_user or not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    
    # Create token
    user_id = str(db_user["_id"])
    access_token = create_access_token(data={"sub": user_id, "role": db_user["role"]})
    
    user_response = {
        "id": user_id,
        "name": db_user["name"],
        "email": db_user["email"],
        "phone": db_user["phone"],
        "role": db_user["role"]
    }
    
    return {"access_token": access_token, "token_type": "bearer", "user": user_response}

@api_router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return current_user

# Vendor Routes
@api_router.post("/vendors/register")
async def register_vendor(vendor: VendorRegister, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "vendor":
        raise HTTPException(status_code=403, detail="Only vendors can register a shop")
    
    # Check if vendor already has a shop
    existing = await db.vendors.find_one({"user_id": current_user["_id"]})
    if existing:
        raise HTTPException(status_code=400, detail="Vendor already has a registered shop")
    
    vendor_dict = vendor.dict()
    vendor_dict["user_id"] = current_user["_id"]
    vendor_dict["rating"] = 0.0
    vendor_dict["total_reviews"] = 0
    vendor_dict["created_at"] = datetime.utcnow()
    
    result = await db.vendors.insert_one(vendor_dict)
    vendor_dict["_id"] = str(result.inserted_id)
    vendor_dict["user_id"] = str(vendor_dict["user_id"])
    
    return vendor_dict

@api_router.get("/vendors/my-shop")
async def get_my_shop(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "vendor":
        raise HTTPException(status_code=403, detail="Only vendors can access this")
    
    vendor = await db.vendors.find_one({"user_id": current_user["_id"]})
    if not vendor:
        return None
    
    vendor["_id"] = str(vendor["_id"])
    vendor["user_id"] = str(vendor["user_id"])
    return vendor

@api_router.get("/vendors")
async def get_vendors(service_id: Optional[str] = None, category: Optional[str] = None):
    vendors = []
    
    if service_id:
        # Get vendors offering this service
        vendor_services = await db.vendor_services.find({"service_id": service_id, "is_available": True}).to_list(1000)
        vendor_ids = [vs["vendor_id"] for vs in vendor_services]
        vendors = await db.vendors.find({"_id": {"$in": [ObjectId(vid) for vid in vendor_ids]}}).to_list(1000)
    elif category:
        # Get all services in this category
        services = await db.services.find({"category": category}).to_list(1000)
        service_ids = [str(s["_id"]) for s in services]
        
        # Get vendors offering these services
        vendor_services = await db.vendor_services.find({"service_id": {"$in": service_ids}, "is_available": True}).to_list(1000)
        vendor_ids = list(set([vs["vendor_id"] for vs in vendor_services]))
        vendors = await db.vendors.find({"_id": {"$in": [ObjectId(vid) for vid in vendor_ids]}}).to_list(1000)
    else:
        vendors = await db.vendors.find().to_list(1000)
    
    # Convert ObjectId to string and add user details
    for vendor in vendors:
        vendor["_id"] = str(vendor["_id"])
        vendor["user_id"] = str(vendor["user_id"])
        
        # Get vendor's user details
        user = await db.users.find_one({"_id": ObjectId(vendor["user_id"])})
        if user:
            vendor["name"] = user.get("name")
            vendor["phone"] = user.get("phone")
    
    return vendors

@api_router.get("/vendors/{vendor_id}")
async def get_vendor(vendor_id: str):
    vendor = await db.vendors.find_one({"_id": ObjectId(vendor_id)})
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    
    vendor["_id"] = str(vendor["_id"])
    vendor["user_id"] = str(vendor["user_id"])
    
    # Get vendor's user details
    user = await db.users.find_one({"_id": ObjectId(vendor["user_id"])})
    if user:
        vendor["name"] = user.get("name")
        vendor["phone"] = user.get("phone")
        vendor["email"] = user.get("email")
    
    # Get vendor's services
    vendor_services = await db.vendor_services.find({"vendor_id": vendor_id}).to_list(1000)
    for vs in vendor_services:
        vs["_id"] = str(vs["_id"])
        service = await db.services.find_one({"_id": ObjectId(vs["service_id"])})
        if service:
            vs["service_name"] = service["name"]
            vs["service_category"] = service["category"]
    
    vendor["services"] = vendor_services
    
    return vendor

@api_router.put("/vendors/{vendor_id}")
async def update_vendor(vendor_id: str, vendor_update: VendorUpdate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "vendor":
        raise HTTPException(status_code=403, detail="Only vendors can update shop")
    
    vendor = await db.vendors.find_one({"_id": ObjectId(vendor_id), "user_id": current_user["_id"]})
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found or unauthorized")
    
    update_data = {k: v for k, v in vendor_update.dict().items() if v is not None}
    if update_data:
        await db.vendors.update_one({"_id": ObjectId(vendor_id)}, {"$set": update_data})
    
    updated_vendor = await db.vendors.find_one({"_id": ObjectId(vendor_id)})
    updated_vendor["_id"] = str(updated_vendor["_id"])
    updated_vendor["user_id"] = str(updated_vendor["user_id"])
    
    return updated_vendor

# Service Routes
@api_router.get("/services")
async def get_services(category: Optional[str] = None):
    query = {}
    if category:
        query["category"] = category
    
    services = await db.services.find(query).to_list(1000)
    for service in services:
        service["_id"] = str(service["_id"])
    
    return services

@api_router.get("/services/categories")
async def get_categories():
    return [
        {"id": "home", "name": "Home Services", "icon": "home"},
        {"id": "vehicle", "name": "Vehicle Services", "icon": "car"},
        {"id": "emergency", "name": "Emergency Services", "icon": "alert-circle"}
    ]

# Vendor Service Routes
@api_router.post("/vendor-services")
async def add_vendor_service(vendor_service: VendorServiceCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "vendor":
        raise HTTPException(status_code=403, detail="Only vendors can add services")
    
    # Get vendor
    vendor = await db.vendors.find_one({"user_id": current_user["_id"]})
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor shop not registered")
    
    vendor_id = str(vendor["_id"])
    
    # Check if service already exists
    existing = await db.vendor_services.find_one({"vendor_id": vendor_id, "service_id": vendor_service.service_id})
    if existing:
        raise HTTPException(status_code=400, detail="Service already added")
    
    vs_dict = vendor_service.dict()
    vs_dict["vendor_id"] = vendor_id
    vs_dict["created_at"] = datetime.utcnow()
    
    result = await db.vendor_services.insert_one(vs_dict)
    vs_dict["_id"] = str(result.inserted_id)
    
    return vs_dict

@api_router.get("/vendor-services/{vendor_id}")
async def get_vendor_services(vendor_id: str):
    vendor_services = await db.vendor_services.find({"vendor_id": vendor_id}).to_list(1000)
    
    for vs in vendor_services:
        vs["_id"] = str(vs["_id"])
        service = await db.services.find_one({"_id": ObjectId(vs["service_id"])})
        if service:
            vs["service_name"] = service["name"]
            vs["service_category"] = service["category"]
    
    return vendor_services

@api_router.put("/vendor-services/{service_id}")
async def update_vendor_service(service_id: str, service_update: VendorServiceUpdate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "vendor":
        raise HTTPException(status_code=403, detail="Only vendors can update services")
    
    vendor = await db.vendors.find_one({"user_id": current_user["_id"]})
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor shop not registered")
    
    vendor_id = str(vendor["_id"])
    vs = await db.vendor_services.find_one({"_id": ObjectId(service_id), "vendor_id": vendor_id})
    if not vs:
        raise HTTPException(status_code=404, detail="Service not found or unauthorized")
    
    update_data = {k: v for k, v in service_update.dict().items() if v is not None}
    if update_data:
        await db.vendor_services.update_one({"_id": ObjectId(service_id)}, {"$set": update_data})
    
    updated_vs = await db.vendor_services.find_one({"_id": ObjectId(service_id)})
    updated_vs["_id"] = str(updated_vs["_id"])
    
    return updated_vs

@api_router.delete("/vendor-services/{service_id}")
async def delete_vendor_service(service_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "vendor":
        raise HTTPException(status_code=403, detail="Only vendors can delete services")
    
    vendor = await db.vendors.find_one({"user_id": current_user["_id"]})
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor shop not registered")
    
    vendor_id = str(vendor["_id"])
    result = await db.vendor_services.delete_one({"_id": ObjectId(service_id), "vendor_id": vendor_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Service not found or unauthorized")
    
    return {"message": "Service deleted successfully"}

# Booking Routes
@api_router.post("/bookings")
async def create_booking(booking: BookingCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "customer":
        raise HTTPException(status_code=403, detail="Only customers can create bookings")
    
    # Get vendor service to get price
    vendor_service = await db.vendor_services.find_one({
        "vendor_id": booking.vendor_id,
        "service_id": booking.service_id
    })
    
    if not vendor_service:
        raise HTTPException(status_code=404, detail="Service not offered by this vendor")
    
    original_price = vendor_service["price"]
    discount = original_price * 0.10
    final_price = original_price - discount
    
    booking_dict = {
        "customer_id": current_user["_id"],
        "vendor_id": booking.vendor_id,
        "service_id": booking.service_id,
        "status": BookingStatus.PENDING,
        "booking_time": booking.booking_time or datetime.utcnow(),
        "original_price": original_price,
        "discount_amount": discount,
        "final_price": final_price,
        "discount_applied": True,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
    
    result = await db.bookings.insert_one(booking_dict)
    booking_dict["_id"] = str(result.inserted_id)
    booking_dict["customer_id"] = str(booking_dict["customer_id"])
    
    return booking_dict

@api_router.get("/bookings")
async def get_customer_bookings(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "customer":
        raise HTTPException(status_code=403, detail="Only customers can view their bookings")
    
    bookings = await db.bookings.find({"customer_id": current_user["_id"]}).sort("created_at", -1).to_list(1000)
    
    for booking in bookings:
        booking["_id"] = str(booking["_id"])
        booking["customer_id"] = str(booking["customer_id"])
        
        # Get vendor details
        vendor = await db.vendors.find_one({"_id": ObjectId(booking["vendor_id"])})
        if vendor:
            booking["vendor_name"] = vendor.get("shop_name")
            booking["vendor_address"] = vendor.get("shop_address")
        
        # Get service details
        service = await db.services.find_one({"_id": ObjectId(booking["service_id"])})
        if service:
            booking["service_name"] = service.get("name")
    
    return bookings

@api_router.get("/bookings/vendor")
async def get_vendor_bookings(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "vendor":
        raise HTTPException(status_code=403, detail="Only vendors can view their bookings")
    
    vendor = await db.vendors.find_one({"user_id": current_user["_id"]})
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor shop not registered")
    
    vendor_id = str(vendor["_id"])
    bookings = await db.bookings.find({"vendor_id": vendor_id}).sort("created_at", -1).to_list(1000)
    
    for booking in bookings:
        booking["_id"] = str(booking["_id"])
        booking["customer_id"] = str(booking["customer_id"])
        
        # Get customer details
        customer = await db.users.find_one({"_id": ObjectId(booking["customer_id"])})
        if customer:
            booking["customer_name"] = customer.get("name")
            booking["customer_phone"] = customer.get("phone")
        
        # Get service details
        service = await db.services.find_one({"_id": ObjectId(booking["service_id"])})
        if service:
            booking["service_name"] = service.get("name")
    
    return bookings

@api_router.get("/bookings/{booking_id}")
async def get_booking(booking_id: str, current_user: dict = Depends(get_current_user)):
    booking = await db.bookings.find_one({"_id": ObjectId(booking_id)})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Check authorization
    vendor = await db.vendors.find_one({"user_id": current_user["_id"]})
    vendor_id = str(vendor["_id"]) if vendor else None
    
    if str(booking["customer_id"]) != current_user["_id"] and booking["vendor_id"] != vendor_id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    booking["_id"] = str(booking["_id"])
    booking["customer_id"] = str(booking["customer_id"])
    
    # Get vendor details
    vendor = await db.vendors.find_one({"_id": ObjectId(booking["vendor_id"])})
    if vendor:
        booking["vendor_name"] = vendor.get("shop_name")
        booking["vendor_address"] = vendor.get("shop_address")
        
        # Get vendor user details
        vendor_user = await db.users.find_one({"_id": ObjectId(vendor["user_id"])})
        if vendor_user:
            booking["vendor_phone"] = vendor_user.get("phone")
    
    # Get customer details
    customer = await db.users.find_one({"_id": ObjectId(booking["customer_id"])})
    if customer:
        booking["customer_name"] = customer.get("name")
        booking["customer_phone"] = customer.get("phone")
    
    # Get service details
    service = await db.services.find_one({"_id": ObjectId(booking["service_id"])})
    if service:
        booking["service_name"] = service.get("name")
    
    return booking

@api_router.put("/bookings/{booking_id}/status")
async def update_booking_status(booking_id: str, status_update: BookingStatusUpdate, current_user: dict = Depends(get_current_user)):
    booking = await db.bookings.find_one({"_id": ObjectId(booking_id)})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Check authorization based on status
    if status_update.status in [BookingStatus.ACCEPTED, BookingStatus.COMPLETED]:
        # Only vendor can accept or complete
        if current_user["role"] != "vendor":
            raise HTTPException(status_code=403, detail="Only vendor can update this status")
        
        vendor = await db.vendors.find_one({"user_id": current_user["_id"]})
        if not vendor or booking["vendor_id"] != str(vendor["_id"]):
            raise HTTPException(status_code=403, detail="Unauthorized")
    elif status_update.status == BookingStatus.CANCELLED:
        # Both customer and vendor can cancel
        vendor = await db.vendors.find_one({"user_id": current_user["_id"]})
        vendor_id = str(vendor["_id"]) if vendor else None
        
        if str(booking["customer_id"]) != current_user["_id"] and booking["vendor_id"] != vendor_id:
            raise HTTPException(status_code=403, detail="Unauthorized")
    
    await db.bookings.update_one(
        {"_id": ObjectId(booking_id)},
        {"$set": {"status": status_update.status, "updated_at": datetime.utcnow()}}
    )
    
    updated_booking = await db.bookings.find_one({"_id": ObjectId(booking_id)})
    updated_booking["_id"] = str(updated_booking["_id"])
    updated_booking["customer_id"] = str(updated_booking["customer_id"])
    
    return updated_booking

# Message Routes
@api_router.post("/messages")
async def send_message(message: MessageCreate, current_user: dict = Depends(get_current_user)):
    # Get booking to verify access
    booking = await db.bookings.find_one({"_id": ObjectId(message.booking_id)})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Check authorization
    vendor = await db.vendors.find_one({"user_id": current_user["_id"]})
    vendor_id = str(vendor["_id"]) if vendor else None
    
    if str(booking["customer_id"]) != current_user["_id"] and booking["vendor_id"] != vendor_id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    # Determine receiver
    if str(booking["customer_id"]) == current_user["_id"]:
        receiver_id = booking["vendor_id"]
    else:
        receiver_id = str(booking["customer_id"])
    
    message_dict = {
        "booking_id": message.booking_id,
        "sender_id": current_user["_id"],
        "receiver_id": receiver_id,
        "message": message.message,
        "image": message.image,
        "message_type": message.message_type,
        "timestamp": datetime.utcnow()
    }
    
    result = await db.messages.insert_one(message_dict)
    message_dict["_id"] = str(result.inserted_id)
    message_dict["sender_id"] = str(message_dict["sender_id"])
    
    return message_dict

@api_router.get("/messages/{booking_id}")
async def get_messages(booking_id: str, current_user: dict = Depends(get_current_user)):
    # Get booking to verify access
    booking = await db.bookings.find_one({"_id": ObjectId(booking_id)})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Check authorization
    vendor = await db.vendors.find_one({"user_id": current_user["_id"]})
    vendor_id = str(vendor["_id"]) if vendor else None
    
    if str(booking["customer_id"]) != current_user["_id"] and booking["vendor_id"] != vendor_id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    messages = await db.messages.find({"booking_id": booking_id}).sort("timestamp", 1).to_list(1000)
    
    for msg in messages:
        msg["_id"] = str(msg["_id"])
        msg["sender_id"] = str(msg["sender_id"])
    
    return messages

# Review Routes
@api_router.post("/reviews")
async def create_review(review: ReviewCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "customer":
        raise HTTPException(status_code=403, detail="Only customers can leave reviews")
    
    # Check if booking exists and is completed
    booking = await db.bookings.find_one({"_id": ObjectId(review.booking_id)})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    if str(booking["customer_id"]) != current_user["_id"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    if booking["status"] != BookingStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Can only review completed bookings")
    
    # Check if review already exists
    existing = await db.reviews.find_one({"booking_id": review.booking_id})
    if existing:
        raise HTTPException(status_code=400, detail="Review already submitted for this booking")
    
    review_dict = review.dict()
    review_dict["customer_id"] = current_user["_id"]
    review_dict["created_at"] = datetime.utcnow()
    
    result = await db.reviews.insert_one(review_dict)
    review_dict["_id"] = str(result.inserted_id)
    review_dict["customer_id"] = str(review_dict["customer_id"])
    
    # Update vendor rating
    reviews = await db.reviews.find({"vendor_id": review.vendor_id}).to_list(1000)
    avg_rating = sum([r["rating"] for r in reviews]) / len(reviews)
    
    await db.vendors.update_one(
        {"_id": ObjectId(review.vendor_id)},
        {"$set": {"rating": round(avg_rating, 2), "total_reviews": len(reviews)}}
    )
    
    return review_dict

@api_router.get("/reviews/vendor/{vendor_id}")
async def get_vendor_reviews(vendor_id: str):
    reviews = await db.reviews.find({"vendor_id": vendor_id}).sort("created_at", -1).to_list(1000)
    
    for review in reviews:
        review["_id"] = str(review["_id"])
        review["customer_id"] = str(review["customer_id"])
        
        # Get customer name
        customer = await db.users.find_one({"_id": ObjectId(review["customer_id"])})
        if customer:
            review["customer_name"] = customer.get("name")
    
    return reviews

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    await init_services()
    logger.info("Application started")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
    logger.info("Application shutdown")
