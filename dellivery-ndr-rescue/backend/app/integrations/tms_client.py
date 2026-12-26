
import asyncio
import hashlib
import json
import random
import time

from collections import deque
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from app.config import settings


class TMSAPIError(Exception):
    """Raised when the TMS API request fails."""
    pass


class AsyncRateLimiter:
    """Sliding-window API rate limiter."""

    def __init__(self, max_requests=28, period=60):
        self.max_requests = max_requests
        self.period = period
        self.timestamps = deque()
        self.lock = asyncio.Lock()

    async def acquire(self):
        while True:
            async with self.lock:
                now = time.monotonic()

                while (
                    self.timestamps
                    and now - self.timestamps[0] >= self.period
                ):
                    self.timestamps.popleft()

                if len(self.timestamps) < self.max_requests:
                    self.timestamps.append(now)
                    return

                wait_time = (
                    self.period - (now - self.timestamps[0])
                )

            await asyncio.sleep(max(wait_time, 0.1))


def validate_reattempt_date(date_string):
    requested = datetime.strptime(
        date_string, "%Y-%m-%d"
    ).date()

    today = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).date()

    if requested < today:
        raise ValueError("Delivery date cannot be in the past")

    if requested > today + timedelta(days=3):
        raise ValueError("Delivery date cannot exceed 3 days ahead")

    if requested.weekday() == 6:
        raise ValueError("Sunday delivery is not allowed")

    return True


