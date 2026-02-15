from fastapi import APIRouter, Depends, Query
from app.core.security import get_current_user
from app.models.user import User
from app.services.market_data import get_market_data_service
from app.schemas.schemas import QuoteResponse, BarResponse

router = APIRouter(prefix="/market", tags=["market-data"])


@router.get("/quote/{symbol}", response_model=QuoteResponse)
async def get_quote(symbol: str, user: User = Depends(get_current_user)):
    mds = get_market_data_service()
    quote = await mds.get_quote(symbol.upper())
    return QuoteResponse(**quote)


@router.get("/quotes")
async def get_multi_quotes(
    symbols: str = Query(..., description="Comma-separated symbols"),
    user: User = Depends(get_current_user),
):
    mds = get_market_data_service()
    sym_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]
    quotes = await mds.get_multi_quotes(sym_list)
    return quotes


@router.get("/bars/{symbol}", response_model=list[BarResponse])
async def get_bars(
    symbol: str,
    timeframe: str = "1Min",
    limit: int = 100,
    user: User = Depends(get_current_user),
):
    mds = get_market_data_service()
    bars = await mds.get_bars(symbol.upper(), timeframe, limit)
    return [BarResponse(**b) for b in bars]
