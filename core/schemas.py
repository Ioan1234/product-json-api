from pydantic import BaseModel, Field
from typing import List, Optional

class ProductSpecs(BaseModel):
    weight: Optional[str] = None
    dimensions: Optional[str] = None
    material: Optional[str] = None
    color: Optional[str] = None

class Product(BaseModel):
    product_name: str
    price: Optional[float] = None
    currency: Optional[str] = "USD"
    description: Optional[str] = None
    specs: Optional[ProductSpecs] = None
    image_urls: List[str] = Field(default_factory=list)
    source_url: str