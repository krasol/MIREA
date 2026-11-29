"""Локальное ревью логики: SQLite и адаптер sync Session, НЕ облачный тест."""
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from models import Base, Task
from models.task import today_utc
from datetime import timedelta
from database import get_async_session
from main import app
from check_api import run_cases

engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool,execution_options={'schema_translate_map':{'public':None}})
Base.metadata.create_all(engine)
with Session(engine) as seed:
    for i in range(8):
        seed.add(Task(title=f'Seed task {i+1}', is_important=i%4<2,
                      deadline_at=today_utc()+timedelta(days=3 if i%2==0 else 7),
                      completed=i==7))
    seed.commit()

class Adapter:
    def __init__(self,s): self.s=s
    def add(self,*a): return self.s.add(*a)
    async def execute(self,*a): return self.s.execute(*a)
    async def scalars(self,*a): return self.s.scalars(*a)
    async def commit(self): return self.s.commit()
    async def refresh(self,*a): return self.s.refresh(*a)
    async def delete(self,*a): return self.s.delete(*a)

async def dependency():
    with Session(engine,expire_on_commit=False) as s: yield Adapter(s)

app.dependency_overrides[get_async_session]=dependency
client=TestClient(app)  # no lifespan: cloud startup intentionally not exercised

def request(method,path,body):
    r=client.request(method,path,json=body) if body is not None else client.request(method,path)
    return r.status_code,r.json()

if __name__=='__main__':
    results=run_cases(request)
    print(f'Local SQLite adapter: {sum(r["passed"] for r in results)}/{len(results)}')
    raise SystemExit(int(len(results)!=35 or not all(r['passed'] for r in results)))
