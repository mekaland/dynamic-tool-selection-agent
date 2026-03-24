from typing import Any, Callable, Dict, List
from pydantic import BaseModel, Field


class ToolMetadata(BaseModel):
    name: str
    description: str
    tags: List[str] = Field(default_factory=list)
    input_schema: Dict[str, Any]
    examples: List[str] = Field(default_factory=list)
    version: str = "1.0"


class RegisteredTool(BaseModel):
    metadata: ToolMetadata
    handler: Callable[..., Any]

    model_config = {"arbitrary_types_allowed": True}
