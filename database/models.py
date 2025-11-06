from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False)
    username = Column(String(100))
    first_name = Column(String(100))
    last_name = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Настройки пользователя
    fio = Column(String(200), nullable=True)
    inn = Column(String(12), nullable=True)
    work_schedule = Column(String(100), nullable=True)  # "пн-пт 9:00-18:00"
    work_mode = Column(String(50), nullable=True)       # "ИП", "ООО" и т.д.
    
    # Связи
    clients = relationship("Client", back_populates="user")
    suppliers = relationship("Supplier", back_populates="user")
    products = relationship("Product", back_populates="user")
    services = relationship("Service", back_populates="user")
    bookings = relationship("Booking", back_populates="user")
    transactions = relationship("Transaction", back_populates="user")

class Client(Base):
    __tablename__ = "clients"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(200), nullable=False)
    phone = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="clients")
    bookings = relationship("Booking", back_populates="client")

class Supplier(Base):
    __tablename__ = "suppliers"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(200), nullable=False)
    contact_info = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="suppliers")

class Product(Base):
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(200), nullable=False)
    purchase_price = Column(Float, nullable=True)  # Цена закупки
    selling_price = Column(Float, nullable=False)  # Цена продажи
    quantity = Column(Integer, default=0)          # Количество на складе
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="products")

class Service(Base):
    __tablename__ = "services"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(200), nullable=False)
    price = Column(Float, nullable=False)
    duration = Column(Integer, nullable=True)  # Длительность в минутах
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="services")
    bookings = relationship("Booking", back_populates="service")

class Booking(Base):
    __tablename__ = "bookings"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    booking_time = Column(DateTime, nullable=False)
    status = Column(String(20), default="confirmed")  # confirmed, completed, cancelled
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="bookings")
    client = relationship("Client", back_populates="bookings")
    service = relationship("Service", back_populates="bookings")
    transaction = relationship("Transaction", back_populates="booking", uselist=False)

class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=True)
    type = Column(String(10), nullable=False)  # income, expense
    amount = Column(Float, nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(100), nullable=True)
    transaction_date = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="transactions")
    booking = relationship("Booking", back_populates="transaction")
