from pydantic import BaseModel, Field

from schemas.search import Midpoint, PlaceItem


class FinalizeRequest(BaseModel):
    address_a: str = Field(..., min_length=1, description="我的地址")
    address_b: str = Field(..., min_length=1, description="朋友的地址")
    category: str = Field(..., min_length=1, description="碰面场所类型")
    midpoint: Midpoint
    places: list[PlaceItem] = Field(..., min_length=1, description="推荐地点列表")


class FinalizeResponse(BaseModel):
    reply_text: str
    audio_base64: str
    audio_mime: str
