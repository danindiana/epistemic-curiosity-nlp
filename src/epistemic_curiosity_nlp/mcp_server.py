"""Lightweight zero-dependency MCP stdio server (`ecnlp-mcp`) for Hermes & MCP clients.

Implements JSON-RPC 2.0 over newline-delimited stdio (Model Context Protocol) exposing:
  - ecnlp_audit_documents: active C(q) document reading & sheaf H^1 contradiction audit
  - ecnlp_query_documents: curiosity-driven multi-hop RAG with EU/AU decomposition & abstention
  - ecnlp_detect_contradictions: full sheaf H^1 contradiction scan across local documents
  - ecnlp_verify_math: run all 5 SymPy symbolic verification checks
  - ecnlp_benchmark_summary: read pre-computed aggregated benchmark JSON summary
"""

from __future__ import annotations

import json
import os
import pathlib
import sys
from dataclasses import asdict
from typing import Any

from epistemic_curiosity_nlp import __version__

PROTOCOL_VERSION = "2024-11-05"
_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]


class InvalidParamsError(ValueError):
    """Raised when an MCP tool receives invalid or missing arguments (-32602)."""


def _get_allowed_roots() -> list[pathlib.Path] | None:
    allowed_env = os.environ.get("ECNLP_ALLOWED_ROOTS", "").strip()
    if not allowed_env:
        return None
    roots = [pathlib.Path(r).expanduser().resolve() for r in allowed_env.split(os.pathsep) if r.strip()]
    return roots or None


def _check_path_allowed(target: pathlib.Path, roots: list[pathlib.Path] | None, label: str) -> pathlib.Path:
    resolved = target.expanduser().resolve()
    if roots is not None and not any(resolved == rt or rt in resolved.parents for rt in roots):
        raise InvalidParamsError(f"Path outside ECNLP_ALLOWED_ROOTS: {label}")
    return resolved


def _validate_paths(raw_paths: Any) -> tuple[list[str], list[pathlib.Path] | None]:
    if not isinstance(raw_paths, list) or not raw_paths or not all(isinstance(x, str) for x in raw_paths):
        raise InvalidParamsError("'paths' must be a non-empty list of path strings.")
    roots = _get_allowed_roots()
    for rp in raw_paths:
        _check_path_allowed(pathlib.Path(rp), roots, rp)
    return list(raw_paths), roots

TOOL_SPECS: list[dict[str, Any]] = [
    {
        "name": "ecnlp_audit_documents",
        "description": "Actively read local documents under a token budget using PGIS cost-normalized curiosity C(q) and detect cellular-sheaf H^1 contradictions.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "paths": {"type": "array", "items": {"type": "string"}, "description": "File or directory paths to audit."},
                "token_budget": {"type": "integer", "default": 2000},
                "strategy": {
                    "type": "string",
                    "enum": [
                        "c_q_active",
                        "tfidf_novelty",
                        "longest_first",
                        "sequential",
                        "random",
                        "shortest_first",
                    ],
                    "default": "c_q_active",
                },
                "seed": {"type": "integer", "default": 42},
            },
            "required": ["paths"],
        },
    },
    {
        "name": "ecnlp_query_documents",
        "description": "Run curiosity-driven multi-hop RAG over local documents with Dirichlet epistemic/aleatoric decomposition, Fisher-Rao retrieval, and calibrated abstention.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "paths": {"type": "array", "items": {"type": "string"}},
                "method": {"type": "string", "default": "c_q_hybrid_curiosity"},
                "max_steps": {"type": "integer", "default": 5},
                "token_budget": {"type": "integer", "default": 1200},
                "seed": {"type": "integer", "default": 42},
            },
            "required": ["question", "paths"],
        },
    },
    {
        "name": "ecnlp_detect_contradictions",
        "description": "Extract structured claims from local documents and compute cellular-sheaf H^1 coboundary contradiction witnesses.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "paths": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["paths"],
        },
    },
    {
        "name": "ecnlp_verify_math",
        "description": "Run all 5 SymPy symbolic verification checks (Fisher-Rao diagonal Gaussian & simplex, Dirichlet EU/AU, C(q) policy, and sheaf H^1 contradiction).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "ecnlp_benchmark_summary",
        "description": "Load and summarize a saved epistemic-curiosity-nlp aggregated benchmark summary JSON file.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "results_path": {"type": "string", "default": "results/aggregated_summary.json"},
            },
        },
    },
]