class TMSClient:

    def __init__(
        self,
        base_url: str,
        api_key: str,
        max_retries: int = 5,
    ):
        self.max_retries = max_retries

        self.limiter = AsyncRateLimiter(
            max_requests=28,
            period=60,
        )

        self.client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            timeout=httpx.Timeout(20.0),
        )

    async def close(self):
        await self.client.aclose()

    # ==========================
    # IDEMPOTENCY
    # ==========================

    @staticmethod
    def idempotency_key(awb, action, payload):
        canonical = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
        )

        digest = hashlib.sha256(
            f"{awb}:{action}:{canonical}".encode()
        ).hexdigest()

        return f"ndr-{digest}"

    # ==========================
    # RETRY-AFTER
    # ==========================

    @staticmethod
    def retry_after_seconds(value):
        if not value:
            return None

        try:
            return max(float(value), 0)

        except ValueError:
            try:
                retry_date = parsedate_to_datetime(value)

                if retry_date.tzinfo is None:
                    retry_date = retry_date.replace(
                        tzinfo=timezone.utc
                    )

                return max(
                    (
                        retry_date -
                        datetime.now(timezone.utc)
                    ).total_seconds(),
                    0,
                )

            except (TypeError, ValueError, OverflowError):
                return None

    # ==========================
    # MAIN REQUEST METHOD
    # ==========================

    async def request(
        self,
        method,
        path,
        params=None,
        payload=None,
        idempotency_key=None,
    ) -> dict[str, Any]:
        """
        Send a TMS request.

        GET, HEAD and OPTIONS are read-only methods.

        All other methods are blocked unless:
        - TMS_DRY_RUN=false
        - TMS_WRITE_ENABLED=true

        Read-only methods may be retried.
        Write methods are never automatically replayed.
        """

        method = method.upper()

        # ======================================
        # CENTRAL TMS WRITE SAFETY GUARD
        # ======================================

        read_only_methods = {"GET", "HEAD", "OPTIONS"}

        if method not in read_only_methods:

            # Dry-run always blocks direct HTTP writes.
            if settings.tms_dry_run:
                raise TMSAPIError(
                    "TMS dry-run mode is enabled. "
                    "No write request was sent."
                )

            # Real writes require explicit permission.
            if not settings.tms_write_enabled:
                raise TMSAPIError(
                    "TMS writes are disabled. "
                    "No write request was sent."
                )

        headers = {}

        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        retryable_method = method in read_only_methods
        max_attempts = (
            self.max_retries + 1
            if retryable_method
            else 1
        )

        for attempt in range(max_attempts):
            await self.limiter.acquire()

            try:
                response = await self.client.request(
                    method,
                    path,
                    params=params,
                    json=payload,
                    headers=headers,
                )

                if response.status_code in (
                    429, 500, 502, 503, 504
                ):
                    if (
                        not retryable_method
                        or attempt == max_attempts - 1
                    ):
                        raise TMSAPIError(
                            f"TMS request returned HTTP "
                            f"{response.status_code}; "
                            "write outcome may require reconciliation."
                        )

                    retry_after = self.retry_after_seconds(
                        response.headers.get("Retry-After")
                    )

                    delay = (
                        retry_after
                        if retry_after is not None
                        else min(2 ** attempt, 30)
                        + random.uniform(0, 0.5)
                    )

                    await asyncio.sleep(delay)
                    continue

                response.raise_for_status()

                if not response.content:
                    return {}

                try:
                    data = response.json()

                except (ValueError, json.JSONDecodeError) as error:
                    raise TMSAPIError(
                        "TMS returned an invalid JSON response."
                    ) from error

                if not isinstance(data, dict):
                    raise TMSAPIError(
                        "TMS returned an unexpected response format."
                    )

                return data

            except (httpx.TimeoutException, httpx.NetworkError) as error:

                if not retryable_method:
                    raise TMSAPIError(
                        "TMS write request outcome is uncertain "
                        "after a network failure; do not retry "
                        "automatically. Reconcile the operation first."
                    ) from error

                if attempt == max_attempts - 1:
                    raise TMSAPIError(
                        "TMS network failure after read retries."
                    ) from error

                await asyncio.sleep(
                    min(2 ** attempt, 30)
                    + random.uniform(0, 0.5)
                )

            except httpx.HTTPStatusError as error:
                raise TMSAPIError(
                    f"TMS HTTP error: {error.response.status_code}"
                ) from error

        raise TMSAPIError("TMS request failed")

    # ==========================
    # NDR OPERATIONS
    # ==========================

    async def get_ndr(
        self,
        status="open",
        page=1,
        per_page=50,
    ):
        return await self.request(
            "GET",
            "/v1/ndr",
            params={
                "status": status,
                "page": page,
                "per_page": per_page,
            },
        )

    async def get_ndr_by_awb(self, awb):
        return await self.request(
            "GET",
            "/v1/ndr",
            params={"awb": awb},
        )

    async def get_all_ndr(
        self,
        status="open",
        per_page=50,
    ):
        page = 1
        events = []
        seen_pages = set()

        while page is not None:

            if page in seen_pages:
                raise TMSAPIError(
                    "Pagination loop detected"
                )

            seen_pages.add(page)

            result = await self.get_ndr(
                status=status,
                page=page,
                per_page=per_page,
            )

            items = result.get(
                "items",
                result.get("data", []),
            )

            if not isinstance(items, list):
                raise TMSAPIError(
                    "Invalid NDR response"
                )

            events.extend(items)

            next_page = result.get("next_page")

            page = (
                int(next_page)
                if next_page is not None
                else None
            )

        return events

    # ==========================
    # SHIPMENT
    # ==========================

    async def get_shipment(self, awb):
        return await self.request(
            "GET",
            f"/v1/shipments/{awb}",
        )

    # ==========================
    # WRITE HELPER
    # ==========================

    async def write(self, awb, action, payload):
        key = self.idempotency_key(
            awb,
            action,
            payload,
        )

        return await self.request(
            "POST",
            f"/v1/shipments/{awb}/{action}",
            payload=payload,
            idempotency_key=key,
        )

    # ==========================
    # REATTEMPT
    # ==========================

    async def schedule_reattempt(
        self,
        awb,
        date,
        slot,
        note="",
    ):
        validate_reattempt_date(date)

        if slot not in (
            "morning",
            "afternoon",
            "evening",
        ):
            raise ValueError("Invalid delivery slot")

        return await self.write(
            awb,
            "reattempt",
            {
                "date": date,
                "slot": slot,
                "note": note,
            },
        )

    # ==========================
    # ADDRESS UPDATE
    # ==========================

    async def update_address(
        self,
        awb,
        line1,
        landmark,
        city,
        pincode,
    ):
        return await self.write(
            awb,
            "address",
            {
                "line1": line1,
                "landmark": landmark,
                "city": city,
                "pincode": str(pincode),
            },
        )

    # ==========================
    # PAYMENT MODE
    # ==========================

    async def switch_to_prepaid(self, awb):
        return await self.write(
            awb,
            "payment-mode",
            {"mode": "prepaid"},
        )

    # ==========================
    # RTO
    # ==========================

    async def confirm_rto(self, awb, reason):
        return await self.write(
            awb,
            "rto",
            {"reason": reason},
        )

    # ==========================
    # OPT OUT
    # ==========================

    async def opt_out(self, awb):
        return await self.write(
            awb,
            "opt-out",
            {},
        )

    # ==========================
    # PINCODE
    # ==========================

    async def check_pincode(self, pincode):
        return await self.request(
            "GET",
            f"/v1/pincodes/{pincode}",
        )

    # ==========================
    # CREATE TEST NDR
    # ==========================

    async def create_test_ndr(
        self,
        reason_code,
        language,
        customer_name,
    ):
        return await self.request(
            "POST",
            "/v1/sandbox/ndr",
            payload={
                "reason_code": reason_code,
                "language": language,
                "customer_name": customer_name,
            },
        )

    # ==========================
    # WEBHOOK REGISTRATION
    # ==========================

    async def register_webhook(self, url):
        return await self.request(
            "POST",
            "/v1/webhooks",
            payload={"url": url},
        )
