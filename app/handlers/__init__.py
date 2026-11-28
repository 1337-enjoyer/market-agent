from aiogram import Router

from .start import router as start_router
from .echo import router as echo_router

main_router = Router(name="main_router")

main_router.include_routers(
    start_router,
    echo_router,
)
