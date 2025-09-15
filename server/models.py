from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel


class HistoryItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    question: str
    response: str
    timestamp: datetime = Field(default_factory=datetime.now)

    def __repr__(self):
        return f"<HistoryItem(question='{self.question}', response='{self.response}', timestamp='{self.timestamp}')>"