"""FastAPI application for the Company Policy Q&A Assistant."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.rag.qa_service import PolicyQAService
from app.schemas.api import AskRequest, AskResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize shared resources once when the application starts."""

    logger.info("Initializing Policy QA service...")

    app.state.qa_service = PolicyQAService()

    logger.info("Policy QA service initialized successfully.")

    yield

    logger.info("Shutting down Policy QA service.")


app = FastAPI(
    title="Company Policy Q&A Assistant",
    description=(
        "A retrieval-augmented generation API for answering "
        "employee questions using company policy documents."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    """Return validation errors in the required API format."""

    errors = exc.errors()

    message = (
        errors[0].get("msg", "Invalid request.")
        if errors
        else "Invalid request."
    )

    return JSONResponse(
        status_code=422,
        content={"error": message},
    )


@app.get("/health")
async def health():
    """Health check endpoint."""

    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
async def ask_question(
    payload: AskRequest,
    request: Request,
):
    """Answer a question using company policy documents."""

    try:
        qa_service = request.app.state.qa_service

        result = qa_service.ask(payload.question)

        return result

    except Exception:
        logger.exception("Failed to process policy question.")

        return JSONResponse(
            status_code=500,
            content={
                "error": (
                    "An internal error occurred while "
                    "processing the question."
                )
            },
        )
