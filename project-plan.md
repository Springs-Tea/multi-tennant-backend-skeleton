multi-tenant-app-starter — Multi-Tenant SaaS Backend Skeleton

Amaç

Gerçek “enterprise-ready” multi-tenant temel: organization/workspace izolasyonu + invite + tenant-role.

Stack
	•	Backend: Django + DRF
	•	Multi-tenancy: django-tenants (Postgres schema-based) veya row-level tenant_id (daha basit)
	•	DB: PostgreSQL
	•	Async mail/invite: Celery + Redis (opsiyonel)
	•	Docs/Test: OpenAPI + pytest

MVP Özellikler
	•	Organization (tenant) oluşturma
	•	Tenant isolation (tenant context middleware)
	•	Invite flow (email token / accept)
	•	Tenant içinde rol: Owner/Admin/Member
	•	Cross-tenant superadmin endpointleri (opsiyonel)

Veri Modeli
	•	Tenant(organization)
	•	TenantUser(user, tenant, role)
	•	Invite(tenant, email, token, status, expires_at)

Endpoint Planı
	•	POST /api/v1/tenants
	•	GET /api/v1/tenants/me
	•	POST /api/v1/tenants/{id}/invites
	•	POST /api/v1/invites/accept
	•	Tenant-scoped örnek kaynak: /api/v1/projects (tenant filtreli)

Docker
	•	api + db(postgres) + opsiyonel redis + worker

Milestones
	1.	Tenant isolation yöntemi (schema veya tenant_id)
	2.	Invite + acceptance
	3.	Role-per-tenant + permission
	4.	Docs + tests
