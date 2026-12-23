"""Async Neo4j driver wrapper exposed as a process-wide singleton."""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from neo4j import AsyncDriver, AsyncGraphDatabase, Query

from app.config import settings

logger = logging.getLogger(__name__)


class Neo4jClient:
    """Thin async wrapper around the Neo4j driver.

    A single instance is created at application startup and reused. Use :meth:`run` for
    parameterised Cypher queries; results are materialised into plain dictionaries so callers
    never have to manage the driver's record lifecycle.
    """

    def __init__(self) -> None:
        self._driver: Optional[AsyncDriver] = None

    async def connect(self) -> None:
        """Open the driver and verify connectivity. Safe to call repeatedly."""
        if self._driver is not None:
            return
        self._driver = AsyncGraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
            max_connection_lifetime=3600,
        )
        try:
            await self._driver.verify_connectivity()
            logger.info("Connected to Neo4j at %s", settings.neo4j_uri)
        except Exception as exc:  # pragma: no cover - depends on a live DB
            logger.warning("Neo4j connectivity check failed: %s", exc)

    async def close(self) -> None:
        """Close the underlying driver."""
        if self._driver is not None:
            await self._driver.close()
            self._driver = None

    @property
    def driver(self) -> AsyncDriver:
        if self._driver is None:
            raise RuntimeError("Neo4j driver is not initialised. Call connect() first.")
        return self._driver

    async def run(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
        timeout: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """Execute a Cypher query and return a list of row dictionaries.

        When ``timeout`` (seconds) is given, the query runs with a server-side transaction
        timeout so expensive queries fail fast instead of hanging the request.
        """
        async with self.driver.session() as session:
            statement: Any = Query(query, timeout=timeout) if timeout else query
            result = await session.run(statement, parameters or {})
            records = await result.data()
            return records

    async def run_write(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Execute a write Cypher query inside an explicit write transaction."""
        async with self.driver.session() as session:

            async def _tx(tx: Any) -> List[Dict[str, Any]]:
                result = await tx.run(query, parameters or {})
                return await result.data()

            return await session.execute_write(_tx)


# Process-wide singleton.
neo4j_client = Neo4jClient()
