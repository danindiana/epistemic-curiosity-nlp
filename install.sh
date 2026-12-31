#!/usr/bin/env bash
set -euo pipefail

# Single-curl installer for Epistemic Curiosity NLP (ecnlp + ecnlp-mcp)
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/danindiana/epistemic-curiosity-nlp/main/install.sh | bash
# Optional env vars:
#   ECNLP_VERSION=v0.1.0   (default: main)
#   ECNLP_HOME=$HOME/.local/share/epistemic-curiosity-nlp
#   ECNLP_BIN_DIR=$HOME/.local/bin

REPO_URL="${ECNLP_REPO_URL:-https://github.com/danindiana/epistemic-curiosity-nlp.git}"
REF="${ECNLP_VERSION:-main}"
INSTALL_DIR="${ECNLP_HOME:-$HOME/.local/share/epistemic-curiosity-nlp}"
BIN_DIR="${ECNLP_BIN_DIR:-$HOME/.local/bin}"

echo "==> Installing epistemic-curiosity-nlp (${REF}) into ${INSTALL_DIR}"

if ! command -v git >/dev/null 2>&1; then
  echo "Error: git is required." >&2
  exit 1
fi

mkdir -p "$(dirname "${INSTALL_DIR}")" "${BIN_DIR}"

if [ -d "${INSTALL_DIR}/.git" ]; then
  echo "==> Updating existing checkout..."
  git -C "${INSTALL_DIR}" fetch --tags --prune origin
  git -C "${INSTALL_DIR}" checkout "${REF}"
  if git -C "${INSTALL_DIR}" show-ref --verify --quiet "refs/remotes/origin/${REF}"; then
    git -C "${INSTALL_DIR}" pull --ff-only origin "${REF}"
  fi
else
  echo "==> Cloning ${REPO_URL} (${REF})..."
  if ! git clone --depth 1 --branch "${REF}" "${REPO_URL}" "${INSTALL_DIR}" 2>/dev/null; then
    rm -rf "${INSTALL_DIR}"
    git clone "${REPO_URL}" "${INSTALL_DIR}"
    git -C "${INSTALL_DIR}" checkout "${REF}"
  fi
fi

if command -v uv >/dev/null 2>&1; then
  echo "==> Provisioning virtual environment with uv..."
  uv venv "${INSTALL_DIR}/.venv" --python 3.12 2>/dev/null || uv venv "${INSTALL_DIR}/.venv"
  uv pip install --python "${INSTALL_DIR}/.venv/bin/python" -e "${INSTALL_DIR}"
else
  PY_BIN="$(command -v python3 || true)"
  if [ -z "${PY_BIN}" ]; then
    echo "Error: python3 (>=3.11) or uv is required." >&2
    exit 1
  fi
  if ! "${PY_BIN}" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)"; then
    echo "Error: Python >= 3.11 is required (found $("${PY_BIN}" --version)). Install uv or Python 3.11+." >&2
    exit 1
  fi
  echo "==> Provisioning virtual environment with ${PY_BIN}..."
  "${PY_BIN}" -m venv "${INSTALL_DIR}/.venv"
  "${INSTALL_DIR}/.venv/bin/pip" install --upgrade pip >/dev/null
  "${INSTALL_DIR}/.venv/bin/pip" install -e "${INSTALL_DIR}"
fi

ln -sf "${INSTALL_DIR}/.venv/bin/ecnlp" "${BIN_DIR}/ecnlp"
ln -sf "${INSTALL_DIR}/.venv/bin/ecnlp-mcp" "${BIN_DIR}/ecnlp-mcp"

echo ""
echo "==> Installed successfully!"
echo "    CLI: ${BIN_DIR}/ecnlp"
echo "    MCP: ${BIN_DIR}/ecnlp-mcp"
if ! echo ":${PATH}:" | grep -q ":${BIN_DIR}:"; then
  echo "    Note: add ${BIN_DIR} to your PATH (e.g., export PATH=\"${BIN_DIR}:\$PATH\")."
fi
echo ""
echo "Try:"
echo "  ecnlp verify                                    # Run all 5 SymPy mathematical identity checks"
echo "  ecnlp audit \"${INSTALL_DIR}/README.md\"          # Actively explore & audit documents for contradictions"
echo "  ecnlp benchmark --seeds 5 --out /tmp/ecnlp_demo.json"
