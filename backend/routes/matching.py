from flask import Blueprint, Flask, request, jsonify, render_template, redirect, url_for, session, flash
from flask_cors import CORS
import uuid
import psycopg
from psycopg.rows import dict_row
from days_calculator.days_calculator import days_passed_calc
import json
from scripts.merge_entities import get_final_entity, merge_persons, reverse_merge, merge_companies
from functools import wraps
from flask import g, request
from database import get_db_connection
from auth import require_login
from routes.profile import get_staff_person_id

bp = Blueprint('matching', __name__)

# gets entity matches by status for the stewardship queue pages (Aayush)
def get_matches(cur, status, limit=None):
    query = """
        SELECT
            m.id AS match_id,
            m.score::float AS score,
            m.match_reasons,
            le.entity_type,
            l.source_system AS left_source_system,
            l.source_pk AS left_external_id,
            le.display_name AS left_name,
            le.email AS left_email,
            le.attributes->>'city' AS left_city,
            le.attributes->>'state' AS left_state,
            COALESCE(
                le.attributes->>'record_type',
                le.attributes->>'constituent_type'
            ) AS left_record_type,

            r.source_system AS right_source_system,
            r.source_pk AS right_external_id,
            re.display_name AS right_name,
            re.email AS right_email,
            re.attributes->>'city' AS right_city,
            re.attributes->>'state' AS right_state,
            COALESCE(
                re.attributes->>'record_type',
                re.attributes->>'constituent_type'
            ) AS right_record_type
        FROM entity_matches m
        JOIN source_records l
            ON l.id = m.left_source_record_id
        JOIN entity_source_records lesr
            ON lesr.source_record_id = l.id
        JOIN entities le
            ON le.id = lesr.entity_id
        JOIN source_records r
            ON r.id = m.right_source_record_id
        JOIN entity_source_records resr
            ON resr.source_record_id = r.id
        JOIN entities re
            ON re.id = resr.entity_id
        WHERE m.status = %s
        ORDER BY m.score DESC
    """
    params = [status]

    if limit is not None:
        query += " LIMIT %s"
        params.append(limit)

    cur.execute(query, params)
    return cur.fetchall()


# get pending and recent entity matches for the stewardship queue page (Aayush)
@bp.route('/api/stewardship-queue')
def stewardship_queue():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            pending = get_matches(cur, "pending_review")

            cur.execute("""
                SELECT
                    m.id AS match_id,
                    le.display_name AS left_name,
                    re.display_name AS right_name,
                    m.score::float AS score,
                    m.status,
                    CASE
                        WHEN m.closed_by_match_id IS NOT NULL THEN 'Closed with match'
                        WHEN m.status = 'auto_accepted' THEN 'Auto'
                        ELSE COALESCE(reviewer.display_name, account.display_name, 'Deleted account')
                    END AS reviewer,
                    COALESCE(m.reviewed_at, m.created_at)::date::text AS date
                FROM entity_matches m
                JOIN source_records l
                    ON l.id = m.left_source_record_id
                JOIN entity_source_records lesr
                    ON lesr.source_record_id = l.id
                JOIN entities le
                    ON le.id = lesr.entity_id
                JOIN source_records r
                    ON r.id = m.right_source_record_id
                JOIN entity_source_records resr
                    ON resr.source_record_id = r.id
                JOIN entities re
                    ON re.id = resr.entity_id
                LEFT JOIN entities reviewer
                    ON reviewer.id = m.reviewed_by_entity_id
                LEFT JOIN users account
                    ON account.id = m.reviewed_by_user_id
                WHERE m.status IN (
                    'auto_accepted',
                    'confirmed',
                    'rejected'
                )
                ORDER BY COALESCE(m.reviewed_at, m.created_at) DESC
            """)

            recent = cur.fetchall()

    return jsonify({
        "pending": pending,
        "recent": recent,
    })


# get highest scoring discarded matches for possible review (Aayush)
@bp.route('/api/stewardship-queue/discarded')
def discarded_matches():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            discarded = get_matches(cur, "auto_rejected", 25)

    return jsonify({
        "discarded": discarded,
    })


# identifies the signed-in staff person who reviewed a match (Aayush)
def get_reviewer_id(cur):
    return get_staff_person_id(cur, g.user["staff_external_id"])

# resolves a card's source records to their final entities (Aayush)
def resolve_match_pair(cur, left_source_id, right_source_id):
    cur.execute(
        """
        SELECT e.id
        FROM entity_source_records esr
        JOIN entities e
            ON e.id = esr.entity_id
        WHERE esr.source_record_id IN (%s, %s)
        """,
        (left_source_id, right_source_id),
    )

    entities = cur.fetchall()

    if len(entities) != 2:
        return None

    return [
        get_final_entity(cur, entity["id"])
        for entity in entities
    ]

