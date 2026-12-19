from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class IntegrationCreateOrUpdateRequest(BaseModel):
    provider: str = Field(..., pattern="^(rest_api|postgresql|openai|webhook|email)$")
    name: str = Field(..., min_length=2, max_length=255)
    description: str = Field(default="", max_length=1000)
    config_public: Dict[str, Any] = Field(default_factory=dict)
    secrets: Dict[str, Any] = Field(default_factory=dict)


class IntegrationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    provider: str
    name: str
    description: str
    status: str
    config_public: Dict[str, Any]
    has_secrets: bool = False
    secret_keys_configured: List[str] = Field(default_factory=list)
    last_tested_at: Optional[datetime] = None
    last_success_at: Optional[datetime] = None
    last_error: Optional[str] = None
    usage_count: int
    created_at: datetime
    updated_at: datetime


class IntegrationTestResponse(BaseModel):
    integration_id: str
    status: str
    connected: bool
    message: str
    mock_mode: bool = False
    checked_at: datetime
    details: Dict[str, Any] = Field(default_factory=dict)
