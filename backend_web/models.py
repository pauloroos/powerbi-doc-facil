"""
Modelos SQLAlchemy: User, Organization, Project, Document, DocumentVersion.
"""
from datetime import datetime
from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship
import uuid
import enum

from .database import Base


def uuid_str():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"
    id = Column(String(36), primary_key=True, default=uuid_str)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    memberships = relationship("OrganizationMember", back_populates="user")


class Organization(Base):
    __tablename__ = "organizations"
    id = Column(String(36), primary_key=True, default=uuid_str)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    stripe_customer_id = Column(String(255), nullable=True)
    stripe_subscription_status = Column(String(50), nullable=True)  # active, canceled, past_due, etc.
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    members = relationship("OrganizationMember", back_populates="organization")
    projects = relationship("Project", back_populates="organization")


class OrganizationRole(str, enum.Enum):
    admin = "admin"
    editor = "editor"
    viewer = "viewer"


class OrganizationMember(Base):
    __tablename__ = "organization_members"
    id = Column(String(36), primary_key=True, default=uuid_str)
    organization_id = Column(String(36), ForeignKey("organizations.id"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    role = Column(String(20), default=OrganizationRole.editor.value)
    created_at = Column(DateTime, default=datetime.utcnow)

    organization = relationship("Organization", back_populates="members")
    user = relationship("User", back_populates="memberships")


class Project(Base):
    __tablename__ = "projects"
    id = Column(String(36), primary_key=True, default=uuid_str)
    organization_id = Column(String(36), ForeignKey("organizations.id"), nullable=False)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    organization = relationship("Organization", back_populates="projects")
    documents = relationship("Document", back_populates="project")

    __table_args__ = ({"sqlite_autoincrement": False},)


class Document(Base):
    __tablename__ = "documents"
    id = Column(String(36), primary_key=True, default=uuid_str)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    project = relationship("Project", back_populates="documents")
    versions = relationship("DocumentVersion", back_populates="document", order_by="DocumentVersion.created_at.desc()")


class DocumentVersion(Base):
    __tablename__ = "document_versions"
    id = Column(String(36), primary_key=True, default=uuid_str)
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False)
    version_number = Column(Integer, nullable=False)
    author_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    file_path = Column(String(512), nullable=True)   # path relativo no storage
    metadata_path = Column(String(512), nullable=True)  # JSON de metadados da extração
    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="versions")


# Campos customizáveis (por organização ou projeto)
class CustomFieldType(str, enum.Enum):
    list_values = "list_values"
    text = "text"
    date = "date"
    integer = "integer"
    decimal = "decimal"


class CustomFieldDefinition(Base):
    __tablename__ = "custom_field_definitions"
    id = Column(String(36), primary_key=True, default=uuid_str)
    organization_id = Column(String(36), ForeignKey("organizations.id"), nullable=False)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=True)  # null = org-wide
    name = Column(String(255), nullable=False)
    field_type = Column(String(30), nullable=False)  # list_values, text, date, integer, decimal
    options = Column(Text, nullable=True)  # JSON array para list_values
    multi_value = Column(Boolean, default=False)
    required = Column(Boolean, default=False)


class CustomFieldValue(Base):
    __tablename__ = "custom_field_values"
    id = Column(String(36), primary_key=True, default=uuid_str)
    document_version_id = Column(String(36), ForeignKey("document_versions.id"), nullable=False)
    field_definition_id = Column(String(36), ForeignKey("custom_field_definitions.id"), nullable=False)
    value = Column(Text, nullable=True)  # JSON para multi_value ou valor único


# Fluxos de aprovação
class ApprovalFlow(Base):
    __tablename__ = "approval_flows"
    id = Column(String(36), primary_key=True, default=uuid_str)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False)
    name = Column(String(255), nullable=False)
    steps = Column(Text, nullable=True)  # JSON: lista de aprovadores


class ApprovalRequest(Base):
    __tablename__ = "approval_requests"
    id = Column(String(36), primary_key=True, default=uuid_str)
    document_version_id = Column(String(36), ForeignKey("document_versions.id"), nullable=False)
    flow_id = Column(String(36), ForeignKey("approval_flows.id"), nullable=False)
    status = Column(String(30), default="pending")  # pending, approved, rejected
    reviewer_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    comment = Column(Text, nullable=True)


# Auditoria
class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(String(36), primary_key=True, default=uuid_str)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    organization_id = Column(String(36), ForeignKey("organizations.id"), nullable=True)
    action = Column(String(100), nullable=False)
    resource_type = Column(String(50), nullable=True)
    resource_id = Column(String(36), nullable=True)
    details = Column(Text, nullable=True)  # JSON
    created_at = Column(DateTime, default=datetime.utcnow)
