import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exception_handlers import http_exception_handler
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from .config import Settings
from .routes import router
from .store import Store

HTTP_ERRORS_VI = {
    "Thread not found": "Không tìm thấy cuộc trò chuyện.",
    "This thread already has a response in progress": "Chatbot đang trả lời trong cuộc trò chuyện này.",
    "Unarchive the thread before sending a message": "Hãy khôi phục cuộc trò chuyện trước khi gửi tin nhắn.",
    "Message ID already used for different content": "Mã tin nhắn này đã được dùng cho nội dung khác.",
    "Only the latest failed message can be retried": "Bạn chỉ có thể gửi lại tin nhắn lỗi gần nhất.",
    "History changed; reload the thread before sending": "Lịch sử đã thay đổi. Hãy tải lại cuộc trò chuyện.",
    "Chat database unavailable": "Không kết nối được cơ sở dữ liệu hội thoại.",
}
HTTP_ERRORS_EN = {
    "Thiếu cấu hình Neo4j phía backend.": "Neo4j is not configured on the backend.",
    "Không tải được graph AuraDB. Kiểm tra kết nối Neo4j phía backend.": "Could not load the AuraDB graph. Check the backend Neo4j connection.",
}


def localized_detail(request, detail):
    locale = request.headers.get("accept-language", "").lower()
    if isinstance(detail, str):
        if locale.startswith("vi"):
            return HTTP_ERRORS_VI.get(detail, detail)
        if locale.startswith("en"):
            return HTTP_ERRORS_EN.get(detail, detail)
    return detail


def create_app(settings: Settings | None = None):
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app):
        app.state.store = await run_in_threadpool(Store, settings)
        yield
        await run_in_threadpool(app.state.store.engine.dispose)

    app = FastAPI(title="Weconomy Chat API", lifespan=lifespan)
    app.state.settings = settings
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, exc):
        logging.error("Chat database operation failed (%s)", type(exc).__name__)
        return JSONResponse(
            {"detail": localized_detail(request, "Chat database unavailable")}, status_code=503
        )

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        exc.detail = localized_detail(request, exc.detail)
        return await http_exception_handler(request, exc)

    app.include_router(router)

    return app


app = create_app()
