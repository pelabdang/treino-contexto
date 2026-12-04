#!/bin/bash
# Impede que uma tarefa seja concluída com testes falhando.
# Roda só a suíte da área alterada (economiza tempo e tokens); o CI roda tudo.
cd "$CLAUDE_PROJECT_DIR" || exit 0
LOG="${TMPDIR:-/tmp}"
mudou=$( { git diff --name-only HEAD; git diff --name-only origin/main...HEAD 2>/dev/null; git ls-files --others --exclude-standard; } | sort -u)
[ -z "$mudou" ] && exit 0
if echo "$mudou" | grep -qE '^(services/|tests/|packages/|pyproject.toml|uv.lock|conftest.py)'; then
    uv run pytest -q -x --tb=short > "$LOG/pytest.log" 2>&1; rc=$?
    if [ $rc -ne 0 ] && [ $rc -ne 5 ]; then # 5 = nenhum teste encontrado
        echo "Testes do backend falhando. Corrija antes de concluir:" >&2
        tail -15 "$LOG/pytest.log" >&2
        exit 2
    fi
fi
if [ -f apps/mobile/package.json ] && echo "$mudou" | grep -qE '^(apps/mobile/|packages/api-client/)'; then
    if ! npm test --prefix apps/mobile -- --watchAll=false > "$LOG/jest.log" 2>&1; then
        echo "Testes do app falhando. Corrija antes de concluir:" >&2
        tail -15 "$LOG/jest.log" >&2
        exit 2
    fi
fi
exit 0
