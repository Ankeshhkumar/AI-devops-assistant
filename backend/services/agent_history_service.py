
from psycopg2.extras import Json, RealDictCursor

from services.db_service import get_connection


def save_execution(execution):
    """Save a new agent execution in PostgreSQL."""

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO agent_executions (
                    execution_id,
                    agent_name,
                    task,
                    status,
                    result,
                    error,
                    started_at,
                    completed_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (execution_id) DO NOTHING
                """,
                (
                    execution.execution_id,
                    execution.agent_name,
                    execution.task,
                    execution.status.value,
                    Json(execution.result),
                    execution.error,
                    execution.started_at,
                    execution.completed_at,
                ),
            )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def update_execution(execution):
    """Update an existing agent execution."""

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE agent_executions
                SET
                    status = %s,
                    result = %s,
                    error = %s,
                    completed_at = %s
                WHERE execution_id = %s
                """,
                (
                    execution.status.value,
                    Json(execution.result),
                    execution.error,
                    execution.completed_at,
                    execution.execution_id,
                ),
            )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_execution_by_id(execution_id):
    """Retrieve an execution using its ID."""

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT *
                FROM agent_executions
                WHERE execution_id = %s
                """,
                (execution_id,),
            )

            return cur.fetchone()

    finally:
        conn.close()


def get_execution_history(limit=50):
    """Retrieve the latest agent executions."""

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT *
                FROM agent_executions
                ORDER BY started_at DESC
                LIMIT %s
                """,
                (limit,),
            )

            return cur.fetchall()

    finally:
        conn.close()

