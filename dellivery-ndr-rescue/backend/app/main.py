import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Base, engine, get_db
from app.models import Conversation, TMSOperation
from app.integrations.tms_client import TMSAPIError, TMSClient
from app.services.conversation_manager import ConversationManager
from app.services.operation_journal import IdempotencyConflict
from app.services.tms_executor import (
    TMSExecutionError,
    execute_confirmed_operation,
)

IST = ZoneInfo("Asia/Kolkata")
TMS_READ_TIMEOUT = 25


# ==========================================
# REQUEST MODELS
# ==========================================

class StartConversationRequest(BaseModel):
    conversation_id: str = Field(min_length=1, max_length=100)
    awb: str = Field(min_length=1, max_length=100)


class MessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    proposed_action: str | None = None
    slots: dict = Field(default_factory=dict)


# ==========================================
# APPLICATION LIFESPAN
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create Dellivery schema and missing tables.
    # Existing RAG tables and data remain untouched.
    with engine.begin() as connection:
        connection.execute(
            text("CREATE SCHEMA IF NOT EXISTS dellivery")
        )

        Base.metadata.create_all(bind=connection)

    app.state.tms = TMSClient(
        settings.tms_base_url,
        settings.tms_api_key,
    )

    app.state.conversations = ConversationManager()

    yield

    await app.state.tms.close()


app = FastAPI(
    title="Dellivery NDR Rescue API",
    version="0.3.3",
    lifespan=lifespan,
)


# ==========================================
# CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://dellivery-ndr-rescue-dnxx.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# ROOT AND HEALTH
# ==========================================

@app.get("/")
async def root():
    return {
        "project": "Dellivery NDR Rescue",
        "status": "running",
        "version": "0.3.3",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


# ==========================================
# TMS OPERATIONS JOURNAL - READ ONLY
# ==========================================

@app.get("/api/operations")
def list_operations(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(
        default=None,
        pattern="^(pending|succeeded|failed|unknown)$",
    ),
    db: Session = Depends(get_db),
):
    """
    Return paginated TMS operation history.

    Optional status filter:
    pending, succeeded, failed, unknown.

    The response deliberately excludes:
    - idempotency_key
    - request_hash
    - request_payload
    """

    # Count operations matching the optional filter.
    count_query = (
        select(func.count())
        .select_from(TMSOperation)
    )

    if status:
        count_query = count_query.where(
            TMSOperation.status == status
        )

    total = db.execute(count_query).scalar_one()

    # Count every operation status across the full journal.
    status_rows = db.execute(
        select(
            TMSOperation.status,
            func.count(TMSOperation.id),
        ).group_by(TMSOperation.status)
    ).all()

    summary = {
        "pending": 0,
        "succeeded": 0,
        "failed": 0,
        "unknown": 0,
    }

    for operation_status, operation_count in status_rows:
        if operation_status in summary:
            summary[operation_status] = operation_count

    # Retrieve the requested page.
    query = select(TMSOperation)

    if status:
        query = query.where(
            TMSOperation.status == status
        )

    query = (
        query
        .order_by(
            TMSOperation.created_at.desc(),
            TMSOperation.id.desc(),
        )
        .offset((page - 1) * per_page)
        .limit(per_page)
    )

    operations = db.execute(query).scalars().all()

    return {
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (
            (total + per_page - 1) // per_page
        ),
        "summary": summary,
        "operations": [
            {
                "id": operation.id,
                "awb": operation.awb,
                "action": operation.action,
                "endpoint_action": operation.endpoint_action,
                "conversation_id": operation.conversation_id,
                "status": operation.status,
                "tms_http_status": operation.tms_http_status,
                "error_code": operation.error_code,
                "created_at": (
                    operation.created_at.isoformat()
                    if operation.created_at
                    else None
                ),
                "updated_at": (
                    operation.updated_at.isoformat()
                    if operation.updated_at
                    else None
                ),
                "completed_at": (
                    operation.completed_at.isoformat()
                    if operation.completed_at
                    else None
                ),
            }
            for operation in operations
        ],
    }


# ==========================================
# NDR SHIPMENTS - PAGINATED
# ==========================================

@app.get("/api/shipments/ndr")
async def list_ndr(
    status: str = Query(
        default="open",
        pattern="^(open|closed)$",
    ),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=50, ge=1, le=100),
):
    try:
        result = await asyncio.wait_for(
            app.state.tms.get_ndr(
                status=status,
                page=page,
                per_page=per_page,
            ),
            timeout=TMS_READ_TIMEOUT,
        )

        events = result.get(
            "items",
            result.get("data", []),
        )

        if not isinstance(events, list):
            raise TMSAPIError("Invalid NDR response format")

        return {
            "count": len(events),
            "total": result.get("total", len(events)),
            "page": page,
            "per_page": per_page,
            "next_page": result.get("next_page"),
            "events": events,
        }

    except asyncio.TimeoutError as error:
        raise HTTPException(
            status_code=504,
            detail="TMS NDR request timed out. Please retry.",
        ) from error

    except TMSAPIError as error:
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve NDR events from TMS.",
        ) from error


# ==========================================
# SHIPMENT DETAILS
# ==========================================

