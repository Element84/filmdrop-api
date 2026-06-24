from __future__ import annotations

from fastapi import APIRouter

from filmdrop.api.models.workflows import WorkflowsLandingPage
from filmdrop.api.tags import Tags

from .definitions import router as definitions_router
from .instances import router as instances_router
from .logs import router as logs_router
from .metrics import router as metrics_router
from .runs import router as runs_router
from .sources import router as sources_router

router: APIRouter = APIRouter()
LANDING_PAGE = WorkflowsLandingPage()


@router.get(
    '',
    tags=[Tags.WORKFLOWS],
)
def get_workflows_landing_page() -> WorkflowsLandingPage:
    return LANDING_PAGE


router.include_router(definitions_router, prefix='/definitions')
router.include_router(instances_router, prefix='/instances')
router.include_router(metrics_router, prefix='/metrics')
router.include_router(logs_router, prefix='/logs')
router.include_router(runs_router, prefix='/runs')
router.include_router(sources_router, prefix='/sources')
