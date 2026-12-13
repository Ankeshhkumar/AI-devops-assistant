
from uuid import uuid4

from psycopg2.extras import RealDictCursor

from services.db_service import get_connection


VALID_STATUSES = {
    "PENDING",
    "APPROVED",
    "REJECTED",
    "EXECUTING",
    "EXECUTED",
    "FAILED",
}


def initialize_approval_table():
    """Create the approval records table if it does not exist."""

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS agent_approvals (
                    approval_id UUID PRIMARY KEY,
                    execution_id VARCHAR(100) NOT NULL,
                    action VARCHAR(100) NOT NULL,
                    resource_name VARCHAR(255) NOT NULL,
                    namespace VARCHAR(255) NOT NULL,
                    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
                    requested_at TIMESTAMPTZ DEFAULT NOW(),
                    decided_at TIMESTAMPTZ,
                    decision_by VARCHAR(255),
                    decision_reason TEXT,
                    execution_started_at TIMESTAMPTZ,
                    consumed_at TIMESTAMPTZ,
                    execution_error TEXT,
                    CONSTRAINT valid_approval_status
                    CHECK (
                        status IN (
                            'PENDING',
                            'APPROVED',
                            'REJECTED',
                            'EXECUTING',
                            'EXECUTED',
                            'FAILED'
                        )
                    )
                )
            """)

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def create_approval_request(
    execution_id,
    action,
    resource_name,
    namespace="default",
):
    """Create a pending human approval request."""

    if not all(
        isinstance(value, str) and value.strip()
        for value in (
            execution_id,
            action,
            resource_name,
            namespace,
        )
    ):
        raise ValueError("Approval fields must be non-empty strings.")

    approval_id = str(uuid4())
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO agent_approvals (
                    approval_id,
                    execution_id,
                    action,
                    resource_name,
                    namespace
                )
                VALUES (%s, %s, %s, %s, %s)
            """, (
                approval_id,
                execution_id,
                action,
                resource_name,
                namespace,
            ))

        conn.commit()
        return approval_id

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_approval_by_id(approval_id):
    """Retrieve an approval request."""

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT *
                FROM agent_approvals
                WHERE approval_id = %s
            """, (approval_id,))

            return cur.fetchone()

    finally:
        conn.close()


def record_approval_decision(
    approval_id,
    decision,
    decision_by,
    decision_reason=None,
):
    """Record one final decision for a pending approval."""

    if not isinstance(decision, str):
        raise ValueError("Decision must be APPROVED or REJECTED.")

    decision = decision.upper()

    if decision not in {"APPROVED", "REJECTED"}:
        raise ValueError(
            "Decision must be APPROVED or REJECTED."
        )

    if not isinstance(decision_by, str) or not decision_by.strip():
        raise ValueError("decision_by is required.")

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                UPDATE agent_approvals
                SET
                    status = %s,
                    decided_at = NOW(),
                    decision_by = %s,
                    decision_reason = %s
                WHERE approval_id = %s
                  AND status = 'PENDING'
                RETURNING *
            """, (
                decision,
                decision_by.strip(),
                decision_reason,
                approval_id,
            ))

            approval = cur.fetchone()

        conn.commit()
        return approval

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def list_pending_approvals(limit=50):
    """Retrieve pending approval requests."""

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    if limit < 1 or limit > 500:
        raise ValueError("Limit must be between 1 and 500.")

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT
                    approval_id,
                    execution_id,
                    action,
                    resource_name,
                    namespace,
                    status,
                    requested_at
                FROM agent_approvals
                WHERE status = 'PENDING'
                ORDER BY requested_at ASC
                LIMIT %s
            """, (limit,))

            return cur.fetchall()

    finally:
        conn.close()


def claim_approval_for_execution(
    approval_id,
    action,
    resource_name,
    namespace,
):
    """
    Atomically claim an approved request for one-time execution.

    Returns the claimed approval or None if it is invalid,
    mismatched, already claimed, or not approved.
    """

    if not all(
        isinstance(value, str) and value.strip()
        for value in (
            approval_id,
            action,
            resource_name,
            namespace,
        )
    ):
        raise ValueError("Approval execution fields must be non-empty strings.")

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                UPDATE agent_approvals
                SET
                    status = 'EXECUTING',
                    execution_started_at = NOW(),
                    consumed_at = NOW()
                WHERE approval_id = %s
                  AND action = %s
                  AND resource_name = %s
                  AND namespace = %s
                  AND status = 'APPROVED'
                  AND consumed_at IS NULL
                RETURNING *
            """, (
                approval_id,
                action,
                resource_name,
                namespace,
            ))

            approval = cur.fetchone()

        conn.commit()
        return approval

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def record_approval_execution_result(
    approval_id,
    success,
    error=None,
):
    """
    Record the final result of a claimed approval execution.

    Only an EXECUTING request can transition to EXECUTED or FAILED.
    """

    if not isinstance(success, bool):
        raise ValueError("success must be a boolean.")

    if error is not None and not isinstance(error, str):
        raise ValueError("error must be a string or None.")

    final_status = "EXECUTED" if success else "FAILED"

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                UPDATE agent_approvals
                SET
                    status = %s,
                    execution_error = %s
                WHERE approval_id = %s
                  AND status = 'EXECUTING'
                  AND consumed_at IS NOT NULL
                RETURNING *
            """, (
                final_status,
                None if success else error,
                approval_id,
            ))

            approval = cur.fetchone()

        conn.commit()
        return approval

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

