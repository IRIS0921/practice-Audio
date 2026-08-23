from pydantic import BaseModel, Field


class ExtractRequest(BaseModel):
    text: str = Field(..., min_length=1, description="待提取信息的用户原话")


class ExtractResponse(BaseModel):
    address_a: str
    address_b: str
    category: str
