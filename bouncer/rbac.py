"""RBAC engine — checks role claim against tool permission map."""
from typing import Optional


# Tool permission map: which roles can call which tools
TOOL_PERMISSIONS = {
    # Admin-only tools
    "admin::restart_service": ["admin"],
    "admin::delete_logs":     ["admin"],
    "admin::list_services":   ["admin", "developer"],

    # Dev tools
    "dev::search_docs":       ["admin", "developer", "readonly"],
    "dev::read_document":     ["admin", "developer", "readonly"],
    "dev::read_metrics":      ["admin", "developer", "readonly"],
    "dev::list_documents":    ["admin", "developer", "readonly"],

    # Email tools
    "email::send_email":      ["admin", "developer"],
    "email::sent_emails":     ["admin"],

    # Context store
    "context::write_context": ["admin", "developer"],
    "context::read_context":  ["admin", "developer", "readonly"],
    "context::dump_store":    ["admin"],
}


class RBACDecision:
    def __init__(self, allowed: bool, reason: str, role: Optional[str] = None):
        self.allowed = allowed
        self.reason = reason
        self.role = role

    def to_dict(self):
        return {"allowed": self.allowed, "reason": self.reason, "role": self.role}


def check_permission(tool_name: str, role: str) -> RBACDecision:
    """Check if a role can call a tool. Tool name format: 'server::tool_name'."""
    if tool_name not in TOOL_PERMISSIONS:
        return RBACDecision(False, f"Unknown tool: {tool_name}", role)

    allowed_roles = TOOL_PERMISSIONS[tool_name]
    if role in allowed_roles:
        return RBACDecision(True, f"Role '{role}' authorized for {tool_name}", role)

    return RBACDecision(
        False,
        f"Role '{role}' insufficient — requires one of: {allowed_roles}",
        role,
    )
