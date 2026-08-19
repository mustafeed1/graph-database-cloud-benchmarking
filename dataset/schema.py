"""
Dataset schema definitions and validation constants.
"""

from dataclasses import dataclass
from typing import Dict, Any

NODE_HEADER = ["id", "name", "age", "city", "score", "created_at"]
RELATIONSHIP_HEADER = ["source_id", "target_id", "type", "weight", "created_at"]

@dataclass
class NodeRecord:
    id: str
    name: str
    age: int
    city: str
    score: float
    created_at: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "age": self.age,
            "city": self.city,
            "score": self.score,
            "created_at": self.created_at
        }

@dataclass
class RelationshipRecord:
    source_id: str
    target_id: str
    type: str
    weight: float
    created_at: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_id": self.source_id,
            "target_id": self.target_id,
            "type": self.type,
            "weight": self.weight,
            "created_at": self.created_at
        }
