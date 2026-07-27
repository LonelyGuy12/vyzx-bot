"""
utils/api.py
────────────────────────────────────────────────────────────────
Async HTTP client for the VyzX Academy backend.
All methods return (status_code: int, data: dict | list).
"""

import os
from typing import Any

import aiohttp

BASE_URL: str = os.getenv("VYZX_API_BASE_URL", "https://backend.vyzx.live")


class VyzxAPI:
    def __init__(self) -> None:
        self.base = BASE_URL.rstrip("/")

    # ── Internal ──────────────────────────────────────────────────
    async def _req(
        self,
        method: str,
        path: str,
        token: str | None = None,
        **kwargs: Any,
    ) -> tuple[int, Any]:
        headers: dict[str, str] = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        async with aiohttp.ClientSession() as session:
            async with session.request(
                method,
                f"{self.base}{path}",
                headers=headers,
                **kwargs,
            ) as resp:
                try:
                    data = await resp.json()
                except Exception:
                    data = await resp.text()
                return resp.status, data

    # ── Auth ──────────────────────────────────────────────────────
    async def login(self, email: str, password: str) -> tuple[int, Any]:
        """POST /api/v1/auth/login  (form-encoded)"""
        return await self._req(
            "POST",
            "/api/v1/auth/login",
            data={"username": email, "password": password},
        )

    async def register(self, email: str, password: str, full_name: str) -> tuple[int, Any]:
        """POST /api/v1/auth/register"""
        return await self._req(
            "POST",
            "/api/v1/auth/register",
            json={"email": email, "password": password, "full_name": full_name},
        )

    # ── Users ─────────────────────────────────────────────────────
    async def get_me(self, token: str) -> tuple[int, Any]:
        """GET /api/v1/users/me"""
        return await self._req("GET", "/api/v1/users/me", token=token)

    async def get_user_profile(self, user_id: str) -> tuple[int, Any]:
        """GET /api/v1/users/{user_id}/profile"""
        return await self._req("GET", f"/api/v1/users/{user_id}/profile")

    # ── Courses ───────────────────────────────────────────────────
    async def list_courses(
        self,
        token: str | None = None,
        search: str | None = None,
        category_id: str | None = None,
        level: str | None = None,
        is_free: bool | None = None,
        is_featured: bool | None = None,
        skip: int = 0,
        limit: int = 10,
    ) -> tuple[int, Any]:
        """GET /api/v1/courses/"""
        params: dict[str, Any] = {"skip": skip, "limit": limit}
        if search:
            params["search"] = search
        if category_id:
            params["category_id"] = category_id
        if level:
            params["level"] = level
        if is_free is not None:
            params["is_free"] = is_free
        if is_featured is not None:
            params["is_featured"] = is_featured
        return await self._req("GET", "/api/v1/courses/", token=token, params=params)

    async def get_course(self, course_id: str, token: str | None = None) -> tuple[int, Any]:
        """GET /api/v1/courses/{course_id}"""
        return await self._req("GET", f"/api/v1/courses/{course_id}", token=token)

    # ── Lessons ───────────────────────────────────────────────────
    async def list_lessons(
        self,
        course_id: str,
        token: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[int, Any]:
        """GET /api/v1/courses/{course_id}/lessons"""
        return await self._req(
            "GET",
            f"/api/v1/courses/{course_id}/lessons",
            token=token,
            params={"skip": skip, "limit": limit},
        )

    async def get_lesson(self, course_id: str, lesson_id: str, token: str | None = None) -> tuple[int, Any]:
        """GET /api/v1/courses/{course_id}/lessons/{lesson_id}"""
        return await self._req(
            "GET",
            f"/api/v1/courses/{course_id}/lessons/{lesson_id}",
            token=token,
        )

    # ── Quizzes ───────────────────────────────────────────────────
    async def list_quizzes(self, lesson_id: str, skip: int = 0, limit: int = 20) -> tuple[int, Any]:
        """GET /api/v1/lessons/{lesson_id}/quizzes"""
        return await self._req(
            "GET",
            f"/api/v1/lessons/{lesson_id}/quizzes",
            params={"skip": skip, "limit": limit},
        )

    async def get_quiz(self, quiz_id: str) -> tuple[int, Any]:
        """GET /api/v1/quizzes/{quiz_id}"""
        return await self._req("GET", f"/api/v1/quizzes/{quiz_id}")

    # ── Enrollments ───────────────────────────────────────────────
    async def list_my_enrollments(
        self,
        token: str,
        skip: int = 0,
        limit: int = 20,
        status: str | None = None,
    ) -> tuple[int, Any]:
        """GET /api/v1/my-enrollments"""
        params: dict[str, Any] = {"skip": skip, "limit": limit}
        if status:
            params["status"] = status
        return await self._req("GET", "/api/v1/my-enrollments", token=token, params=params)

    async def enroll(self, course_id: str, token: str) -> tuple[int, Any]:
        """POST /api/v1/enroll"""
        return await self._req("POST", "/api/v1/enroll", token=token, json={"course_id": course_id})

    async def check_enrollment(self, course_id: str, token: str) -> tuple[int, Any]:
        """GET /api/v1/check-enrollment/{course_id}"""
        return await self._req("GET", f"/api/v1/check-enrollment/{course_id}", token=token)

    async def cancel_enrollment(self, enrollment_id: str, token: str) -> tuple[int, Any]:
        """POST /api/v1/enrollments/{enrollment_id}/cancel"""
        return await self._req("POST", f"/api/v1/enrollments/{enrollment_id}/cancel", token=token)

    # ── Reviews ───────────────────────────────────────────────────
    async def list_reviews(
        self,
        course_id: str,
        skip: int = 0,
        limit: int = 10,
    ) -> tuple[int, Any]:
        """GET /api/v1/courses/{course_id}/reviews"""
        return await self._req(
            "GET",
            f"/api/v1/courses/{course_id}/reviews",
            params={"skip": skip, "limit": limit},
        )

    async def create_review(self, course_id: str, rating: int, comment: str, token: str) -> tuple[int, Any]:
        """POST /api/v1/courses/{course_id}/reviews"""
        return await self._req(
            "POST",
            f"/api/v1/courses/{course_id}/reviews",
            token=token,
            json={"rating": rating, "comment": comment},
        )

    # ── Categories ────────────────────────────────────────────────
    async def list_categories(self, skip: int = 0, limit: int = 100) -> tuple[int, Any]:
        """GET /api/v1/categories/"""
        return await self._req("GET", "/api/v1/categories/", params={"skip": skip, "limit": limit})

    # ── Tags ──────────────────────────────────────────────────────
    async def list_tags(self, skip: int = 0, limit: int = 100) -> tuple[int, Any]:
        """GET /api/v1/tags/"""
        return await self._req("GET", "/api/v1/tags/", params={"skip": skip, "limit": limit})

    # ── Notes ─────────────────────────────────────────────────────
    async def get_my_notes(self, token: str, skip: int = 0, limit: int = 100) -> tuple[int, Any]:
        """GET /api/v1/notes/my"""
        return await self._req("GET", "/api/v1/notes/my", token=token, params={"skip": skip, "limit": limit})

    async def get_notes_for_lesson(self, lesson_id: str, token: str) -> tuple[int, Any]:
        """GET /api/v1/notes/lesson/{lesson_id}"""
        return await self._req("GET", f"/api/v1/notes/lesson/{lesson_id}", token=token)

    async def create_note(self, lesson_id: str, content: str, token: str) -> tuple[int, Any]:
        """POST /api/v1/notes/"""
        return await self._req(
            "POST",
            "/api/v1/notes/",
            token=token,
            json={"lesson_id": lesson_id, "content": content},
        )


# Singleton used across all cogs
api = VyzxAPI()
