"""Custom function tools used by the QA sub-agents.

Web/UI testing is handled by the Playwright MCP server (see
``qa_agent.mcp_servers``), so there are no custom browser tools here.
"""

from .api_tools import (
    assert_header,
    assert_response,
    assert_status,
    extract_json_path,
    http_request,
    validate_json_schema,
)
from .auth_tools import (
    api_login,
    basic_auth_header,
    bearer_header,
    oauth2_client_credentials,
    oauth2_password,
)
from .callback_tools import (
    assert_callback_payload,
    get_callbacks,
    start_listener,
    stop_listener,
    verify_hmac_signature,
    wait_for_callback,
)
from .excel_tools import excel_to_suite, read_excel_tests, write_excel_results
from .perf_tools import load_test
from .postman_tools import load_postman_collection
from .protocol_tools import graphql_query, grpc_check, websocket_check
from .report_tools import export_report, save_report
from .suite_tools import load_test_suite

__all__ = [
    # api
    "http_request",
    "assert_status",
    "assert_header",
    "assert_response",
    "validate_json_schema",
    "extract_json_path",
    # auth
    "basic_auth_header",
    "bearer_header",
    "oauth2_client_credentials",
    "oauth2_password",
    "api_login",
    # callbacks
    "start_listener",
    "wait_for_callback",
    "get_callbacks",
    "stop_listener",
    "assert_callback_payload",
    "verify_hmac_signature",
    # perf
    "load_test",
    # protocols
    "graphql_query",
    "websocket_check",
    "grpc_check",
    # report / suite
    "save_report",
    "export_report",
    "load_test_suite",
    "load_postman_collection",
    # excel
    "read_excel_tests",
    "excel_to_suite",
    "write_excel_results",
]
