# Changelog

All notable changes to the Amazon Cross-Border E-Commerce Agent project.

---

## [1.0.0] - 2026-05-28

### Added

**Core Features:**
- Product Sourcing Center: 1688/Alibaba product crawling, Amazon competitor analysis
- Title Workshop: AI-powered title generation with MiMo, Claude, and GPT-4 support
- Image Workshop: Template-based image generation, AI image generation via Volcengine
- Listing Management: Review workflow, RPA-based Amazon listing publishing
- Operations Monitoring: Inventory, price, review, and BSR monitoring with alerts
- Smart Pipeline: End-to-end automation from sourcing to publishing
- Data Dashboard: Cross-module statistics and visualization

**Backend (FastAPI):**
- RESTful API with 20+ endpoint modules
- JWT authentication with role-based access control (admin/operator/viewer)
- SQLAlchemy ORM with PostgreSQL 15
- Celery async task queue with Redis broker
- Rate limiting (Redis-backed with memory fallback)
- Audit logging middleware
- Request sanitization and security headers
- Health check endpoint with component diagnostics
- WebSocket real-time communication
- Alembic database migrations

**Frontend (React + TypeScript):**
- Ant Design 5.x component library with Pro Components
- ECharts data visualization
- Zustand state management
- Vite 5.x build toolchain
- i18n internationalization support

**Infrastructure:**
- Docker Compose orchestration (PostgreSQL, Redis, MinIO, backend, frontend)
- MinIO object storage for images
- Nginx reverse proxy configuration for production
- Automated backup scripts

**AI Services:**
- MiMo (Xiaomi) text generation integration
- Volcengine doubao-seedream image generation
- Claude 3.5 Sonnet backup text generation
- OpenAI GPT-4 backup text generation

**Crawling & Automation:**
- 1688 product data crawler (Playwright)
- Amazon competitor data crawler
- Amazon Seller Central RPA automation
- 1688 Chrome login with cookie management

**Compliance:**
- Title compliance validation
- Bullet points validation
- Search terms validation
- Listing comprehensive validation

### Documentation

- README.md: Project overview, quick start, API reference
- DESIGN.md: Technical architecture, database design, API design
- doc/api/endpoints.md: Complete API endpoint reference
- doc/database/schema.md: Database schema documentation
- doc/guides/deployment.md: Deployment guide (Docker, manual, production)
- doc/guides/user-guide.md: End-user guide
- doc/guides/developer-guide.md: Developer guide
- doc/amazon-listing-rules.md: Amazon listing compliance rules

---

## Version History

| Version | Date | Description |
|---------|------|-------------|
| 1.0.0 | 2026-05-28 | Initial release |
