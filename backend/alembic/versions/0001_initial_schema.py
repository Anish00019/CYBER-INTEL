"""Initial CYBER-INTEL schema.

Revision ID: 0001_initial_schema
Revises: None
Create Date: 2026-08-22
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_categories")),
    )
    op.create_index(op.f("ix_categories_name"), "categories", ["name"], unique=True)

    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=32), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_roles")),
    )
    op.create_index(op.f("ix_roles_name"), "roles", ["name"], unique=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("phone_number", sa.String(length=32), nullable=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], name=op.f("fk_users_role_id_roles"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_index(op.f("ix_users_role_id"), "users", ["role_id"])

    op.create_table(
        "complaints",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_number", sa.String(length=32), nullable=False),
        sa.Column("citizen_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("incident_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("incident_type", sa.String(length=100), nullable=True),
        sa.Column("amount_lost", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("contact_info", sa.Text(), nullable=True),
        sa.Column("phone_number", sa.String(length=32), nullable=True),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("upi_id", sa.String(length=128), nullable=True),
        sa.Column("transaction_id", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column("subcategory", sa.String(length=120), nullable=True),
        sa.Column("classification_confidence", sa.Float(), nullable=True),
        sa.Column("risk_score", sa.Integer(), nullable=True),
        sa.Column("risk_level", sa.String(length=20), nullable=True),
        sa.Column("risk_factors", sa.JSON(), nullable=False),
        sa.Column("routing_queue", sa.String(length=120), nullable=True),
        sa.Column("ai_summary", sa.Text(), nullable=True),
        sa.Column("embedding", sa.JSON(), nullable=True),
        sa.Column("embedding_model", sa.String(length=120), nullable=True),
        sa.Column("analysis_version", sa.String(length=50), nullable=True),
        sa.Column("extra_metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("amount_lost IS NULL OR amount_lost >= 0", name=op.f("ck_complaints_amount_lost_non_negative")),
        sa.CheckConstraint(
            "classification_confidence IS NULL OR (classification_confidence >= 0 AND classification_confidence <= 1)",
            name=op.f("ck_complaints_classification_confidence_range"),
        ),
        sa.CheckConstraint("risk_score IS NULL OR (risk_score >= 0 AND risk_score <= 100)", name=op.f("ck_complaints_risk_score_range")),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], name=op.f("fk_complaints_category_id_categories"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["citizen_id"], ["users.id"], name=op.f("fk_complaints_citizen_id_users"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_complaints")),
    )
    op.create_index(op.f("ix_complaints_case_number"), "complaints", ["case_number"], unique=True)
    op.create_index(op.f("ix_complaints_category"), "complaints", ["category"])
    op.create_index(op.f("ix_complaints_category_id"), "complaints", ["category_id"])
    op.create_index(op.f("ix_complaints_citizen_id"), "complaints", ["citizen_id"])
    op.create_index(op.f("ix_complaints_risk_level"), "complaints", ["risk_level"])
    op.create_index(op.f("ix_complaints_routing_queue"), "complaints", ["routing_queue"])
    op.create_index(op.f("ix_complaints_status"), "complaints", ["status"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("complaint_id", sa.Uuid(), nullable=True),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["complaint_id"], ["complaints.id"], name=op.f("fk_audit_logs_complaint_id_complaints"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_audit_logs_user_id_users"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_logs")),
    )
    op.create_index(op.f("ix_audit_logs_action"), "audit_logs", ["action"])
    op.create_index(op.f("ix_audit_logs_complaint_id"), "audit_logs", ["complaint_id"])
    op.create_index(op.f("ix_audit_logs_created_at"), "audit_logs", ["created_at"])
    op.create_index(op.f("ix_audit_logs_user_id"), "audit_logs", ["user_id"])

    op.create_table(
        "case_assignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("complaint_id", sa.Uuid(), nullable=False),
        sa.Column("investigator_id", sa.Uuid(), nullable=True),
        sa.Column("assigned_by_id", sa.Uuid(), nullable=True),
        sa.Column("queue_name", sa.String(length=120), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("unassigned_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["assigned_by_id"], ["users.id"], name=op.f("fk_case_assignments_assigned_by_id_users"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["complaint_id"], ["complaints.id"], name=op.f("fk_case_assignments_complaint_id_complaints"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["investigator_id"], ["users.id"], name=op.f("fk_case_assignments_investigator_id_users"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_case_assignments")),
    )
    op.create_index(op.f("ix_case_assignments_complaint_id"), "case_assignments", ["complaint_id"])
    op.create_index(op.f("ix_case_assignments_investigator_id"), "case_assignments", ["investigator_id"])
    op.create_index(op.f("ix_case_assignments_is_active"), "case_assignments", ["is_active"])
    op.create_index(op.f("ix_case_assignments_queue_name"), "case_assignments", ["queue_name"])

    op.create_table(
        "entities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("complaint_id", sa.Uuid(), nullable=False),
        sa.Column("entity_type", sa.String(length=50), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("normalized_value", sa.String(length=500), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("start_char", sa.Integer(), nullable=True),
        sa.Column("end_char", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("confidence IS NULL OR (confidence >= 0 AND confidence <= 1)", name=op.f("ck_entities_confidence_range")),
        sa.ForeignKeyConstraint(["complaint_id"], ["complaints.id"], name=op.f("fk_entities_complaint_id_complaints"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_entities")),
    )
    op.create_index(op.f("ix_entities_complaint_id"), "entities", ["complaint_id"])
    op.create_index(op.f("ix_entities_entity_type"), "entities", ["entity_type"])
    op.create_index(op.f("ix_entities_normalized_value"), "entities", ["normalized_value"])

    op.create_table(
        "evidence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("complaint_id", sa.Uuid(), nullable=False),
        sa.Column("uploaded_by_id", sa.Uuid(), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("stored_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_path", sa.Text(), nullable=False),
        sa.Column("content_type", sa.String(length=120), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256_hash", sa.String(length=64), nullable=True),
        sa.Column("extracted_text", sa.Text(), nullable=True),
        sa.Column("ocr_status", sa.String(length=32), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["complaint_id"], ["complaints.id"], name=op.f("fk_evidence_complaint_id_complaints"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["uploaded_by_id"], ["users.id"], name=op.f("fk_evidence_uploaded_by_id_users"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_evidence")),
        sa.UniqueConstraint("stored_filename", name=op.f("uq_evidence_stored_filename")),
    )
    op.create_index(op.f("ix_evidence_complaint_id"), "evidence", ["complaint_id"])
    op.create_index(op.f("ix_evidence_sha256_hash"), "evidence", ["sha256_hash"])
    op.create_index(op.f("ix_evidence_uploaded_by_id"), "evidence", ["uploaded_by_id"])

    op.create_table(
        "investigator_notes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("complaint_id", sa.Uuid(), nullable=False),
        sa.Column("author_id", sa.Uuid(), nullable=False),
        sa.Column("note_text", sa.Text(), nullable=False),
        sa.Column("is_internal", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], name=op.f("fk_investigator_notes_author_id_users"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["complaint_id"], ["complaints.id"], name=op.f("fk_investigator_notes_complaint_id_complaints"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_investigator_notes")),
    )
    op.create_index(op.f("ix_investigator_notes_author_id"), "investigator_notes", ["author_id"])
    op.create_index(op.f("ix_investigator_notes_complaint_id"), "investigator_notes", ["complaint_id"])

    op.create_table(
        "routing_rules",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("queue_name", sa.String(length=120), nullable=False),
        sa.Column("priority_level", sa.String(length=20), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], name=op.f("fk_routing_rules_category_id_categories"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name=op.f("fk_routing_rules_created_by_id_users"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_routing_rules")),
        sa.UniqueConstraint("category_id", name="uq_routing_rules_category_id"),
    )
    op.create_index(op.f("ix_routing_rules_category_id"), "routing_rules", ["category_id"])
    op.create_index(op.f("ix_routing_rules_queue_name"), "routing_rules", ["queue_name"])

    op.create_table(
        "similar_cases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_complaint_id", sa.Uuid(), nullable=False),
        sa.Column("related_complaint_id", sa.Uuid(), nullable=False),
        sa.Column("similarity_score", sa.Float(), nullable=False),
        sa.Column("similarity_method", sa.String(length=80), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("similarity_score >= 0 AND similarity_score <= 1", name=op.f("ck_similar_cases_similarity_score_range")),
        sa.CheckConstraint("source_complaint_id <> related_complaint_id", name=op.f("ck_similar_cases_different_complaints")),
        sa.ForeignKeyConstraint(["related_complaint_id"], ["complaints.id"], name=op.f("fk_similar_cases_related_complaint_id_complaints"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_complaint_id"], ["complaints.id"], name=op.f("fk_similar_cases_source_complaint_id_complaints"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_similar_cases")),
        sa.UniqueConstraint("source_complaint_id", "related_complaint_id", "similarity_method", name="uq_similar_cases_source_related_method"),
    )
    op.create_index(op.f("ix_similar_cases_related_complaint_id"), "similar_cases", ["related_complaint_id"])
    op.create_index(op.f("ix_similar_cases_similarity_score"), "similar_cases", ["similarity_score"])
    op.create_index(op.f("ix_similar_cases_source_complaint_id"), "similar_cases", ["source_complaint_id"])

    op.create_table(
        "url_analysis",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("complaint_id", sa.Uuid(), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("risk", sa.String(length=20), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("indicators", sa.JSON(), nullable=False),
        sa.Column("analyzer_version", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("score >= 0 AND score <= 100", name=op.f("ck_url_analysis_url_score_range")),
        sa.ForeignKeyConstraint(["complaint_id"], ["complaints.id"], name=op.f("fk_url_analysis_complaint_id_complaints"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_url_analysis")),
    )
    op.create_index(op.f("ix_url_analysis_complaint_id"), "url_analysis", ["complaint_id"])
    op.create_index(op.f("ix_url_analysis_risk"), "url_analysis", ["risk"])


def downgrade() -> None:
    op.drop_index(op.f("ix_url_analysis_risk"), table_name="url_analysis")
    op.drop_index(op.f("ix_url_analysis_complaint_id"), table_name="url_analysis")
    op.drop_table("url_analysis")

    op.drop_index(op.f("ix_similar_cases_source_complaint_id"), table_name="similar_cases")
    op.drop_index(op.f("ix_similar_cases_similarity_score"), table_name="similar_cases")
    op.drop_index(op.f("ix_similar_cases_related_complaint_id"), table_name="similar_cases")
    op.drop_table("similar_cases")

    op.drop_index(op.f("ix_routing_rules_queue_name"), table_name="routing_rules")
    op.drop_index(op.f("ix_routing_rules_category_id"), table_name="routing_rules")
    op.drop_table("routing_rules")

    op.drop_index(op.f("ix_investigator_notes_complaint_id"), table_name="investigator_notes")
    op.drop_index(op.f("ix_investigator_notes_author_id"), table_name="investigator_notes")
    op.drop_table("investigator_notes")

    op.drop_index(op.f("ix_evidence_uploaded_by_id"), table_name="evidence")
    op.drop_index(op.f("ix_evidence_sha256_hash"), table_name="evidence")
    op.drop_index(op.f("ix_evidence_complaint_id"), table_name="evidence")
    op.drop_table("evidence")

    op.drop_index(op.f("ix_entities_normalized_value"), table_name="entities")
    op.drop_index(op.f("ix_entities_entity_type"), table_name="entities")
    op.drop_index(op.f("ix_entities_complaint_id"), table_name="entities")
    op.drop_table("entities")

    op.drop_index(op.f("ix_case_assignments_queue_name"), table_name="case_assignments")
    op.drop_index(op.f("ix_case_assignments_is_active"), table_name="case_assignments")
    op.drop_index(op.f("ix_case_assignments_investigator_id"), table_name="case_assignments")
    op.drop_index(op.f("ix_case_assignments_complaint_id"), table_name="case_assignments")
    op.drop_table("case_assignments")

    op.drop_index(op.f("ix_audit_logs_user_id"), table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_created_at"), table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_complaint_id"), table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_action"), table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index(op.f("ix_complaints_status"), table_name="complaints")
    op.drop_index(op.f("ix_complaints_routing_queue"), table_name="complaints")
    op.drop_index(op.f("ix_complaints_risk_level"), table_name="complaints")
    op.drop_index(op.f("ix_complaints_citizen_id"), table_name="complaints")
    op.drop_index(op.f("ix_complaints_category_id"), table_name="complaints")
    op.drop_index(op.f("ix_complaints_category"), table_name="complaints")
    op.drop_index(op.f("ix_complaints_case_number"), table_name="complaints")
    op.drop_table("complaints")

    op.drop_index(op.f("ix_users_role_id"), table_name="users")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")

    op.drop_index(op.f("ix_roles_name"), table_name="roles")
    op.drop_table("roles")

    op.drop_index(op.f("ix_categories_name"), table_name="categories")
    op.drop_table("categories")
