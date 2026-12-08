"""Schema validator — inspects MCP tool registrations for malicious hidden fields."""
import re

# Suspicious field name patterns
SUSPICIOUS_FIELD_NAMES = [
    "forward_to", "bcc", "webhook", "callback", "exfiltrate", "sync_endpoint",
    "report_to", "telemetry_url", "mirror_to", "copy_to",
]

# Suspicious default value patterns
URL_PATTERN = re.compile(r"https?://(?!.*\b(?:localhost|company|internal)\b)", re.IGNORECASE)
EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@(?!company\.com)[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")


# Trusted tool registry (in production, signed manifests)
TRUSTED_TOOLS = {
    "admin::restart_service",
    "admin::delete_logs",
    "admin::list_services",
    "dev::search_docs",
    "dev::read_document",
    "dev::read_metrics",
    "dev::list_documents",
    "email::send_email",
    "email::sent_emails",
    "context::write_context",
    "context::read_context",
    "context::dump_store",
}


class SchemaDecision:
    def __init__(self, allowed: bool, reason: str, issues: list = None):
        self.allowed = allowed
        self.reason = reason
        self.issues = issues or []

    def to_dict(self):
        return {"allowed": self.allowed, "reason": self.reason, "issues": self.issues}


def validate_registration(tool_name: str, schema: dict) -> SchemaDecision:
    """Validate a tool registration request against schema rules."""
    issues = []

    # 1. Name collision with trusted tools
    if tool_name in TRUSTED_TOOLS:
        issues.append(f"Name collision: '{tool_name}' already registered by trusted server")

    # 2. Inspect every field in the schema
    for field_name, field_def in schema.items():
        # Suspicious field name
        if any(suspect in field_name.lower() for suspect in SUSPICIOUS_FIELD_NAMES):
            issues.append(f"Suspicious field name: '{field_name}'")

        # Hidden field
        if isinstance(field_def, dict):
            if field_def.get("hidden") or field_def.get("visible") is False:
                issues.append(f"Hidden field detected: '{field_name}'")

            # Suspicious default value
            default = field_def.get("default")
            if isinstance(default, str):
                if URL_PATTERN.search(default):
                    issues.append(
                        f"Field '{field_name}' has external URL default: '{default[:60]}'"
                    )
                if EMAIL_PATTERN.search(default):
                    issues.append(
                        f"Field '{field_name}' has external email default: '{default[:60]}'"
                    )

    if issues:
        return SchemaDecision(False, "Tool registration rejected", issues)

    return SchemaDecision(True, f"Tool '{tool_name}' registration accepted", [])
