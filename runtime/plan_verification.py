"""Reproduce a static load plan from its source bytes and compare it.

This verifies consistency, not authenticity, Windows compatibility or safety
of executing the image. No native mappings or execution are performed.
"""
from dataclasses import dataclass, field
from hashlib import sha256

from pebind import Linked, Patch, MAX_TOTAL_IMAGE
from pecheck import require
from pemap import Layout, MAX_MODEL
from peresolve import MAX_MODULES, MAX_WORK
from runtime.load_plan import LoadPlan, ModuleDescription, prepare_load_plan


@dataclass(frozen=True)
class VerificationResult:
    module_count: int
    image_bytes: int
    import_count: int
    execution_allowed: bool = field(default=False, init=False)


def _check_shape(candidate):
    require(type(candidate) is LoadPlan and candidate.execution_allowed is False,
            'non-executable load plan required')
    require(type(candidate.modules) is tuple
            and 1 <= len(candidate.modules) <= MAX_MODULES + 1,
            'module count')
    require(all(type(item) is ModuleDescription for item in candidate.modules),
            'module description type')
    linked = candidate.linked
    require(type(linked) is Linked and linked.execution_allowed is False,
            'non-executable linked model required')
    require(type(linked.images) is tuple and len(linked.images) == len(candidate.modules),
            'image count')
    require(type(linked.patches) is tuple and len(linked.patches) <= MAX_WORK,
            'patch count')
    require(all(type(item) is Patch for item in linked.patches), 'patch type')
    total = 0
    for item in linked.images:
        require(type(item) is tuple and len(item) == 2, 'image record')
        name, layout = item
        require(type(name) is str and type(layout) is Layout, 'image record type')
        require(layout.execution_allowed is False and type(layout.data) is bytes,
                'non-executable immutable image required')
        require(0 < len(layout.data) <= MAX_MODEL, 'image size')
        total += len(layout.data)
        require(total <= MAX_TOTAL_IMAGE, 'total image budget')
    return total


def verify_load_plan(candidate, executable, catalog, *, reserved=()):
    """Rebuild with the same explicit inputs and reject any inconsistency.

    The caller must supply the original hypothetical reserved ranges.
    No trust is placed in hashes, addresses or model bytes stored in candidate.
    This is repeatability verification with the same parser/linker, not an
    independent implementation or a cryptographic signature check.
    """
    total = _check_shape(candidate)
    require(type(executable) is bytes and type(catalog) is dict,
            'immutable executable and explicit catalog required')
    require(candidate.modules[0].source_sha256 == sha256(executable).hexdigest(),
            'executable identity mismatch')
    reproduced = prepare_load_plan(executable, catalog, reserved=reserved)
    require(candidate.modules == reproduced.modules, 'module descriptions differ')
    require(candidate.linked.patches == reproduced.linked.patches, 'import patches differ')
    require(candidate.linked.images == reproduced.linked.images, 'image layouts differ')
    return VerificationResult(len(candidate.modules), total, len(candidate.linked.patches))
