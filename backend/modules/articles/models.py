from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class ArticleUpdate(BaseModel):
    nom: Optional[str] = Field(default=None, min_length=1, max_length=255)
    type: Optional[str] = Field(default=None, min_length=1, max_length=50)
    seuil_min: Optional[float] = Field(default=None, ge=0)
    date_peremption: Optional[date] = None
    quantite_par_tag: Optional[float] = Field(default=None, gt=0)
    emplacement_actuel: Optional[str] = Field(default=None, min_length=1, max_length=100)