# identifies other pending cards for the same final pair (Aayush)
def find_related_pending_ids(cur, match_id, final_entities):
    target = frozenset(entity["id"] for entity in final_entities)

    cur.execute(
        """
        SELECT
            id,
            left_source_record_id,
            right_source_record_id
        FROM entity_matches
        WHERE status = 'pending_review'
          AND id <> %s
        """,
        (match_id,),
    )

    pending = cur.fetchall()
    related_ids = []

    for other in pending:
        pair = resolve_match_pair(
            cur,
            other["left_source_record_id"],
            other["right_source_record_id"],
        )

        if pair is None:
            continue

        other_pair = frozenset(entity["id"] for entity in pair)

        if other_pair == target:
            related_ids.append(other["id"])

    return related_ids

# closes duplicate pending cards without merging them (Aayush)
def close_related_pending(
    cur,
    related_ids,
    match_id,
    status,
    survivor_id,
    reviewer_id,
    user_id,
):
    if not related_ids:
        return 0

    cur.execute(
        """
        UPDATE entity_matches
        SET
            status = %s,
            entity_id = %s,
            reviewed_by_entity_id = %s,
            reviewed_by_user_id = %s,
            reviewed_at = now(),
            closed_by_match_id = %s
        WHERE id = ANY(%s::uuid[])
          AND status = 'pending_review'
        """,
        (
            status,
            survivor_id,
            reviewer_id,
            user_id,
            match_id,
            related_ids,
        ),
    )

    return cur.rowcount

# reopens a decision and the pending cards it originally closed (Aayush)
@bp.route('/api/matches/<match_id>/undo', methods=['POST'])
@require_login
def undo_match(match_id):
    try:
        uuid.UUID(match_id)
    except ValueError:
        return jsonify({"error": "Match not found"}), 404

    if g.user["role"] == "viewer":
        return jsonify({"error": "Viewer accounts cannot review matches"}), 403

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            # locks the decision so two undo requests cannot change it together
            cur.execute(
                """
                SELECT
                    status,
                    entity_id,
                    merged_entity_id,
                    closed_by_match_id
                FROM entity_matches
                WHERE id = %s
                FOR UPDATE
                """,
                (match_id,),
            )

            match = cur.fetchone()

            if match is None:
                return jsonify({"error": "Match not found"}), 404

            if match["status"] not in {"confirmed", "rejected"}:
                return jsonify({"error": "Match cannot be undone"}), 409

            if match["closed_by_match_id"] is None:
                if not reverse_merge(
                    cur,
                    match_id,
                    match["entity_id"],
                    match["merged_entity_id"],
                ):
                    return jsonify({"error": "Undo the later merge first"}), 409

                # reopens only cards still attached to this decision
                cur.execute(
                    """
                    UPDATE entity_matches
                    SET
                        status = 'pending_review',
                        entity_id = NULL,
                        merged_entity_id = NULL,
                        reviewed_by_entity_id = NULL,
                        reviewed_by_user_id = NULL,
                        reviewed_at = NULL,
                        closed_by_match_id = NULL
                    WHERE closed_by_match_id = %s
                      AND status IN ('confirmed', 'rejected')
                    """,
                    (match_id,),
                )

            cur.execute(
                """
                UPDATE entity_matches
                SET
                    status = 'pending_review',
                    entity_id = NULL,
                    merged_entity_id = NULL,
                    reviewed_by_entity_id = NULL,
                    reviewed_by_user_id = NULL,
                    reviewed_at = NULL,
                    closed_by_match_id = NULL
                WHERE id = %s
                """,
                (match_id,),
            )

            return jsonify({
                "match_id": match_id,
                "status": "pending_review",
            })

