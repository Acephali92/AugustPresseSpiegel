"""
Site settings model.
"""

from datetime import datetime

from sqlalchemy import Column, String, DateTime, Text

from ..database import Base


class Setting(Base):
    """Key-value settings storage."""

    __tablename__ = "settings"

    key = Column(String(100), primary_key=True)
    value = Column(Text)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Setting {self.key}>"
