"""Unified, non-executable preparation report for the current laboratory profile."""
from dataclasses import dataclass, field
from hashlib import sha256

from pecheck import Rejected, require
from runtime.api_diagnostics import CompatibilityReport, diagnose_imports
from runtime.load_plan import LoadPlan, prepare_load_plan


@dataclass(frozen=True)
class PreparationReport:
    executable_sha256: str
    compatibility: CompatibilityReport
    static_plan: LoadPlan | None
    status: str
    reason: str | None
    execution_allowed: bool = field(default=False, init=False)


def prepare_application(executable, catalog):
    """Combine static import coverage and model linking, without running code.

    Runtime names are not concrete DLL addresses. A model requiring them
    cannot be linked by the existing catalog-only linker. Keep that case
    separate from missing imports and from a completed static model.
    """
    require(type(executable) is bytes and type(catalog) is dict,
            'immutable executable and explicit catalog required')
    snapshot = dict(catalog)
    compatibility = diagnose_imports(executable, snapshot)
    identity = sha256(executable).hexdigest()

    if compatibility.unresolved_imports:
        return PreparationReport(identity, compatibility, None,
                                 'unresolved_imports', 'one or more imports unresolved')
    if any(item.status == 'laboratory_api' for item in compatibility.imports):
        return PreparationReport(identity, compatibility, None,
                                 'runtime_binding_required',
                                 'known API names require a separate runtime binding contract')
    try:
        model = prepare_load_plan(executable, snapshot)
    except Rejected as error:
        return PreparationReport(identity, compatibility, None,
                                 'static_plan_rejected', str(error))
    return PreparationReport(identity, compatibility, model, 'static_model_ready', None)
