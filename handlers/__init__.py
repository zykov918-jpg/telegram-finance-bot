from .common import router as common_router
from .settings.handlers import router as settings_router
from .directory.handlers import router as directory_router
from .booking.handlers import router as booking_router
from .accounting.handlers import router as accounting_router
from .reports.handlers import router as reports_router

# Собираем все роутеры в один список
routers = [
    common_router,
    settings_router,
    directory_router, 
    booking_router,
    accounting_router,
    reports_router,
]
