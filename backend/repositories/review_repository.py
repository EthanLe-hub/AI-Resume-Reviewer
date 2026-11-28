from datetime import datetime, timezone
from typing import Optional

import httpx
import logging

from config import require_supabase_config

logger = logging.getLogger(__name__)


class ReviewRepository:
    def __init__(self) -> None:
        self.base_url, self.service_key = require_supabase_config()

    @property
    def headers(self) -> dict[str, str]:
        return {"apikey": self.service_key, "Authorization": f"Bearer {self.service_key}"}

    async def create(self, *, user_id: str, job_description: str, analysis: dict,
                     pdf_bytes: bytes, pdf_name: str) -> dict:
        filename = "".join(character for character in pdf_name if character.isalnum() or character in ".-_")
        storage_path = f"{user_id}/{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}-{filename or 'resume.pdf'}"
        async with httpx.AsyncClient(timeout=30) as client:
            upload = await client.post(
                f"{self.base_url}/storage/v1/object/resumes/{storage_path}",
                headers={**self.headers, "Content-Type": "application/pdf", "x-upsert": "false"},
                content=pdf_bytes,
            )
            upload.raise_for_status()
            try:
                response = await client.post(
                    f"{self.base_url}/rest/v1/reviews",
                    headers={**self.headers, "Content-Type": "application/json", "Prefer": "return=representation"},
                    json={"user_id": user_id, "job_description": job_description, "analysis": analysis, "pdf_path": storage_path},
                )
                response.raise_for_status()
                return response.json()[0]
            except Exception:
                try:
                    await self.delete_pdf(storage_path, client=client)
                except Exception:
                    logger.exception("Failed to clean up uploaded resume object")
                raise

    async def delete_pdf(self, path: str, *, client: Optional[httpx.AsyncClient] = None) -> None:
        owns_client = client is None
        active_client = client or httpx.AsyncClient(timeout=10)
        try:
            response = await active_client.delete(
                f"{self.base_url}/storage/v1/object/resumes/{path}", headers=self.headers
            )
            response.raise_for_status()
        finally:
            if owns_client:
                await active_client.aclose()

    async def list_for_user(self, user_id: str) -> list[dict]:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"{self.base_url}/rest/v1/reviews", headers=self.headers,
                params={"user_id": f"eq.{user_id}", "select": "id,created_at,analysis,job_description", "order": "created_at.desc"},
            )
            response.raise_for_status()
            return response.json()

    async def get_for_user(self, review_id: str, user_id: str) -> Optional[dict]:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"{self.base_url}/rest/v1/reviews", headers=self.headers,
                params={"id": f"eq.{review_id}", "user_id": f"eq.{user_id}", "select": "id,created_at,analysis,job_description,pdf_path", "limit": "1"},
            )
            response.raise_for_status()
            rows = response.json()
            return rows[0] if rows else None

    async def signed_pdf_url(self, path: str) -> str:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                f"{self.base_url}/storage/v1/object/sign/resumes/{path}", headers={**self.headers, "Content-Type": "application/json"},
                json={"expiresIn": 3600},
            )
            response.raise_for_status()
            return f"{self.base_url}/storage/v1{response.json()['signedURL']}"
