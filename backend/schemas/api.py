from pydantic import BaseModel, Field

class GenerateRequest(BaseModel):
    goal: str = Field(min_length=8, max_length=4000)
    budget: float | None = Field(default=None, gt=0, le=1_000_000_000)
    objective: str | None = None
    excluded_creators: list[str] = []

class ModifyRequest(BaseModel):
    instruction: str = Field(min_length=2, max_length=2000)

class PostImport(BaseModel):
    creator_id: str = Field(min_length=1, max_length=100)
    post_id: str = Field(min_length=1, max_length=150)
    platform: str = Field(min_length=1, max_length=50)
    publish_date: str
    content_category: str = Field(min_length=1, max_length=100)
    views: int = Field(ge=0)
    likes: int = Field(ge=0)
    comments: int = Field(ge=0)
    followers: int = Field(gt=0)
    data_collected_at: str

class ImportRequest(BaseModel):
    records: list[PostImport] = Field(min_length=1, max_length=100000)

class CreatorOut(BaseModel):
    id: str
    category: str
    followers: int
    price_inr: float
    historical_avg_views: float
    predicted_views: float | None
    lower: float | None
    upper: float | None
    engagement_rate: float
    suitability: float
    warnings: list[str]
    data_label: str
