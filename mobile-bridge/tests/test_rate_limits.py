from mobile_bridge.storage.ownership import OwnershipStore


def test_generation_attempt_rate_limit_is_persistent(tmp_path):
    path = str(tmp_path / "bridge.sqlite3")
    store = OwnershipStore(path)
    assert store.allow_generation_attempt("user-a", per_minute=2, per_day=10)
    assert store.allow_generation_attempt("user-a", per_minute=2, per_day=10)
    assert not store.allow_generation_attempt("user-a", per_minute=2, per_day=10)
    assert OwnershipStore(path).allow_generation_attempt("user-b", per_minute=2, per_day=10)