def handle_tool_call(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Dispatch an MCP tool call and return a JSON-serializable dict."""
    if name == "ecnlp_verify_math":
        from epistemic_curiosity_nlp.symbolic_verify import run_all_symbolic_checks

        checks = [asdict(c) for c in run_all_symbolic_checks()]
        return {"all_passed": all(c["passed"] for c in checks), "checks": checks}

    if name == "ecnlp_audit_documents":
        from epistemic_curiosity_nlp.auditor import ActiveCorpusExplorer, load_documents_from_paths

        paths, roots = _validate_paths(arguments.get("paths"))
        docs = load_documents_from_paths(paths, allowed_roots=roots)
        if not docs:
            return {"error": "No readable documents found in supplied paths."}
        explorer = ActiveCorpusExplorer(docs, seed=int(arguments.get("seed", 42)))
        return explorer.explore(
            token_budget=int(arguments.get("token_budget", 2000)),
            strategy=str(arguments.get("strategy", "c_q_active")),
        )

    if name == "ecnlp_detect_contradictions":
        from epistemic_curiosity_nlp.auditor import (
            SheafConsistencyAuditor,
            extract_claims,
            load_documents_from_paths,
        )

        paths, roots = _validate_paths(arguments.get("paths"))
        docs = load_documents_from_paths(paths, allowed_roots=roots)
        claims = [c for d in docs for c in extract_claims(d)]
        auditor = SheafConsistencyAuditor()
        witnesses = [asdict(w) for w in auditor.analyze(claims)]
        return {
            "num_docs": len(docs),
            "num_claims": len(claims),
            "coboundary_energy": auditor.coboundary_energy(claims),
            "contradictions": witnesses,
        }

    if name == "ecnlp_query_documents":
        from epistemic_curiosity_nlp.auditor import load_documents_from_paths
        from epistemic_curiosity_nlp.rag_agent import run_rag_episode
        from epistemic_curiosity_nlp.types import QueryTask

        question = arguments.get("question")
        if not isinstance(question, str) or not question.strip():
            raise InvalidParamsError("'question' must be a non-empty string.")
        paths, roots = _validate_paths(arguments.get("paths"))
        docs = load_documents_from_paths(paths, allowed_roots=roots)
        if not docs:
            return {"error": "No readable documents found in supplied paths."}
        task = QueryTask(
            query_id="mcp_query",
            question=question,
            regime="clean_multihop",
            query_type="inference",
            required_doc_ids=(),
            gold_answer=None,
        )
        res = run_rag_episode(
            method=str(arguments.get("method", "c_q_hybrid_curiosity")),
            docs=docs,
            query=task,
            seed=int(arguments.get("seed", 42)),
            max_steps=int(arguments.get("max_steps", 5)),
            token_budget=int(arguments.get("token_budget", 1200)),
        )
        return asdict(res)

    if name == "ecnlp_benchmark_summary":
        raw_p = arguments.get("results_path", "results/aggregated_summary.json")
        if not isinstance(raw_p, str) or not raw_p.strip():
            raise InvalidParamsError("'results_path' must be a non-empty path string.")
        p = pathlib.Path(raw_p)
        if not p.exists() and not p.is_absolute():
            alt = _REPO_ROOT / raw_p
            if alt.exists():
                p = alt
        roots = _get_allowed_roots()
        resolved_p = _check_path_allowed(p, roots, raw_p)
        if not resolved_p.exists():
            return {"error": f"Results file not found: {resolved_p}"}
        return json.loads(resolved_p.read_text(encoding="utf-8"))

    raise InvalidParamsError(f"Unknown MCP tool: {name}")


def handle_jsonrpc_message(msg: Any) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 MCP message and return a response dict (or None for notifications)."""
    if not isinstance(msg, dict):
        return {
            "jsonrpc": "2.0",
            "id": None,
            "error": {"code": -32600, "message": "Invalid Request: JSON-RPC message must be an object."},
        }
    method = msg.get("method", "")
    if "id" not in msg or method == "notifications/initialized":
        return None
    msg_id = msg["id"]

    try:
        if method == "initialize":
            result: Any = {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "epistemic-curiosity-nlp", "version": __version__},
            }
        elif method == "tools/list":
            result = {"tools": TOOL_SPECS}
        elif method == "tools/call":
            params = msg.get("params") or {}
            if not isinstance(params, dict):
                raise InvalidParamsError("params must be an object.")
            payload = handle_tool_call(str(params.get("name", "")), dict(params.get("arguments") or {}))
            result = {
                "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
                "isError": "error" in payload,
            }
        elif method == "ping":
            result = {}
        else:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}
    except InvalidParamsError as exc:
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32602, "message": str(exc)},
        }
    except Exception as exc:
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32000, "message": str(exc)},
        }


def main() -> int:
    if _get_allowed_roots() is None:
        sys.stderr.write(
            "Warning: ECNLP_ALLOWED_ROOTS is unset; MCP file tools can read any path accessible to this user.\n"
        )
        sys.stderr.flush()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            resp: dict[str, Any] | None = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
        else:
            resp = handle_jsonrpc_message(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
