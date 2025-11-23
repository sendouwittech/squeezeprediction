"""Legacy ticker endpoint (redirects to /squeeze/ticker/{symbol})"""
from fastapi import APIRouter
from fastapi.responses import RedirectResponse

router = APIRouter()


@router.get("/{symbol}")
async def get_ticker(symbol: str):
    """Redirect to /squeeze/ticker/{symbol}"""
    return RedirectResponse(url=f"/squeeze/ticker/{symbol}")
