"""Prepare anthropic synthetic export → record → compile, entirely offline.
Cost: $0. Runtime: typically <10 seconds. For the audit CLI, see docs/audit.md.
"""

from _audit_fixture import main

if __name__ == "__main__":
    main("anthropic")
