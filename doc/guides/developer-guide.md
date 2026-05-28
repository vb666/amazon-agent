# Developer Guide -- Amazon Cross-Border E-Commerce Agent

Technical guide for developers working on the Amazon intelligent operations agent.

---

## Table of Contents

- [Development Setup](#development-setup)
- [Code Structure](#code-structure)
- [Backend Architecture](#backend-architecture)
- [Frontend Architecture](#frontend-architecture)
- [Adding New Features](#adding-new-features)
- [Database Migrations](#database-migrations)
- [Testing](#testing)
- [Code Style and Conventions](#code-style-and-conventions)
- [Contributing](#contributing)

---

## Development Setup

### Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Python | 3.11+ | Backend runtime |
| Node.js | 18 LTS+ | Frontend build |
| PostgreSQL | 15+ | Primary database |
| Redis | 7+ | Cache and task queue |
| Git | 2.x+ | Version control |

### Backend Setup

```bash
# Clone the repository
git clone <repository-url>
cd agent

# Create Python virtual environment
python3.11 -m venv venv
source venv/bin/activate    # Linux/macOS
# or
venv\Scripts\activate       # Windows

# Install system dependencies (Linux)
sudo apt-get install -y gcc libpq-dev

# Install Python dependencies
cd project/backend
pip install -r requirements.txt

# Create .env file from template
cp ../../.env.example ../../.env
# Edit .env with your configuration

# Initialize the database
psql -U postgres -f ../../database/init.sql

# Start the backend with hot-reload
uvicorn main:app --reload --host 0.0.0.0 --port 2001
```

### Frontend Setup

```bash
cd project/frontend

# Install dependencies
npm install

# Start development server
npm run dev
# Access at http://localhost:1003
```

### Using Docker (Alternative)

```bash
# From project root
docker-compose up -d

# View logs
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Verifying the Setup

1. Backend health check: `curl http://localhost:2001/health`
2. API docs: http://localhost:2001/docs
3. Frontend: http://localhost:1003
4. Database: `psql -U postgres -d amazon_agent -c "\dt"`

---

## Code Structure

```
amazon-agent/
├── .env.example                    # Environment variable template
├── CLAUDE.md                       # AI agent instructions
├── DESIGN.md                       # Technical design document
├── README.md                       # Project documentation
├── docker-compose.yml              # Docker orchestration
│
├── doc/                            # Documentation
│   ├── api/endpoints.md            # API reference
│   ├── database/schema.md          # Database schema
│   └── guides/                     # User and developer guides
│
├── database/
│   └── init.sql                    # Database initialization script
│
├── project/
│   ├── backend/                    # Python/FastAPI backend
│   │   ├── main.py                 # Application entry point
│   │   ├── requirements.txt        # Python dependencies
│   │   ├── app/
│   │   │   ├── api/                # API route handlers
│   │   │   │   ├── v1/endpoints/   # Versioned endpoint modules
│   │   │   │   └── deps.py         # Dependency injection
│   │   │   ├── core/               # Core configuration
│   │   │   │   ├── config.py       # Settings management
│   │   │   │   ├── security.py     # JWT and password hashing
│   │   │   │   └── database.py     # Database connection
│   │   │   ├── models/             # SQLAlchemy ORM models
│   │   │   ├── schemas/            # Pydantic validation models
│   │   │   ├── services/           # Business logic layer
│   │   │   ├── tasks/              # Celery async tasks
│   │   │   ├── crew/               # CrewAI agent definitions
│   │   │   └── utils/              # Utility functions
│   │   ├── alembic/                # Database migrations
│   │   └── tests/                  # Test suite
│   │
│   └── frontend/                   # React/TypeScript frontend
│       ├── src/
│       │   ├── components/         # Reusable UI components
│       │   ├── pages/              # Page-level components
│       │   ├── services/           # API client functions
│       │   ├── stores/             # Zustand state stores
│       │   ├── layouts/            # Layout components
│       │   ├── hooks/              # Custom React hooks
│       │   ├── i18n/               # Internationalization
│       │   └── utils/              # Utility functions
│       ├── package.json
│       └── vite.config.ts
│
└── utils/
    ├── crawlers/                   # Web scraping modules
    │   ├── alibaba_crawler.py      # 1688 data extraction
    │   └── amazon_crawler.py       # Amazon data extraction
    └── rpa/                        # Browser automation
        └── amazon_rpa.py           # Amazon Seller Central RPA
```

---

## Backend Architecture

### Request Lifecycle

```
Client Request
    │
    ▼
FastAPI Router (app/api/v1/endpoints/*.py)
    │
    ▼
Dependency Injection (app/api/deps.py)
    │ - Authentication (JWT verification)
    │ - Database session
    │ - Current user
    ▼
Service Layer (app/services/*.py)
    │ - Business logic
    │ - Data validation
    │ - External API calls
    ▼
Data Layer (app/models/*.py)
    │ - SQLAlchemy ORM
    │ - Database queries
    ▼
PostgreSQL / Redis / MinIO
```

### Adding a New API Endpoint

1. **Define the route** in `app/api/v1/endpoints/`:

```python
# app/api/v1/endpoints/my_feature.py
from fastapi import APIRouter, Depends
from app.api.deps import get_current_user, get_db
from app.schemas.my_feature import MyFeatureCreate, MyFeatureResponse

router = APIRouter()

@router.get("/")
async def list_features(
    db=Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Implementation here
    pass

@router.post("/")
async def create_feature(
    data: MyFeatureCreate,
    db=Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Implementation here
    pass
```

2. **Register the router** in `app/api/v1/router.py`:

```python
from app.api.v1.endpoints import my_feature

api_router.include_router(
    my_feature.router,
    prefix="/my-feature",
    tags=["My Feature"],
)
```

3. **Define schemas** in `app/schemas/`:

```python
# app/schemas/my_feature.py
from pydantic import BaseModel
from typing import Optional

class MyFeatureCreate(BaseModel):
    name: str
    description: Optional[str] = None

class MyFeatureResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]

    class Config:
        from_attributes = True
```

4. **Create the model** in `app/models/`:

```python
# app/models/my_feature.py
from sqlalchemy import Column, BigInteger, String, Text, TIMESTAMP
from sqlalchemy.sql import func
from app.core.database import Base

class MyFeature(Base):
    __tablename__ = "my_features"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    created_at = Column(TIMESTAMP, server_default=func.now())
```

5. **Add business logic** in `app/services/`:

```python
# app/services/my_feature_service.py
from sqlalchemy.orm import Session
from app.models.my_feature import MyFeature

class MyFeatureService:
    @staticmethod
    def list_all(db: Session):
        return db.query(MyFeature).all()

    @staticmethod
    def create(db: Session, data: dict):
        feature = MyFeature(**data)
        db.add(feature)
        db.commit()
        db.refresh(feature)
        return feature
```

### Adding a Background Task

1. **Define the task** in `app/tasks/`:

```python
# app/tasks/my_tasks.py
from app.core.celery_app import celery_app

@celery_app.task(bind=True, max_retries=3)
def my_background_task(self, task_data: dict):
    try:
        # Long-running work here
        result = process_data(task_data)
        return {"status": "completed", "result": result}
    except Exception as exc:
        self.retry(exc=exc, countdown=60)
```

2. **Trigger the task** from an endpoint:

```python
from app.tasks.my_tasks import my_background_task

@router.post("/process")
async def start_processing(data: dict):
    task = my_background_task.delay(data)
    return {"task_id": task.id, "status": "pending"}
```

### Authentication

All endpoints (except login) require a JWT token:

```
Authorization: Bearer <access_token>
```

The token is validated in `app/api/deps.py` via the `get_current_user` dependency.

**Roles:**
- `admin`: Full access, user management
- `operator`: CRUD operations, listing management
- `viewer`: Read-only access

---

## Frontend Architecture

### State Management

The frontend uses Zustand for state management:

```typescript
// src/stores/myStore.ts
import { create } from 'zustand';

interface MyState {
  items: Item[];
  loading: boolean;
  fetchItems: () => Promise<void>;
  addItem: (item: Item) => void;
}

export const useMyStore = create<MyState>((set) => ({
  items: [],
  loading: false,
  fetchItems: async () => {
    set({ loading: true });
    const items = await api.getItems();
    set({ items, loading: false });
  },
  addItem: (item) => set((state) => ({ items: [...state.items, item] })),
}));
```

### API Client

API calls are organized in `src/services/`:

```typescript
// src/services/myFeature.ts
import { request } from '@/utils/request';

export async function getFeatures(params?: FeatureQuery) {
  return request.get('/api/v1/my-feature', { params });
}

export async function createFeature(data: FeatureCreate) {
  return request.post('/api/v1/my-feature', data);
}
```

### Adding a New Page

1. Create the page component in `src/pages/`
2. Add the route in `src/App.tsx`
3. Create the API service in `src/services/`
4. Create a Zustand store if needed in `src/stores/`

---

## Database Migrations

This project uses Alembic for schema migrations.

### Creating a Migration

```bash
cd project/backend

# Auto-generate migration from model changes
alembic revision --autogenerate -m "add_my_feature_table"

# Review the generated file in alembic/versions/
# Edit if needed before applying
```

### Applying Migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Apply one migration forward
alembic upgrade +1

# Rollback one migration
alembic downgrade -1

# Check current version
alembic current

# View migration history
alembic history
```

### Migration Best Practices

- Always review auto-generated migrations before applying
- Test migrations on a development database first
- Include both `upgrade()` and `downgrade()` implementations
- Use `op.batch_alter_table()` for SQLite compatibility
- Add data migrations for populating new columns

---

## Testing

### Running Tests

```bash
cd project/backend

# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_products.py

# Run with coverage report
pytest --cov=app --cov-report=html
```

### Writing Tests

```python
# tests/test_products.py
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_create_product(auth_headers):
    response = client.post(
        "/api/v1/products",
        json={
            "title_cn": "Test Product",
            "title_en": "Test Product",
            "category": "Kitchen",
        },
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 200
    assert data["data"]["title_cn"] == "Test Product"

def test_list_products(auth_headers):
    response = client.get("/api/v1/products", headers=auth_headers)
    assert response.status_code == 200
    assert "items" in response.json()["data"]
```

### Test Structure

- `tests/conftest.py`: Shared fixtures (test database, auth headers)
- `tests/test_*.py`: Test modules organized by feature
- Use `pytest.fixture` for reusable test data
- Mock external services (AI APIs, Amazon API) in tests

---

## Code Style and Conventions

### Python (Backend)

- Follow PEP 8
- Use type hints for all function signatures
- Use docstrings for modules, classes, and public methods
- Import order: stdlib, third-party, local (use `isort`)
- Maximum line length: 88 characters (Black formatter)

```python
# Good
from typing import Optional, List
from sqlalchemy.orm import Session

from app.models.product import Product
from app.schemas.product import ProductCreate


def get_products(
    db: Session,
    store_id: Optional[int] = None,
    status: Optional[str] = None,
) -> List[Product]:
    """Retrieve products with optional filtering."""
    query = db.query(Product)
    if store_id:
        query = query.filter(Product.store_id == store_id)
    if status:
        query = query.filter(Product.status == status)
    return query.all()
```

### TypeScript (Frontend)

- Follow the project's ESLint configuration
- Use functional components with hooks
- Use TypeScript interfaces for all props and state
- Prefer named exports over default exports

```typescript
// Good
interface ProductCardProps {
  product: Product;
  onSelect: (id: number) => void;
}

export const ProductCard: React.FC<ProductCardProps> = ({ product, onSelect }) => {
  return (
    <div onClick={() => onSelect(product.id)}>
      {product.title_en}
    </div>
  );
};
```

### Commit Messages

Follow conventional commits:

```
<type>(<scope>): <subject>

# Examples
feat(titles): add AI title generation endpoint
fix(crawler): fix 1688 pagination parsing
docs(readme): update deployment instructions
refactor(api): extract common query logic
test(products): add CRUD operation tests
```

**Types:** `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

---

## Contributing

### Workflow

1. Create a feature branch from `main`
2. Make your changes following the conventions above
3. Write or update tests for your changes
4. Ensure all tests pass: `pytest`
5. Update documentation if needed
6. Submit a pull request with a clear description

### Pull Request Checklist

- [ ] Code follows project style guidelines
- [ ] Tests pass locally
- [ ] New features have corresponding tests
- [ ] Documentation is updated
- [ ] Database migrations are included (if applicable)
- [ ] No secrets or credentials in the code

### Code Review

All pull requests require review before merging. Reviewers will check for:

- Correctness and logic errors
- Test coverage
- Security implications
- Performance considerations
- Code style compliance

---

*Last updated: 2026-05-28*
