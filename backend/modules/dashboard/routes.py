from fastapi import APIRouter

from modules.dashboard import repository as repo

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/")
def get_dashboard():
    return repo.get_kpis()
