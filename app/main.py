from fastapi import FastAPI

from app.middleware import RequestIdMiddleware
from app.routes.audit import router as audit_router
from app.routes.auth import router as auth_router
from app.routes.orders import router as orders_router
from app.routes.refunds import router as refunds_router
from app.routes.tickets import drafts_router, router as tickets_router


app = FastAPI(
    title="AI-Powered Customer Support Platform",
    description="API for customer support and resolution management",
    version="0.1.0",
)

app.add_middleware(RequestIdMiddleware)

app.include_router(auth_router)
app.include_router(tickets_router)
app.include_router(drafts_router)
app.include_router(orders_router)
app.include_router(refunds_router)
app.include_router(audit_router)


@app.get("/")
def home():
    return {
        "message": "Customer Support Platform API is running",
        "version": "0.1.0",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
