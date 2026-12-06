from typing import List, Optional
from pydantic import BaseModel

class IssueOut(BaseModel):
    number: Optional[int] = None
    title: str
    body: str = ''
    kind: Optional[str] = None
    state: Optional[str] = None
    created_at: Optional[str] = None

class IssuePage(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[IssueOut]