# records a decision and closes pending cards for the same final pair (Aayush)
@bp.route('/api/matches/<match_id>/decision', methods=['POST'])
@require_login
def decide_match(match_id):
    try:
        uuid.UUID(match_id)
    except ValueError:
        return jsonify({"error": "Match not found"}), 404

    data = request.get_json(silent=True) or {}
    decision = data.get("decision")

    if decision not in {"accept", "reject"}:
        return jsonify({"error": "Decision must be accept or reject"}), 400

    if g.user["role"] == "viewer":
        return jsonify({"error": "Viewer accounts cannot review matches"}), 403

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            # locks the card while its decision is being recorded
            cur.execute(
                """
                SELECT
                    id,
                    status,
                    entity_id,
                    merged_entity_id,
                    left_source_record_id,
                    right_source_record_id
                FROM entity_matches
                WHERE id = %s
                FOR UPDATE
                """,
                (match_id,),
            )

            match = cur.fetchone()

            if match is None:
                return jsonify({"error": "Match not found"}), 404

            if match["status"] not in {"pending_review", "auto_accepted", "auto_rejected"}:
                return jsonify({"error": "Match has already been reviewed"}), 409

            reviewer_id = get_reviewer_id(cur)

            if decision == "reject" and match["status"] == "auto_accepted":
                if not reverse_merge(
                    cur,
                    match_id,
                    match["entity_id"],
                    match["merged_entity_id"],
                ):
                    return jsonify({"error": "Undo the later merge first"}), 409

            # resolves the pair before accepting a merge or after reversing one
            final_entities = resolve_match_pair(
                cur,
                match["left_source_record_id"],
                match["right_source_record_id"],
            )

            if final_entities is None:
                return jsonify({"error": "Match entities could not be resolved"}), 500

            related_ids = find_related_pending_ids(
                cur,
                match_id,
                final_entities,
            )

            if decision == "reject":
                cur.execute(
                    """
                    UPDATE entity_matches
                    SET
                        status = 'rejected',
                        entity_id = NULL,
                        merged_entity_id = NULL,
                        reviewed_by_entity_id = %s,
                        reviewed_by_user_id = %s,
                        reviewed_at = now()
                    WHERE id = %s
                    """,
                    (
                        reviewer_id,
                        g.user["id"],
                        match_id,
                    ),
                )

                closed = close_related_pending(
                    cur,
                    related_ids,
                    match_id,
                    "rejected",
                    None,
                    reviewer_id,
                    g.user["id"],
                )

                return jsonify({
                    "match_id": match_id,
                    "status": "rejected",
                    "closed": closed,
                })

            left, right = final_entities

            if left["entity_type"] != right["entity_type"]:
                return jsonify({"error": "Match entities have different types"}), 409

            merged_entity_id = None

            if left["id"] == right["id"]:
                survivor = left
            else:
                survivor, duplicate = sorted(
                    final_entities,
                    key=lambda entity: (
                        entity["source_system"] != "salesforce",
                        entity["source_pk"],
                    ),
                )

                if survivor["entity_type"] == "person":
                    merge_persons(
                        cur,
                        survivor["id"],
                        duplicate["id"],
                        match_id,
                    )
                elif survivor["entity_type"] == "organization":
                    merge_companies(
                        cur,
                        survivor["id"],
                        duplicate["id"],
                        match_id,
                    )
                else:
                    return jsonify({"error": "Unsupported entity type"}), 409

                merged_entity_id = duplicate["id"]

            cur.execute(
                """
                UPDATE entity_matches
                SET
                    status = 'confirmed',
                    entity_id = %s,
                    merged_entity_id = %s,
                    reviewed_by_entity_id = %s,
                    reviewed_by_user_id = %s,
                    reviewed_at = now()
                WHERE id = %s
                """,
                (
                    survivor["id"],
                    merged_entity_id,
                    reviewer_id,
                    g.user["id"],
                    match_id,
                ),
            )

            closed = close_related_pending(
                cur,
                related_ids,
                match_id,
                "confirmed",
                survivor["id"],
                reviewer_id,
                g.user["id"],
            )

            return jsonify({
                "match_id": match_id,
                "status": "confirmed",
                "closed": closed,
            })


# def merge_companies(cur, survivor_id, duplicate_id):
#     # Makes sure there are no connecting edges (there shouldn't be)
#     cur.execute(
#         """
#         DELETE FROM edges
#         WHERE (from_entity_id = %(s)s AND to_entity_id = %(d)s)
#            OR (from_entity_id = %(d)s AND to_entity_id = %(s)s)
#         """,
#         {"s": survivor_id, "d": duplicate_id},
#     )
#     # Moves all activities from the duplicate company to the survivor company
#     cur.execute("UPDATE activities SET company_entity_id = %s WHERE company_entity_id = %s",
#         (survivor_id, duplicate_id),
#     )
#     activities_moved = cur.rowcount
#
#     # Moves edges pointing to the duplicate to the survivor
#     cur.execute(
#         "UPDATE edges SET to_entity_id = %s WHERE to_entity_id = %s",
#         (survivor_id, duplicate_id),
#     )
#     edges_moved = cur.rowcount
#
#     # Moves edges pointing from the company to the duplicate to the survivor
#     cur.execute(
#         "UPDATE edges SET from_entity_id = %s WHERE from_entity_id = %s",
#         (survivor_id, duplicate_id),
#     )
#     edges_moved += cur.rowcount
#
#     cur.execute(
#         "UPDATE entities SET merged_into_id = %s WHERE id = %s",
#         (survivor_id, duplicate_id),
#     )
#
#     return activities_moved, edges_moved