@app.get("/api/shipments/{awb}")
async def shipment(awb: str):
    if not awb.strip():
        raise HTTPException(
            status_code=422,
            detail="AWB is required.",
        )

    try:
        result = await asyncio.wait_for(
            app.state.tms.get_shipment(awb.strip()),
            timeout=TMS_READ_TIMEOUT,
        )

        return result

    except asyncio.TimeoutError as error:
        raise HTTPException(
            status_code=504,
            detail="TMS shipment request timed out.",
        ) from error

    except TMSAPIError as error:
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve shipment from TMS.",
        ) from error


# ==========================================
# START CONVERSATION
# ==========================================

@app.post("/api/conversations")
async def start_conversation(
    request: StartConversationRequest,
    db: Session = Depends(get_db),
):
    manager = app.state.conversations

    try:
        state = manager.start_conversation(
            db=db,
            conversation_id=request.conversation_id,
            awb=request.awb.strip(),
        )

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Conversation ID already exists.",
        ) from error

    return {
        "status": "started",
        "conversation_id": state.conversation_id,
        "awb": state.awb,
    }


# ==========================================
# CUSTOMER MESSAGES
# ==========================================

@app.post("/api/conversations/{conversation_id}/messages")
async def process_customer_message(
    conversation_id: str,
    request: MessageRequest,
    db: Session = Depends(get_db),
):
    manager = app.state.conversations

    state = manager.get_conversation(
        db=db,
        conversation_id=conversation_id,
    )

    if state is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )

    if state.opted_out:
        return {
            "status": "opted_out",
            "reply": "",
            "execute_action": None,
        }

    result = manager.process_message(
        db=db,
        conversation_id=conversation_id,
        message=request.message,
        proposed_action=request.proposed_action,
        slots=request.slots,
    )

    action = result.get("execute_action")

    if not action:
        return result

    # ======================================
    # STOP / OPT OUT
    # ======================================

    if action == "opt_out":
        try:
            execution = await execute_confirmed_operation(
                db,
                app.state.tms,
                awb=state.awb,
                action="opt_out",
                data={},
                confirmed=True,
                conversation_id=conversation_id,
            )

            return {
                "status": "opted_out",
                "reply": result.get("reply", ""),
                "execution": execution,
            }

        except TMSExecutionError as error:
            raise HTTPException(
                status_code=502,
                detail=(
                    "Messaging is suppressed locally. "
                    "TMS opt-out outcome is uncertain; "
                    "operations must reconcile it."
                ),
            ) from error

        except IdempotencyConflict as error:
            raise HTTPException(
                status_code=409,
                detail="TMS opt-out idempotency conflict.",
            ) from error

    # ======================================
    # NON-WRITE ACTIONS
    # ======================================

    if action in {
        "no_promise",
        "redirect",
        "no_reply",
        "close_politely",
    }:
        return result

    # ======================================
    # ADDRESS UPDATE NOT YET IMPLEMENTED
    # ======================================

    if action == "address_update":
        raise HTTPException(
            status_code=501,
            detail=(
                "Address updates are not enabled yet. "
                "Pincode serviceability validation is required first."
            ),
        )

    # ======================================
    # VALIDATE SUPPORTED TMS ACTION
    # ======================================

    if action not in {"reattempt", "prepaid", "rto"}:
        raise HTTPException(
            status_code=400,
            detail="Unsupported TMS action.",
        )

    slots = result.get("slots") or {}

    try:

        # ----------------------------------
        # REATTEMPT DELIVERY
        # ----------------------------------

        if action == "reattempt":
            day_offset = slots.get("day_offset")

            if (
                not isinstance(day_offset, int)
                or isinstance(day_offset, bool)
                or not 0 <= day_offset <= 3
            ):
                raise ValueError(
                    "Invalid reattempt day offset."
                )

            delivery_date = (
                datetime.now(IST).date()
                + timedelta(days=day_offset)
            )

            data = {
                "date": delivery_date.isoformat(),
                "slot": slots.get("slot"),
                "note": slots.get("note", ""),
            }

        # ----------------------------------
        # PREPAID CONVERSION
        # ----------------------------------

        elif action == "prepaid":
            data = {}

        # ----------------------------------
        # RETURN TO ORIGIN
        # ----------------------------------

        else:
            reason = slots.get("reason")

            if (
                not isinstance(reason, str)
                or not reason.strip()
            ):
                raise ValueError("RTO reason is required.")

            data = {
                "reason": reason.strip(),
            }

        # ----------------------------------
        # EXECUTE THROUGH OPERATION JOURNAL
        # ----------------------------------

        execution = await execute_confirmed_operation(
            db,
            app.state.tms,
            awb=state.awb,
            action=action,
            data=data,
            confirmed=True,
            conversation_id=conversation_id,
        )

        operation_status = execution.get("status")

        # Never clear confirmation for an unresolved operation.
        if operation_status != "succeeded":
            raise HTTPException(
                status_code=409,
                detail=(
                    "The TMS operation is not confirmed successful. "
                    "The conversation confirmation has been preserved. "
                    "Operations review is required before retrying."
                ),
            )

        # ----------------------------------
        # CLEAR CONFIRMATION AFTER SUCCESS
        # ----------------------------------

        manager.clear_pending_confirmation(
            db=db,
            conversation_id=conversation_id,
            expected_action=action,
        )

        return {
            "status": "action_processed",
            "reply": result.get("reply"),
            "execution": execution,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    except TMSExecutionError as error:
        raise HTTPException(
            status_code=502,
            detail=str(error),
        ) from error

    except IdempotencyConflict as error:
        raise HTTPException(
            status_code=409,
            detail="Idempotency conflict. Operations review required.",
        ) from error
