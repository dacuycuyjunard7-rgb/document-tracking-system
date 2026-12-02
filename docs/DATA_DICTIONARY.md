# Data Dictionary (generated from models.py)


## accounts.Role

| Field | Type | Notes |
|---|---|---|
| name | CharField | max_length=50, unique=True |
| description | CharField | max_length=255, blank=True |
| is_active | BooleanField | default=True |

## accounts.User

| Field | Type | Notes |
|---|---|---|
| role | ForeignKey | -> Role, null=True |
| department | ForeignKey | -> organization.Department, null=True, blank=True |
| employee | OneToOneField | -> organization.Employee, null=True, blank=True |
| failed_attempts | PositiveSmallIntegerField | default=0 |
| locked_until | DateTimeField | null=True, blank=True |

## organization.Department

| Field | Type | Notes |
|---|---|---|
| name | CharField | max_length=150, unique=True |
| code | CharField | max_length=20, unique=True, blank=True, null=True |
| is_active | BooleanField | default=True |
| is_routing_destination | BooleanField | default=True |
| created_at | DateTimeField |  |

## organization.Employee

| Field | Type | Notes |
|---|---|---|
| employee_id | CharField | max_length=30, unique=True |
| full_name | CharField | max_length=150 |
| position | CharField | max_length=100, blank=True |
| department | ForeignKey | -> Department |
| email | EmailField | blank=True |
| contact_number | CharField | max_length=30, blank=True |
| is_active | BooleanField | default=True |

## organization.Sender

| Field | Type | Notes |
|---|---|---|
| employee | OneToOneField | -> Employee |
| is_active | BooleanField | default=True |

## organization.Receiver

| Field | Type | Notes |
|---|---|---|
| receiver_id | CharField | max_length=30, unique=True |
| name | CharField | max_length=150 |
| position | CharField | max_length=100, blank=True |
| department | ForeignKey | -> Department |
| office | CharField | max_length=150, blank=True |
| email | EmailField | blank=True |
| contact_number | CharField | max_length=30, blank=True |
| is_active | BooleanField | default=True |

## documents.DocumentType

| Field | Type | Notes |
|---|---|---|
| name | CharField | max_length=100, unique=True |
| description | CharField | max_length=255, blank=True |
| is_active | BooleanField | default=True |

## documents.DocumentStatus

| Field | Type | Notes |
|---|---|---|
| code | CharField | max_length=30, unique=True |
| label | CharField | max_length=50 |
| sort_order | PositiveSmallIntegerField | default=0 |
| color | CharField | max_length=20, default='#6c757d' |

## documents.DocumentCounter

| Field | Type | Notes |
|---|---|---|
| year | PositiveSmallIntegerField | unique=True |
| last_number | PositiveIntegerField | default=0 |

## documents.Document

| Field | Type | Notes |
|---|---|---|
| document_number | CharField | max_length=20, unique=True |
| document_type | ForeignKey | -> DocumentType |
| subject | CharField | max_length=255 |
| description | TextField | blank=True |
| sender | ForeignKey | -> organization.Sender |
| sender_department | ForeignKey | -> organization.Department |
| date_received | DateField | default=timezone.localdate |
| priority | CharField | max_length=10, default='NORMAL' |
| confidentiality | CharField | max_length=15, default='INTERNAL' |
| status | ForeignKey | -> DocumentStatus |
| current_department | ForeignKey | -> organization.Department, null=True, blank=True |
| current_receiver | ForeignKey | -> organization.Receiver, null=True, blank=True |
| is_locked | BooleanField | default=False |
| created_by | ForeignKey | -> ? |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |

## documents.DocumentFile

| Field | Type | Notes |
|---|---|---|
| document | ForeignKey | -> Document |
| original_name | CharField | max_length=255 |
| storage_path | CharField | max_length=500, unique=True |
| mime_type | CharField | max_length=100 |
| size_bytes | PositiveIntegerField |  |
| uploaded_by | ForeignKey | -> ? |
| uploaded_at | DateTimeField |  |
| is_deleted | BooleanField | default=False |

## routing.Routing

