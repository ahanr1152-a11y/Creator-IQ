from datetime import datetime, timezone
from sqlalchemy import String, Integer, Float, Boolean, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base

class Creator(Base):
    __tablename__ = "creators"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    platform: Mapped[str] = mapped_column(String, default="instagram")
    category: Mapped[str] = mapped_column(String, default="lifestyle")
    followers: Mapped[int] = mapped_column(Integer, default=0)
    price_inr: Mapped[float] = mapped_column(Float, default=0)
    simulated_price: Mapped[bool] = mapped_column(Boolean, default=True)
    posts = relationship("Post", back_populates="creator", cascade="all, delete-orphan")

class Post(Base):
    __tablename__ = "posts"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    creator_id: Mapped[str] = mapped_column(ForeignKey("creators.id"))
    published_at: Mapped[datetime] = mapped_column(DateTime)
    category: Mapped[str] = mapped_column(String)
    views: Mapped[int] = mapped_column(Integer)
    likes: Mapped[int] = mapped_column(Integer, default=0)
    comments: Mapped[int] = mapped_column(Integer, default=0)
    followers: Mapped[int] = mapped_column(Integer, default=0)
    collected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    creator = relationship("Creator", back_populates="posts")

class Campaign(Base):
    __tablename__ = "campaigns"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    goal: Mapped[str] = mapped_column(Text)
    budget: Mapped[float] = mapped_column(Float)
    objective: Mapped[str] = mapped_column(String, default="awareness")
    status: Mapped[str] = mapped_column(String, default="draft")
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    allocations = relationship("CampaignAllocation", back_populates="campaign", cascade="all, delete-orphan")

class CampaignAllocation(Base):
    __tablename__ = "campaign_allocations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    campaign_id: Mapped[str] = mapped_column(ForeignKey("campaigns.id"))
    creator_id: Mapped[str] = mapped_column(String)
    amount: Mapped[float] = mapped_column(Float)
    expected_views: Mapped[float] = mapped_column(Float)
    expected_engagement: Mapped[float] = mapped_column(Float)
    campaign = relationship("Campaign", back_populates="allocations")

class ModelVersion(Base):
    __tablename__ = "model_versions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version: Mapped[str] = mapped_column(String)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class PredictionRecord(Base):
    __tablename__ = "prediction_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    creator_id: Mapped[str] = mapped_column(String)
    prediction: Mapped[float] = mapped_column(Float)
    lower: Mapped[float] = mapped_column(Float)
    upper: Mapped[float] = mapped_column(Float)
    model_version: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
