"""
Media model for file uploads.
"""

from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship

from ..database import Base


class Media(Base):
    """Media/file upload model."""

    __tablename__ = "media"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    original_name = Column(String(255))
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(50))  # MIME type
    file_size = Column(Integer)  # Size in bytes
    alt_text = Column(String(500))
    caption = Column(Text)
    uploaded_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    uploader = relationship("User", back_populates="media")

    def __repr__(self):
        return f"<Media {self.filename}>"

    @property
    def url(self) -> str:
        """Get URL for the media file."""
        return f"/uploads/{self.filename}"
