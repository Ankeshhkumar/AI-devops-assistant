import os
from dotenv import load_dotenv

# Load environment variables from backend/.env
load_dotenv()

AGENT_FRAMEWORK_NAME = "AI DevOps Agent Framework"

AGENT_EXECUTION_TIMEOUT = int(
    os.getenv("AGENT_EXECUTION_TIMEOUT", "60")
)

AGENT_MAX_RETRIES = int(
    os.getenv("AGENT_MAX_RETRIES", "2")
)

KUBERNETES_NAMESPACE = os.getenv(
    "KUBERNETES_NAMESPACE", "default"
)

AGENTS_ENABLED = {
    "detection": True,
    "diagnostic": True,
    "reasoning": True,
    "approval": True,
    "remediation": False,
    "verification": True,
}

# Remediation remains disabled until the approval workflow
# and security controls are fully implemented.
REMEDIATION_ENABLED = False

REQUIRE_HUMAN_APPROVAL = True

# Approval API authentication
APPROVAL_API_TOKEN = os.getenv("APPROVAL_API_TOKEN", "")

APPROVAL_APPROVER_ID = os.getenv(
    "APPROVAL_APPROVER_ID",
    "admin"
)
