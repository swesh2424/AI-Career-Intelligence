from pydantic import BaseModel, HttpUrl
from typing import Optional


class JobPosting(BaseModel):
    title: str
    description: str
    company: str
    location: str
    salary: Optional[float] = None
    url: Optional[HttpUrl] = None

#Create a new 