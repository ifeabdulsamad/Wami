"""Database access for the delivery and verification flow.

Every query is scoped here, in the backend, because the server key bypasses RLS. When
T-005 lands the caller identity comes from a verified JWT instead of the development
bypass in ``app.api.deps``; the queries themselves do not change.
"""

from __future__ import annotations

from typing import Any

from app.domain.audit import AuditEvent
from app.infra.postgrest import PostgrestClient

DELIVERY_DETAIL_SELECT = "*,customers(id,full_name,phone_number,preferred_language),addresses(*)"
RIDER_SELECT = "*,profiles(id,full_name,phone_number,email)"


class Repository:
    """Thin data access layer over PostgREST."""

    def __init__(self, client: PostgrestClient) -> None:
        self.client = client

    # -- identity ----------------------------------------------------------

    async def get_profile(self, profile_id: str) -> dict[str, Any] | None:
        return await self.client.select_one("profiles", {"id": f"eq.{profile_id}", "select": "*"})

    async def get_vendor_by_profile(self, profile_id: str) -> dict[str, Any] | None:
        return await self.client.select_one(
            "vendors", {"profile_id": f"eq.{profile_id}", "select": "*"}
        )

    async def get_vendor(self, vendor_id: str) -> dict[str, Any] | None:
        return await self.client.select_one("vendors", {"id": f"eq.{vendor_id}", "select": "*"})

    async def get_rider_by_profile(self, profile_id: str) -> dict[str, Any] | None:
        return await self.client.select_one(
            "riders", {"profile_id": f"eq.{profile_id}", "select": "*"}
        )

    async def update_profile(
        self, profile_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        return await self.client.update("profiles", {"id": f"eq.{profile_id}"}, patch)

    async def update_vendor(
        self, vendor_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        return await self.client.update("vendors", {"id": f"eq.{vendor_id}"}, patch)

    async def create_profile(
        self,
        *,
        profile_id: str,
        full_name: str,
        email: str | None,
        role: str = "vendor",
        phone_number: str | None = None,
    ) -> dict[str, Any]:
        """Create the profile row that mirrors an auth.users row. Called once at registration."""
        row: dict[str, Any] = {
            "id": profile_id,
            "full_name": full_name,
            "role": role,
        }
        if email:
            row["email"] = email
        if phone_number:
            row["phone_number"] = phone_number
        return await self.client.insert("profiles", row)

    async def create_vendor(
        self,
        *,
        profile_id: str,
        business_name: str,
        business_phone: str | None = None,
        business_email: str | None = None,
        business_address: str | None = None,
        default_language: str = "en",
    ) -> dict[str, Any]:
        row: dict[str, Any] = {
            "profile_id": profile_id,
            "business_name": business_name,
            "default_language": default_language,
        }
        if business_phone:
            row["business_phone"] = business_phone
        if business_email:
            row["business_email"] = business_email
        if business_address:
            row["business_address"] = business_address
        return await self.client.insert("vendors", row)

    # -- deliveries --------------------------------------------------------

    async def create_customer(
        self,
        *,
        vendor_id: str,
        full_name: str,
        phone_number: str | None,
        preferred_language: str = "en",
    ) -> dict[str, Any]:
        row: dict[str, Any] = {
            "vendor_id": vendor_id,
            "full_name": full_name,
            "preferred_language": preferred_language,
        }
        if phone_number:
            row["phone_number"] = phone_number
        return await self.client.insert("customers", row)

    async def get_customer(self, customer_id: str) -> dict[str, Any] | None:
        return await self.client.select_one(
            "customers", {"id": f"eq.{customer_id}", "select": "*"}
        )

    async def list_customers(
        self, vendor_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[dict[str, Any]]:
        return await self.client.select(
            "customers",
            {
                "vendor_id": f"eq.{vendor_id}",
                "select": "*",
                "order": "created_at.desc",
                "limit": str(limit),
                "offset": str(offset),
            },
        )

    async def update_customer(
        self, customer_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        return await self.client.update("customers", {"id": f"eq.{customer_id}"}, patch)

    async def create_address(
        self, *, customer_id: str, original_description: str
    ) -> dict[str, Any]:
        """Create the address. Coordinates stay null: only a customer can confirm them."""
        return await self.client.insert(
            "addresses",
            {"customer_id": customer_id, "original_description": original_description},
        )

    async def create_delivery(
        self,
        *,
        vendor_id: str,
        customer_id: str,
        address_id: str,
        order_reference: str | None = None,
        delivery_notes: str | None = None,
    ) -> dict[str, Any]:
        """Insert the delivery. The reference is generated by the database default."""
        row: dict[str, Any] = {
            "vendor_id": vendor_id,
            "customer_id": customer_id,
            "address_id": address_id,
        }
        if order_reference:
            row["order_reference"] = order_reference
        if delivery_notes:
            row["delivery_notes"] = delivery_notes
        return await self.client.insert("deliveries", row)

    async def create_delivery_bundle(
        self,
        *,
        vendor_id: str,
        customer_full_name: str,
        customer_phone_number: str | None,
        customer_preferred_language: str,
        original_description: str,
        order_reference: str | None = None,
        delivery_notes: str | None = None,
    ) -> dict[str, Any]:
        """Atomically create customer, address, and delivery in one Postgres transaction."""
        result = await self.client.rpc(
            "create_delivery_bundle",
            {
                "p_vendor_id": vendor_id,
                "p_customer_full_name": customer_full_name,
                "p_customer_phone_number": customer_phone_number,
                "p_customer_preferred_language": customer_preferred_language,
                "p_original_description": original_description,
                "p_order_reference": order_reference,
                "p_delivery_notes": delivery_notes,
            },
        )
        return result if isinstance(result, dict) else {}

    async def list_deliveries(
        self,
        *,
        vendor_id: str,
        limit: int = 20,
        offset: int = 0,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        params = {
            "vendor_id": f"eq.{vendor_id}",
            "select": DELIVERY_DETAIL_SELECT,
            "order": "created_at.desc",
            "limit": str(limit),
            "offset": str(offset),
        }
        if status:
            params["status"] = f"eq.{status}"
        return await self.client.select("deliveries", params)

    async def get_delivery(self, delivery_id: str) -> dict[str, Any] | None:
        return await self.client.select_one(
            "deliveries", {"id": f"eq.{delivery_id}", "select": DELIVERY_DETAIL_SELECT}
        )

    async def update_delivery(
        self, delivery_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        return await self.client.update("deliveries", {"id": f"eq.{delivery_id}"}, patch)

    # -- verification sessions --------------------------------------------

    async def create_verification_session(
        self,
        *,
        delivery_id: str,
        address_id: str,
        token_hash: str,
        token_prefix: str,
        expires_at: str,
        session_status: str,
    ) -> dict[str, Any]:
        return await self.client.insert(
            "verification_sessions",
            {
                "delivery_id": delivery_id,
                "address_id": address_id,
                "token_hash": token_hash,
                "token_prefix": token_prefix,
                "expires_at": expires_at,
                "session_status": session_status,
                "verification_method": "web",
            },
        )

    async def get_session_by_hash(self, token_hash: str) -> dict[str, Any] | None:
        return await self.client.select_one(
            "verification_sessions", {"token_hash": f"eq.{token_hash}", "select": "*"}
        )

    async def get_session(self, session_id: str) -> dict[str, Any] | None:
        return await self.client.select_one(
            "verification_sessions", {"id": f"eq.{session_id}", "select": "*"}
        )

    async def list_active_sessions(self, address_id: str) -> list[dict[str, Any]]:
        return await self.client.select(
            "verification_sessions",
            {"address_id": f"eq.{address_id}", "revoked_at": "is.null", "select": "*"},
        )

    async def update_session(self, session_id: str, patch: dict[str, Any]) -> list[dict[str, Any]]:
        return await self.client.update(
            "verification_sessions", {"id": f"eq.{session_id}"}, patch
        )

    async def list_verification_sessions_for_vendor(
        self,
        vendor_id: str,
        *,
        session_status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Session-by-session verification attempt log scoped to one vendor."""
        params: dict[str, str] = {
            "select": (
                "id,delivery_id,address_id,session_status,verification_method,token_prefix,"
                "customer_confirmed,confirmed_by_channel,confirmed_at,expires_at,revoked_at,"
                "created_at,deliveries!inner(id,reference,vendor_id,status,"
                "customers(full_name),addresses(id,original_description,verification_status))"
            ),
            "deliveries.vendor_id": f"eq.{vendor_id}",
            "order": "created_at.desc",
            "limit": str(limit),
            "offset": str(offset),
        }
        if session_status:
            params["session_status"] = f"eq.{session_status}"
        return await self.client.select("verification_sessions", params)

    async def update_address(self, address_id: str, patch: dict[str, Any]) -> list[dict[str, Any]]:
        return await self.client.update("addresses", {"id": f"eq.{address_id}"}, patch)

    # -- candidates --------------------------------------------------------

    async def create_candidate(self, row: dict[str, Any]) -> dict[str, Any]:
        return await self.client.insert("location_candidates", row)

    async def create_candidates(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return await self.client.insert_many("location_candidates", rows)

    async def get_candidate(self, candidate_id: str) -> dict[str, Any] | None:
        return await self.client.select_one(
            "location_candidates", {"id": f"eq.{candidate_id}", "select": "*"}
        )

    async def list_candidates(self, address_id: str) -> list[dict[str, Any]]:
        return await self.client.select(
            "location_candidates",
            {"address_id": f"eq.{address_id}", "select": "*", "order": "created_at.asc"},
        )

    async def update_candidate(
        self, candidate_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        return await self.client.update(
            "location_candidates", {"id": f"eq.{candidate_id}"}, patch
        )

    # -- conversations -----------------------------------------------------

    async def get_active_conversation(
        self, verification_session_id: str
    ) -> dict[str, Any] | None:
        """The open conversation for a verification session, if one exists.

        One conversation per session: the customer screen reloads the same conversation
        instead of starting a fresh one on every visit.
        """
        return await self.client.select_one(
            "conversations",
            {
                "verification_session_id": f"eq.{verification_session_id}",
                "status": "eq.active",
                "select": "*",
                "order": "created_at.desc",
                "limit": "1",
            },
        )

    async def create_conversation(
        self,
        *,
        delivery_id: str,
        customer_id: str,
        verification_session_id: str,
        language: str = "en",
        channel: str = "web",
    ) -> dict[str, Any]:
        return await self.client.insert(
            "conversations",
            {
                "delivery_id": delivery_id,
                "customer_id": customer_id,
                "verification_session_id": verification_session_id,
                "channel": channel,
                "language": language,
            },
        )

    async def update_conversation(
        self, conversation_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        return await self.client.update(
            "conversations", {"id": f"eq.{conversation_id}"}, patch
        )

    # -- messages ----------------------------------------------------------

    async def create_message(self, row: dict[str, Any]) -> dict[str, Any]:
        return await self.client.insert("messages", row)

    async def list_messages(self, conversation_id: str) -> list[dict[str, Any]]:
        """Every message in the conversation, oldest first."""
        return await self.client.select(
            "messages",
            {
                "conversation_id": f"eq.{conversation_id}",
                "select": "*",
                "order": "created_at.asc",
            },
        )

    # -- ai events ---------------------------------------------------------

    async def append_ai_event(self, row: dict[str, Any]) -> dict[str, Any]:
        return await self.client.insert("ai_events", row)

    async def list_ai_events(self, conversation_id: str) -> list[dict[str, Any]]:
        """Every recorded model turn for a conversation, oldest first."""
        return await self.client.select(
            "ai_events",
            {
                "conversation_id": f"eq.{conversation_id}",
                "select": "*",
                "order": "created_at.asc",
            },
        )

    # -- riders ------------------------------------------------------------

    async def create_rider(
        self,
        *,
        profile_id: str,
        vehicle_type: str | None = None,
        vehicle_registration: str | None = None,
    ) -> dict[str, Any]:
        """Create the riders row for an account that already has a profile."""
        row: dict[str, Any] = {"profile_id": profile_id}
        if vehicle_type:
            row["vehicle_type"] = vehicle_type
        if vehicle_registration:
            row["vehicle_registration"] = vehicle_registration
        return await self.client.insert("riders", row)

    async def get_rider(self, rider_id: str) -> dict[str, Any] | None:
        return await self.client.select_one(
            "riders", {"id": f"eq.{rider_id}", "select": RIDER_SELECT}
        )

    async def list_riders(
        self,
        *,
        availability: str | None = None,
        active_only: bool = True,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Riders a vendor can pick from. Riders are not tenant scoped."""
        params: dict[str, str] = {
            "select": RIDER_SELECT,
            "order": "created_at.asc",
            "limit": str(limit),
            "offset": str(offset),
        }
        if active_only:
            params["is_active"] = "eq.true"
        if availability:
            params["availability_status"] = f"eq.{availability}"
        return await self.client.select("riders", params)

    async def update_rider(self, rider_id: str, patch: dict[str, Any]) -> list[dict[str, Any]]:
        return await self.client.update("riders", {"id": f"eq.{rider_id}"}, patch)

    # -- rider assignments -------------------------------------------------

    async def create_assignment(
        self,
        *,
        delivery_id: str,
        rider_id: str,
        assigned_by_profile_id: str,
        notes: str | None = None,
    ) -> dict[str, Any]:
        row: dict[str, Any] = {
            "delivery_id": delivery_id,
            "rider_id": rider_id,
            "assigned_by_profile_id": assigned_by_profile_id,
            "status": "active",
        }
        if notes:
            row["notes"] = notes
        return await self.client.insert("rider_assignments", row)

    async def get_active_assignment(self, delivery_id: str) -> dict[str, Any] | None:
        return await self.client.select_one(
            "rider_assignments",
            {"delivery_id": f"eq.{delivery_id}", "status": "eq.active", "select": "*"},
        )

    async def list_assignments(self, delivery_id: str) -> list[dict[str, Any]]:
        """Assignment history for one delivery, newest first, with the rider's name."""
        return await self.client.select(
            "rider_assignments",
            {
                "delivery_id": f"eq.{delivery_id}",
                "select": "*,riders(id,vehicle_type,profiles(full_name))",
                "order": "assigned_at.desc",
            },
        )

    async def update_assignment(
        self, assignment_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        return await self.client.update(
            "rider_assignments", {"id": f"eq.{assignment_id}"}, patch
        )

    async def list_rider_assignments(
        self, rider_id: str, *, status: str | None = "active"
    ) -> list[dict[str, Any]]:
        """Assignments held by one rider, each with its delivery, customer and address."""
        params: dict[str, str] = {
            "rider_id": f"eq.{rider_id}",
            "select": (
                "*,deliveries(*,customers(id,full_name,phone_number,preferred_language),"
                "addresses(*,address_landmarks(id,landmark_name,landmark_type,relationship)))"
            ),
            "order": "assigned_at.desc",
        }
        if status:
            params["status"] = f"eq.{status}"
        return await self.client.select("rider_assignments", params)

    # -- audit -------------------------------------------------------------

    async def append_audit(self, event: AuditEvent) -> None:
        await self.client.insert(
            "audit_logs",
            {
                "actor_id": event.actor_id,
                "actor_role": event.actor_role,
                "action": event.action,
                "entity_type": event.entity_type,
                "entity_id": event.entity_id,
                "metadata": event.metadata,
            },
        )

    # -- notifications -----------------------------------------------------

    async def create_notification(
        self,
        *,
        profile_id: str,
        title: str,
        message: str,
        delivery_id: str | None = None,
        notification_type: str | None = None,
    ) -> dict[str, Any]:
        row: dict[str, Any] = {
            "profile_id": profile_id,
            "title": title,
            "message": message,
        }
        if delivery_id:
            row["delivery_id"] = delivery_id
        if notification_type:
            row["notification_type"] = notification_type
        return await self.client.insert("notifications", row)

    async def list_notifications(
        self,
        profile_id: str,
        *,
        unread_only: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        params: dict[str, str] = {
            "profile_id": f"eq.{profile_id}",
            "select": "*",
            "order": "created_at.desc",
            "limit": str(limit),
            "offset": str(offset),
        }
        if unread_only:
            params["is_read"] = "eq.false"
        return await self.client.select("notifications", params)

    async def get_notification(self, notification_id: str) -> dict[str, Any] | None:
        return await self.client.select_one(
            "notifications", {"id": f"eq.{notification_id}", "select": "*"}
        )

    async def mark_notification_read(self, notification_id: str) -> list[dict[str, Any]]:
        return await self.client.update(
            "notifications", {"id": f"eq.{notification_id}"}, {"is_read": True}
        )

    # -- admin -------------------------------------------------------------

    async def list_all_vendors(
        self, *, limit: int = 50, offset: int = 0
    ) -> list[dict[str, Any]]:
        return await self.client.select(
            "vendors",
            {
                "select": "*,profiles(full_name,email,phone_number)",
                "order": "created_at.desc",
                "limit": str(limit),
                "offset": str(offset),
            },
        )

    async def list_all_deliveries(
        self, *, limit: int = 100, offset: int = 0
    ) -> list[dict[str, Any]]:
        return await self.client.select(
            "deliveries",
            {
                "select": "id,reference,status,vendor_id,created_at,addresses(verification_status)",
                "order": "created_at.desc",
                "limit": str(limit),
                "offset": str(offset),
            },
        )

    async def list_audit_logs(
        self, *, action: str | None = None, limit: int = 50, offset: int = 0
    ) -> list[dict[str, Any]]:
        params: dict[str, str] = {
            "select": "*",
            "order": "created_at.desc",
            "limit": str(limit),
            "offset": str(offset),
        }
        if action:
            params["action"] = f"eq.{action}"
        return await self.client.select("audit_logs", params)

    async def list_failed_calls(
        self, *, limit: int = 50, offset: int = 0
    ) -> list[dict[str, Any]]:
        return await self.client.select(
            "voice_calls",
            {
                "call_status": "in.(failed,no_answer,busy,incomplete)",
                "select": (
                    "id,conversation_id,verification_session_id,provider,"
                    "call_status,failure_reason,duration_seconds,created_at"
                ),
                "order": "created_at.desc",
                "limit": str(limit),
                "offset": str(offset),
            },
        )