| Field | Type | Notes |
|---|---|---|
| document | ForeignKey | -> documents.Document |
| from_department | ForeignKey | -> organization.Department |
| to_department | ForeignKey | -> organization.Department |
| assigned_person | ForeignKey | -> organization.Receiver, null=True, blank=True |
| routing_date | DateTimeField |  |
| due_date | DateField |  |
| purpose | CharField | max_length=150 |
| instructions | TextField | blank=True |
| remarks | TextField | blank=True |
| state | CharField | max_length=10, default='ROUTED' |
| routed_by | ForeignKey | -> ? |
| received_by | ForeignKey | -> ?, null=True, blank=True |
| received_at | DateTimeField | null=True, blank=True |
| receipt_remarks | TextField | blank=True |
| is_overdue | BooleanField | default=False |

## routing.RoutingHistory

| Field | Type | Notes |
|---|---|---|
| document | ForeignKey | -> documents.Document |
| routing | ForeignKey | -> Routing, null=True |
| action_date | DateTimeField |  |
| from_department | ForeignKey | -> organization.Department |
| to_department | ForeignKey | -> organization.Department |
| action | CharField | max_length=30 |
| performed_by | ForeignKey | -> ? |
| remarks | TextField | blank=True |

## approvals.ApprovalLevel

| Field | Type | Notes |
|---|---|---|
| level_number | PositiveSmallIntegerField | unique=True |
| title | CharField | max_length=100 |
| approver_role | ForeignKey | -> accounts.Role, null=True, blank=True |
| is_active | BooleanField | default=True |

## approvals.Approval

| Field | Type | Notes |
|---|---|---|
| document | ForeignKey | -> documents.Document |
| level | ForeignKey | -> ApprovalLevel |
| approver | ForeignKey | -> ?, null=True, blank=True |
| status | CharField | max_length=20, default='PENDING' |
| decided_at | DateTimeField | null=True, blank=True |
| created_at | DateTimeField |  |

## approvals.ApprovalAction

| Field | Type | Notes |
|---|---|---|
| approval | ForeignKey | -> Approval |
| action | CharField | max_length=15 |
| actor | ForeignKey | -> ? |
| comments | TextField | blank=True |
| acted_at | DateTimeField |  |

## releases.ReleaseCounter

| Field | Type | Notes |
|---|---|---|
| year | PositiveSmallIntegerField | unique=True |
| last_number | PositiveIntegerField | default=0 |

## releases.Release

| Field | Type | Notes |
|---|---|---|
| release_number | CharField | max_length=25, unique=True |
| document | ForeignKey | -> documents.Document |
| released_to_department | ForeignKey | -> organization.Department |
| released_to_receiver | ForeignKey | -> organization.Receiver, null=True, blank=True |
| released_by | ForeignKey | -> ? |
| release_date | DateTimeField |  |
| purpose | CharField | max_length=150, blank=True |
| remarks | TextField | blank=True |
| acknowledged_at | DateTimeField | null=True, blank=True |

## tracking.TrackingHistory

| Field | Type | Notes |
|---|---|---|
| document | ForeignKey | -> documents.Document |
| occurred_at | DateTimeField |  |
| user | ForeignKey | -> ? |
| department | ForeignKey | -> organization.Department, null=True, blank=True |
| action | CharField | max_length=100 |
| previous_status | ForeignKey | -> documents.DocumentStatus, null=True, blank=True |
| new_status | ForeignKey | -> documents.DocumentStatus |
| remarks | TextField | blank=True |

## tracking.Notification

| Field | Type | Notes |
|---|---|---|
| recipient | ForeignKey | -> ? |
| document | ForeignKey | -> documents.Document |
| type | CharField | max_length=20 |
| message | CharField | max_length=255 |
| is_read | BooleanField | default=False |
| created_at | DateTimeField |  |

## audit.AuditLog

| Field | Type | Notes |
|---|---|---|
| user | ForeignKey | -> ?, null=True |
| action | CharField | max_length=150 |
| document | ForeignKey | -> documents.Document, null=True, blank=True |
| ip_address | GenericIPAddressField | null=True, blank=True |
| details | JSONField | default=dict, blank=True |
| created_at | DateTimeField |  |
