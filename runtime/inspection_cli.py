"""Read-only CLI for the static PE preparation report. Never executes input."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from pecheck import MAX_FILE, Rejected, Unsupported, require
from peresolve import MAX_CATALOG_BYTES, MAX_MODULES, module_key
from runtime.preparation import prepare_application
from runtime.plan_verification import verify_load_plan

REPORT_VERSION = 1


def read_image(path, limit):
    with Path(path).open('rb') as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, 'input byte limit')
    return data


def read_catalog(entries):
    require(len(entries) <= MAX_MODULES, 'catalog module limit')
    catalog = {}
    remaining = MAX_CATALOG_BYTES
    for entry in entries:
        name, separator, path = entry.partition('=')
        require(bool(separator and path), 'expected DLL=PATH')
        key = module_key(name)
        require(key not in catalog, 'duplicate catalog module')
        data = read_image(path, min(MAX_FILE, remaining))
        remaining -= len(data)
        catalog[key] = data
    return catalog


def inspect(executable, catalog):
    result = prepare_application(executable, catalog)
    report = {
        'report_version': REPORT_VERSION,
        'status': result.status,
        'reason': result.reason,
        'executable_sha256': result.executable_sha256,
        'profile': result.compatibility.profile,
        'modules': [asdict(module) for module in result.compatibility.modules],
        'imports': [asdict(item) for item in result.compatibility.imports],
        'unresolved_import_count': len(result.compatibility.unresolved_imports),
        'static_model': None,
        'execution_allowed': False,
    }
    if result.static_plan is not None:
        verification = verify_load_plan(result.static_plan, executable, catalog)
        report['static_model'] = {
            'modules': [asdict(module) for module in result.static_plan.modules],
            'verification': asdict(verification),
        }
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', help='PE file to inspect, not execute')
    parser.add_argument('--dll', action='append', default=[], metavar='NAME=PATH',
                        help='explicit dependency; no automatic search')
    args = parser.parse_args(argv)
    try:
        executable = read_image(args.executable, MAX_FILE)
        catalog = read_catalog(args.dll)
        report = inspect(executable, catalog)
        code = {'static_model_ready': 0, 'runtime_binding_required': 3,
                'unresolved_imports': 3, 'static_plan_rejected': 1}[report['status']]
    except Unsupported as error:
        report = {'report_version': REPORT_VERSION, 'status': 'unsupported_profile',
                  'reason': str(error), 'execution_allowed': False}
        code = 3
    except (Rejected, OSError) as error:
        report = {'report_version': REPORT_VERSION, 'status': 'rejected',
                  'reason': str(error), 'execution_allowed': False}
        code = 1
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return code


if __name__ == '__main__':
    sys.exit(main())
