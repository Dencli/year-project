from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import get_db
from app.main import app
from app.models import Prediction
from tests.test_api import valid_data

client = TestClient(app)


@pytest.fixture
def auth(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('AUTH_USERNAME', 'admin')
    monkeypatch.setenv('AUTH_PASSWORD', 'test-password')
    monkeypatch.setenv('JWT_SECRET', 'test-secret-for-jwt-signing-at-least-32-bytes')


def test_forward_is_saved(test_database: Engine) -> None:
    for age in ['до 6 мес', '3-7 лет']:
        animal = valid_data.copy()
        animal['age_group'] = age
        response = client.post('/forward', json=animal)
        assert response.status_code == 200
    expected = response.json()
    response = client.get('/history', params={'animal_type': 'cat', 'limit': 1})
    assert response.status_code == 200
    data = response.json()
    assert data['total'] == 2
    assert len(data['items']) == 1
    item = data['items'][0]
    assert item['animal']['age_group'] == '3-7 лет'

    # точные координаты и признаки утечки не попадают в историю
    for field in ['latitude', 'longitude', 'sex', 'intake_year']:
        assert field not in item['animal']

    with Session(test_database) as db:
        records = db.scalars(select(Prediction)).all()
        for record in records:
            for field in ['latitude', 'longitude', 'sex', 'intake_year']:
                assert field not in record.animal
    assert item['duration_ms'] >= 0
    assert item['probability'] == pytest.approx(expected['probability'])
    # проверяем фильтр и следующую страницу
    dogs = client.get('/history', params={'animal_type': 'dog'}).json()
    assert dogs['total'] == 0

    page = client.get('/history', params={'offset': 1}).json()
    assert page['items'][0]['animal']['age_group'] == 'до 6 мес'
    prediction = item['prediction']
    assert client.get('/history', params={'prediction': prediction}).status_code == 200
    assert client.get('/history', params={'limit': 0}).status_code == 422


def test_stats() -> None:
    empty = client.get('/stats')
    assert empty.status_code == 200
    assert empty.json()['total'] == 0
    assert empty.json()['p95_ms'] is None

    response = client.post('/forward', json=valid_data)
    assert response.status_code == 200
    stats = client.get('/stats').json()
    assert stats['total'] == 1
    assert stats['positive'] == response.json()['prediction']
    assert stats['p50_ms'] == stats['p95_ms'] == stats['p99_ms']
    assert stats['mean_ms'] >= 0

    client.post('/forward', json=valid_data)
    stats = client.get('/stats').json()
    assert stats['total'] == 2
    assert 0 <= stats['p50_ms'] <= stats['p95_ms'] <= stats['p99_ms']


def test_delete_requires_token(auth: None) -> None:
    assert client.post('/forward', json=valid_data).status_code == 200
    assert client.delete('/history').status_code == 401
    invalid = client.delete('/history', headers={'Authorization': 'Bearer invalid'})
    assert invalid.status_code == 401
    assert client.get('/history').json()['total'] == 1

    wrong = client.post('/auth/token', data={'username': 'admin', 'password': 'wrong'})
    assert wrong.status_code == 401
    login = client.post(
        '/auth/token', data={'username': 'admin', 'password': 'test-password'}
    )
    assert login.status_code == 200
    token = login.json()['access_token']
    deleted = client.delete('/history', headers={'Authorization': f'Bearer {token}'})
    assert deleted.status_code == 200
    assert deleted.json()['deleted'] == 1
    assert client.get('/history').json()['total'] == 0


def test_expired_token(auth: None) -> None:
    token = jwt.encode(
        {'sub': 'admin', 'exp': datetime.now(UTC) - timedelta(seconds=1)},
        'test-secret-for-jwt-signing-at-least-32-bytes',
        algorithm='HS256',
    )
    response = client.delete('/history', headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 401


def test_database_without_table() -> None:
    engine = create_engine(
        'sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool
    )

    def empty_db() -> Iterator[Session]:
        with Session(engine) as db:
            yield db

    previous = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = empty_db
    try:
        assert client.get('/health').status_code == 503
        assert client.post('/forward', json=valid_data).status_code == 503
    finally:
        app.dependency_overrides[get_db] = previous
        engine.dispose()
